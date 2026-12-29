"""Make a high quality AVC copy from the joined Heart movie without resizing.

Keep the 10-bit master as the source for all further edits. This copy has
8-bit playback video and the same uncut sound clock, in stereo AAC.
"""
import argparse
from pathlib import Path
import subprocess
import tempfile

from recut import deliver


def make(master, playback, threads=3):
    if master.resolve() == playback.resolve() or threads < 1:
        raise ValueError('Use a separate output and one or more encoder threads')
    count = int(deliver.info(master)[0]['nb_frames'])
    deliver.check(master, count)
    playback.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=playback.parent) as work:
        output = Path(work)/'play.mp4'
        # Ordered low-amplitude dither holds long gradients in the twilight
        # sky when going from 10 to 8 bits. Leave the legal range unchanged.
        convert = 'zscale=rangein=limited:range=limited:dither=ordered,format=yuv420p'
        args = [*deliver.FFMPEG, '-threads', '2', '-filter_threads', '1',
                '-i', str(master), '-map', '0:v:0', '-map', '0:a:0',
                '-vf', convert, '-c:v', 'libx264', '-threads:v', str(threads),
                '-preset', 'medium', '-tune', 'film', '-crf', '14',
                '-profile:v', 'high', '-level:v', '4.1', '-refs', '4',
                '-maxrate', '30M', '-bufsize', '36M', '-g', '48',
                '-keyint_min', '12', '-color_range', 'tv',
                '-color_primaries', 'bt709', '-color_trc', 'bt709',
                '-colorspace', 'bt709', '-c:a', 'aac', '-b:a', '320k',
                '-ar', '48000', *deliver.TAIL, str(output)]
        subprocess.run(args, check=True)
        deliver.check(output, count, master=False)
        output.replace(playback)
    print(count, 'pictures', playback.stat().st_size, 'bytes', flush=True)


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('master', type=Path)
    cli.add_argument('playback', type=Path)
    cli.add_argument('--threads', type=int, default=3)
    make(**vars(cli.parse_args()))

"""Make short review movies directly from the finished Heart reels.

All frame numbers are on the 24 fps picture clock. The small fades apply to
sound only and leave the words intact. Each file is checked before it becomes
available to a viewer.
"""
import argparse
from pathlib import Path
import subprocess
import tempfile
from heart import edit
from recut import deliver

SHOTS = {
    'wall': (612, 1296, 'Wall-to-the-Atlantic'),
    'river': (984, 1296, 'Paris-to-Sea'),
    'harbor': (1296, 1692, 'Harbor-at-Twilight'),
    'lights': (1536, 2148, 'City-Lights'),
    'preview': (1692, 1908, 'The-Strip'),
    'strip': (1692, 2148, 'Las-Vegas'),
    'welcome': (2148, 2520, 'Evening-Welcome'),
    'sky': (2736, 3408, 'Galaxy-to-Heart'),
    'morning': (3408, 3888, 'Return-to-the-Church'),
}


def extract(key, folder, threads=2):
    start, end, title = SHOTS[key]
    count = end - start
    if not (0 <= start < end and end in edit.CUTS and count > 24):
        raise ValueError('The clip needs room for the sound fades and a valid reel end')
    # The first spoken word over the Wall starts before the change of
    # reel. Seek from the preceding boundary in the lossless edit copy.
    origin = max(c for c in edit.CUTS if c <= start)
    trim = ['-ss', '%.9f' % ((start-origin)/deliver.RATE)] if start > origin else []
    if threads < 1:
        raise ValueError('Expected one or more encoder threads')
    target = folder / (title + '.mp4')
    folder.mkdir(parents=True, exist_ok=True)
    fades = 'afade=t=in:ss=0:ns=10560'
    if end < edit.CUTS[-1]:
        fades += ',afade=t=out:ss=%d:ns=23520' % (count * deliver.SAMPLES - 23520)
    with tempfile.TemporaryDirectory(dir=folder) as work:
        edit_copy = Path(work) / 'cut.mp4'
        result = Path(work) / 'checked.mp4'
        edit.join(edit_copy, origin, end)
        args = [*deliver.FFMPEG, '-threads', '1', '-filter_threads', '1',
                *trim, '-i', str(edit_copy), '-map', '0:v:0', '-map', '0:a:0',
                '-c:v', 'libx264', '-threads:v', str(threads),
                '-preset', 'fast', '-crf', '14', '-pix_fmt', 'yuv420p',
                '-color_range', 'tv', '-color_primaries', 'bt709',
                '-color_trc', 'bt709', '-colorspace', 'bt709',
                '-maxrate', '22M', '-bufsize', '24M',
                '-c:a', 'aac', '-b:a', '320k', '-af', fades,
                *deliver.TAIL, str(result)]
        subprocess.run(args, check=True)
        deliver.check(result, count, master=False)
        result.replace(target)
    print(title, count, 'pictures', target.stat().st_size, 'bytes', flush=True)
    return target


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('folder', type=Path)
    cli.add_argument('shots', nargs='+', choices=tuple(SHOTS))
    cli.add_argument('--threads', type=int, default=2)
    opts = cli.parse_args()
    for name in opts.shots:
        extract(name, opts.folder, opts.threads)

"""Print the five planned pauses in order with the final spoken thought intact.

This is an optional review clip. It uses the full-size Light master and the
original stereo WAV. The movie and the seven contiguous chapters are unchanged.
"""
from argparse import ArgumentParser
from hashlib import file_digest
import json
import os
from pathlib import Path
import subprocess as sp
from tempfile import TemporaryDirectory

import numpy as np
import soundfile as sf

from heart.sunrise.screening import CLOCK, FF, LIMIT, encoder, require
from heart.west.viewing import audio_match, decode
from recut import deliver

# 48 seconds. Keep the complete last sentence and a short breath on each side.
CUTS = [(216, 348), (612, 720), (1200, 1320), (1548, 1776), (2544, 3108)]
LENGTH = sum(b-a for a, b in CUTS)
MODEL = "383644b13d45fe8e26b252e18793592d2e1f69d677a5471013695b26a8248089"


def digest(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def mixdown(wav, dest):
    source, rate = sf.read(wav, dtype="float64")
    require(rate == 48000 and source.shape == (7776000, 2), "Mix clock")
    parts = []
    for i, (a, b) in enumerate(CUTS):
        # Cross only the music within three frames on each side of the
        # cut. The speech and picture stay on their original clocks.
        lo = a*2000 - (6000 if i else 0)
        hi = b*2000 + (6000 if i < len(CUTS)-1 else 0)
        part = source[lo:hi].copy()
        if i:
            phase = np.linspace(0., np.pi, 12000)[:, None]
            t = (1.-np.cos(phase))*.5
            parts[-1][-12000:] = parts[-1][-12000:]*(1.-t) + part[:12000]*t
            part = part[12000:]
        parts.append(part)
    audio = np.vstack(parts)
    require(len(audio) == LENGTH*2000 and np.max(np.abs(audio)) < 1., "Sample count or clipping")
    for head, n in [(True, 14000), (False, 39000)]:
        g = .5-.5*np.cos(np.linspace(0., np.pi, n))[:, None]
        if head:
            audio[:n] *= g
        else:
            audio[-n:] *= g[::-1]
    sf.write(dest, audio, rate, subtype="PCM_24")


def sources(master):
    args, stages, refs = [], [], []
    for i, (a, b) in enumerate(CUTS):
        args += ["-threads", "1", "-ss", f"{a/24:.10f}", "-i", str(master)]
        stages.append(f"[{i}:v]trim=end_frame={b-a},setpts=PTS-STARTPTS[s{i}]")
        refs.append(f"[s{i}]")
    stages.append("".join(refs)+f"concat=n={len(CUTS)}:v=1:a=0,settb=1/24,setpts=N")
    return args, ";".join(stages)


def print_clip(master, audio, clip):
    inputs, chain = sources(master)
    opt = encoder(3)
    opt[opt.index("30M")] = "16M"
    opt[opt.index("36M")] = "18M"
    video = chain + "," + opt[1] + "[picture]"
    sp.run([*FF, *inputs, "-i", str(audio), "-filter_complex_threads", "1",
            "-filter_complex", video, "-map", "[picture]", "-map", f"{len(CUTS)}:a:0",
            "-map_metadata", "-1", "-map_chapters", "-1", *opt[2:],
            "-crf", "15", "-r", "24", "-c:a", "aac", "-b:a", "320k",
            "-ar", "48000", "-threads:a", "1", *CLOCK, str(clip)], check=True)


def check_clip(master, audio, clip):
    deliver.check(clip, LENGTH, master=False)
    decode(clip)
    inputs, chain = sources(master)
    ref = (chain + ",zscale=rangein=limited:range=limited:dither=none,format=yuv420p[ref];"
           f"[{len(CUTS)}:v][ref]ssim=stats_file=-:shortest=1[out]")
    data = sp.check_output([*FF, *inputs, "-threads", "2", "-i", str(clip),
                            "-filter_complex_threads", "1", "-filter_complex", ref,
                            "-map", "[out]", "-an", "-f", "null", "-"], text=True)
    checks = [float(s.split("All:")[1].split()[0]) for s in data.splitlines() if "All:" in s]
    require(len(checks) == LENGTH and min(checks) > .90, "Picture timing error")
    require(clip.stat().st_size < LIMIT, "Clip exceeds private transfer limit")
    return dict(frames=LENGTH, cuts=CUTS, seconds=LENGTH/24, min_ssim=min(checks),
                mean_ssim=round(float(np.mean(checks)), 6), bytes=clip.stat().st_size,
                sha256=digest(clip), **audio_match(audio, clip, 0, LENGTH))


def main(master, wav, output, receipt, verify):
    require(digest(master) == MODEL, "Use the Light master")
    require(digest(wav) == json.loads(receipt.read_text())["mix"], "Use the original mix")
    with TemporaryDirectory(dir=output.parent) as d:
        audio = Path(d)/"review.wav"
        clip = output if verify else Path(d)/"review.mp4"
        mixdown(wav, audio)
        if not verify:
            print_clip(master, audio, clip)
        result = check_clip(master, audio, clip)
        if not verify:
            os.link(clip, output)
        print(json.dumps(result, indent=2))


if __name__ == "__main__":
    os.umask(0o077)
    parser = ArgumentParser(description=__doc__)
    for name in ("master", "wav", "output", "receipt"):
        parser.add_argument(name, type=Path)
    parser.add_argument("--verify", action="store_true")
    main(**vars(parser.parse_args()))

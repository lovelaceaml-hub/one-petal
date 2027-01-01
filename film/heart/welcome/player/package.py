"""Add a private player and the two sets of captions to the screening folder."""

import argparse
import re
import shutil
import subprocess
from pathlib import Path
from zipfile import ZIP_STORED, ZipFile, ZipInfo

from .play import FILES

SKIN = Path(__file__).resolve().parent
README = """One Petal
Private screening with WE DO

Keep these files in one folder. Unzip first if needed.
With Python 3.9 or newer, open a terminal in this folder and run

python3 "Play One Petal.py"

On Windows use py "Play One Petal.py".
The player opens in the default browser. It serves this folder’s film files only
on this computer. Press Ctrl+C in that terminal when finished.

Select Play film, or Go to the church to start at the arrival.
The TV uses the official YouTube player with its own sound. Choose 10 seconds
or the full introduction before starting. A connection is required.
If automatic playback is unavailable, click the TV or the Play button.
Return to film resumes the invitation at any time. CC covers One Petal.
Use the TV's own controls for WE DO. A landscape display works best.

The private film reels stay here. This package contains no copy of WE DO.
If the player is blocked, Open WATV opens the source. After viewing it,
return here and select Return to film for the invitation.
Official source
https://watvmedia.org/en/media/we-do

Created using Blender.
"""


def parse(clock):
    h, m, s, ms = (int(x) for x in re.split("[:,]", clock))
    return ((h * 60 + m) * 60 + s) * 1000 + ms


def stamp(t):
    if t < 0:
        raise ValueError("Before start")
    n, ms = divmod(t, 1000)
    n, s = divmod(n, 60)
    h, m = divmod(n, 60)
    return f"{h:02}:{m:02}:{s:02}.{ms:03}"


def captions(text):
    # The first reel ends before the invitation, with extra time to see
    # the screen. The second starts exactly 95 seconds into the mix.
    tracks = [[], []]
    last = 0
    for index, entry in enumerate(re.split(r"\n\s*\n", text.strip())):
        number, timing, words = entry.split("\n", 2)
        a, b = (parse(t) for t in timing.split(" --> "))
        if int(number) != index + 1 or not last <= a < b <= 162000:
            raise ValueError("Captions out of sequence")
        last = b
        if b <= 95000:
            track, offset = 0, 0
        elif a >= 96400:
            track, offset = 1, 95000
        else:
            raise ValueError("Caption overlaps the break in the recording")
        tracks[track].append(f"{stamp(a-offset)} --> {stamp(b-offset)}\n{words}")
    if [len(t) for t in tracks] != [9, 7]:
        raise ValueError("Use the Heart captions")
    return ["WEBVTT\n\n" + "\n\n".join(t) + "\n" for t in tracks]


def pack(src, out, names):
    # Generated media, private caption text and any Drive links belong only
    # in the screening folder. Keep accidental files out of the ZIP.
    with ZipFile(out, "x") as arc:
        for file in names:
            entry = ZipInfo(file)
            entry.external_attr = 0o600 << 16
            entry.compress_type = ZIP_STORED
            path = src / file
            if path.is_symlink() or not path.is_file():
                raise ValueError("Missing player file")
            with path.open("rb") as handle, arc.open(entry, "w") as target:
                shutil.copyfileobj(handle, target, 1024 * 256)
    with ZipFile(out) as arc:
        if arc.testzip() or tuple(arc.namelist()) != names:
            raise ValueError("Damaged archive")


def prepare(folder, srt, flower, output, controls_only=False):
    for name in (*FILES[-2:], "wall.png"):
        if not (folder / name).is_file():
            raise ValueError("Missing screening reels or wall")
    if output.exists() or output.suffix != ".zip":
        raise ValueError("Use a new ZIP path")
    a, b = captions(srt.read_text(encoding="utf-8-sig"))
    (folder / "arrival.vtt").write_text(a, encoding="utf-8")
    (folder / "return.vtt").write_text(b, encoding="utf-8")
    for name in ("cinema.js", "index.html", "cinema.css"):
        shutil.copyfile(SKIN / name, folder / name)
    shutil.copyfile(SKIN / "play.py", folder / "Play One Petal.py")
    (folder / "How to watch.txt").write_text(README, encoding="utf-8")
    subprocess.run([
        "ffmpeg", "-nostdin", "-loglevel", "error", "-threads", "1", "-filter_threads",
        "1", "-i", str(flower), "-vf", "format=yuvj444p", "-q:v", "1",
        "-frames:v", "1", "-y", str(folder / "petal.jpg"),
    ], check=True)
    names = (FILES[:-2] if controls_only else FILES) + ("How to watch.txt", "Play One Petal.py")
    pack(folder, output, names)
    print("Read back", len(names), "entries in", output.name)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for key in ("folder", "srt", "flower", "output"):
        cli.add_argument(key, type=Path)
    cli.add_argument("--controls-only", action="store_true")
    prepare(**vars(cli.parse_args()))

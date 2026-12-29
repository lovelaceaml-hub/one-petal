"""Assemble a master without re-encoding and audit it without the cache."""
from contextlib import redirect_stdout
from fractions import Fraction
import io
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

import av

# West's viewing module imports the original sunrise path on import,
# although playback itself only uses explicit input and output paths.
os.environ.setdefault('ONE_PETAL_WORK', '.')
from heart.journey import playback
from heart.journey.sources import MIX
from recut import deliver
from recut.deliver import require
from .render import (COUNT, JOURNEY, VERSION, cached, check_note, cuts, directory,
                     packet_digest, read_plan, replace, sha, timeline)

CAPTIONS = '82cc6b99c6964f583036d6f2eab253f48bdc7e7525b186c3a82b1c04fd8babd5'


def audio_packets(path):
    """Include packet clocks and boundaries when comparing the ALAC tracks."""
    digest = hashlib.sha256()
    samples = n = 0
    with av.open(str(path)) as movie:
        a, = movie.streams.audio
        require(a.codec_context.name == 'alac' and a.time_base == Fraction(1, 48000),
                'Expected a lossless audio track at 48 kHz')
        for p in movie.demux(a):
            if p.dts is None:
                continue
            require(p.pts == samples == p.dts and p.duration > 0, 'Audio packet clock')
            digest.update(f'{samples} {p.size} {p.duration}\n'.encode('ascii'))
            digest.update(p)
            samples += p.duration
            n += 1
    require(samples == 2000 * COUNT, 'Audio length differs from picture')
    return dict(sha256=digest.hexdigest(), samples=samples, packets=n)


def expected(master, groups, plan, notes):
    """Replace digests of the selected groups, preserving the rest by construction."""
    selected = cuts(plan, groups)
    require(len(notes) == len(selected) > 0, 'Missing or unexpected group')
    require(len({(n['renderer'], n['mode'], n.get('crf', 12)) for n in notes}) == 1,
            'Inconsistent compositors or CRF')
    require(notes[0].get('crf', 12) in (9, 12), 'Unexpected HEVC settings')
    packets = deliver.check(master, COUNT)
    original = {a: packet_digest(packets[a:b]) for a, b in groups}
    count = changed = 0
    for note, span in zip(notes, selected):
        check_note(note, plan, span)
        if note['sha256']:
            original[note['first']] = note['packet_digest']
            count += note['stop'] - note['first']
            changed += sum(any(row['changed']) for row in note['pictures'])
    require(changed > 0, 'No edit altered the picture')
    return original, count, changed


def validate(master, mix, path, groups, plan, notes):
    wanted, count, changed = expected(master, groups, plan, notes)
    actual = deliver.check(path, COUNT)
    require({a: packet_digest(actual[a:b]) for a, b in groups} == wanted,
            'Exported packets differ from the approved source or replacement groups')
    require(sha(mix) == MIX, 'Use the unchanged WAV')
    sound = audio_packets(path)
    require(sound == audio_packets(master), 'The approved audio packets changed')
    pcm = deliver.audio_hash(path)
    require(pcm == deliver.audio_hash(mix), 'Decoded 24-bit samples differ from the WAV')
    # Read all frames to catch an invalid dependency at any new seam.
    check = subprocess.check_output(
        [*deliver.FFMPEG, '-threads', '1', '-i', str(path), '-map', '0:v:0',
         '-an', '-fps_mode', 'passthrough', '-progress', 'pipe:1', '-f', 'null', '-'],
        text=True)
    decoded = [int(line.split('=')[1]) for line in check.splitlines() if line.startswith('frame=')]
    require(decoded and decoded[-1] == COUNT and 'progress=end' in check, 'Incomplete picture decode')
    return dict(format=VERSION, plan=plan, source=JOURNEY, master=sha(path), bytes=path.stat().st_size,
                mix=MIX, crf=notes[0].get('crf', 12), frames=COUNT,
                requested=sum(b - a for a, b in plan['ranges']),
                changed=changed, replaced=count, retained=COUNT - count, decoded=decoded[-1],
                groups=len(groups), packet_digest=packet_digest(actual),
                audio=sound, pcm=pcm.decode('ascii'), edits=notes)


def receipt_for(output, receipt):
    return receipt or output.with_suffix('.checks.json')


def summary(note):
    return {k: v for k, v in note.items() if k not in ('edits', 'plan')}


def join(master, plan, cache, mix, output, receipt=None):
    receipt = receipt_for(output, receipt)
    require(output.suffix.lower() == '.mp4' and receipt.suffix.lower() == '.json'
            and not os.path.lexists(output) and not os.path.lexists(receipt),
            'Choose a fresh MP4 destination and receipt')
    require(sha(mix) == MIX, 'Use the unchanged WAV')
    groups, _ = timeline(master)
    notes, parts = [], []
    for span in cuts(plan, groups):
        a, b, _ = span
        note = cached(cache, plan, span)
        notes.append(note)
        if note['sha256']:
            path = directory(cache, a, b) / 'picture.mp4'
            require(packet_digest(deliver.check(path, b-a, silent=True)) == note['packet_digest'],
                    f'Incorrect compressed frames in group {a}')
            parts.append((a, b, path))
    require(parts, 'No replacement groups to assemble')
    output.parent.mkdir(parents=True, exist_ok=True)
    receipt.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=output.parent) as work, TemporaryDirectory(dir=receipt.parent) as log:
        temp = Path(work) / 'candidate.mp4'
        record = Path(log) / 'validated.json'
        replace.splice_reels(master, parts, temp, extra_cuts=[a for a, _ in groups if a])
        info = validate(master, mix, temp, groups, plan, notes)
        record.write_text(json.dumps(info, indent=2, allow_nan=False) + '\n')
        os.link(record, receipt)
        try:
            os.link(temp, output)
        except OSError:
            if record.samefile(receipt):
                receipt.unlink()
            raise
    print(json.dumps(summary(info), indent=2))
    return info


def verify(master, mix, output, receipt=None, plan=None):
    original = json.loads(receipt_for(output, receipt).read_text())
    if plan is not None:
        require(original['plan'] == read_plan(plan), 'Receipt differs from the requested edit plan')
    groups, _ = timeline(master)
    note = validate(master, mix, output, groups, read_plan(original['plan']), original['edits'])
    require(note == original, 'Saved master does not match its release receipt')
    print(json.dumps(summary(note), indent=2))
    return note


def _record(path, row):
    path.parent.mkdir(exist_ok=True, parents=True)
    if path.is_file():
        require(json.loads(path.read_text()) == row, 'Existing check record is from a different print')
        return
    with TemporaryDirectory(dir=path.parent) as td:
        temp = Path(td) / 'record.json'
        temp.write_text(json.dumps(row, indent=2, allow_nan=False) + '\n')
        os.link(temp, path)


def chapters(master, mix, folder, threads=2, keys=None, verify=False, records=None):
    """Recheck each existing chapter. Always compare to the complete new master."""
    keys = keys or list(playback.CHAPTERS)
    require(len(set(keys)) == len(keys) and threads > 0, 'Distinct chapter numbers, positive threads')
    require(sha(mix) == MIX, 'Use the unchanged WAV')
    if verify:
        require(all(playback.location(folder, k).is_file() for k in keys), 'Missing chapter')
    source = sha(master) if records else None
    results = []
    for k in keys:
        output = playback.location(folder, k)
        prior = verify or output.is_file()
        path = (records / f'{k}.json') if records else None
        if path and path.is_file():
            previous = json.loads(path.read_text())
            require(previous.get('source') == source and output.is_file()
                    and previous.get('sha256') == sha(output),
                    f'Existing check for {k} does not match this master or chapter')
        with redirect_stdout(io.StringIO()):
            row = playback.chapter(master, mix, folder, k, threads, verify=prior)
        if path:
            _record(path, row)
        print(json.dumps(row, allow_nan=False), flush=True)
        results.append(row)
    return results


def movie(master, mix, srt, output, threads=2, compact=False, receipt=None):
    """Use the original caption file, picture comparison and exact cue checks."""
    require(threads > 0 and sha(srt) == CAPTIONS, 'Use the approved caption file and positive threads')
    if receipt:
        require(receipt.suffix.lower() == '.json' and not os.path.lexists(receipt),
                'Choose a new JSON receipt')
    output.parent.mkdir(parents=True, exist_ok=True)
    log = io.StringIO()
    with redirect_stdout(log):
        playback.movie(master, mix, srt, output, threads, compact)
    # The shared two-pass encoder prints a progress line before the JSON.
    text = log.getvalue()
    info = json.loads(text[text.index('{'):])
    if receipt:
        _record(receipt, info)
    print(json.dumps(info, indent=2, allow_nan=False), flush=True)
    return info

"""Compare restored compositing against the original pre-encode frames."""
import argparse
import hashlib
import json
import os
from pathlib import Path

from delivery.render import read_group, print_frame, timeline
from comps import composite


def check(source, note, all_frames):
    timeline(source)
    shots = json.loads((Path(__file__).parent / 'editorial' / 'shots.json').read_text())
    result = json.loads(note.read_text())
    if (result['plan']['revision'] != 'light-02' or
            len(result['edits']) != 22 or result['requested'] != 633):
        raise ValueError('Use the matching Light master receipt')
    wanted = set(i for a, b in result['plan']['ranges'] for i in range(a, b))
    if not all_frames:
        wanted = {i for shot in shots for i in shot['frames']} | {6, 37, 85, 482, 510, 562}
    verified = set()
    for edit in result['edits']:
        lo, hi = edit['first'], edit['stop']
        if not any(lo <= f < hi for f in wanted):
            continue
        for i, frame in read_group(source, lo, hi):
            if i not in wanted:
                continue
            row = edit['pictures'][i-lo]
            yuv, changed = print_frame(frame, i, composite, 'u8')
            if (row['frame'] != i or row['changed'] != list(changed) or
                    row['yuv_sha256'] != hashlib.sha256(yuv).hexdigest()):
                raise ValueError(f'Exposure differs at frame {i}')
            verified.add(i)
        print(f'{len(verified)}/{len(wanted)} exposures match', flush=True)
    if verified != wanted:
        raise ValueError('Incomplete receipt')
    return len(verified)


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('source', type=Path, help='Original Journey master')
    p.add_argument('receipt', type=Path, help='Master join receipt from volume 03')
    p.add_argument('--all', action='store_true', help='Rebuild all 633 requested pictures')
    args = p.parse_args()
    os.umask(0o077)
    check(args.source, args.receipt, args.all)

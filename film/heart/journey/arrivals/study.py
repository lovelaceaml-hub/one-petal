"""Bake a keyed Blender study and a private set report for this performance."""
import argparse
import json
from pathlib import Path
import sys
from unittest.mock import patch
from zipfile import ZipFile

from .performance import CLEARANCE, TEMPO, directed
from heart.sunrise import armatures, manifest

# Local seconds on the shot clock. Frame 1 corresponds to 3528 in the cut.
BEATS = (
    (2.46, 'Palm opens'),
    (3.09, 'Feet settle on the left'),
    (3.37, 'Answer while passing'),
    (4.37, 'Wait for a companion'),
    (4.71, 'Lead into the left aisle'),
    (5.27, 'Reply on the right'),
    (5.55, 'Both head for the porch'),
    (8.44, 'Flower touches down'),
)


def studio(credit):
    sc = original(credit)
    sc.name = 'One Petal | Arriving together'
    sc.timeline_markers.clear()
    for t,name in BEATS:
        sc.timeline_markers.new(name, frame=1+round(24*t))
    text = armatures.bpy.data.texts['Read me']
    text.write('\nJourney revision\n')
    text.write('The pair on the left greet in passing. The leading figure on the right '
               'waits for a companion. Use the timeline markers to inspect the response.\n')
    text.write('Step rhythm, free-foot clearance, gaze and gesture changed. '
               'The retained camera and stage use the Morning alignment.\n')
    return sc


original = armatures.studio


def record(path):
    d = manifest.manifest()
    d['edition'] = 'Journey'
    d['beats_s'] = BEATS
    for k,r in enumerate(d['people']):
        r['clock_offsets_s'] = TEMPO[k]
        r['lift_adjustment_m'] = CLEARANCE[k]
    d['person_units']['clock_offsets_s'] = 'seconds added to phase time, start, peak, release, end'
    with path.open('x', encoding='utf-8') as out:
        out.write(json.dumps(d, indent=2, allow_nan=False)+'\n')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('rig', type=Path)
    parser.add_argument('--studio-pack', type=Path)
    parser.add_argument('--register', type=Path)
    parser.add_argument('--read', action='store_true')
    opt = parser.parse_args()
    if opt.rig.suffix.lower() != '.blend' or not opt.read and not opt.studio_pack:
        parser.error('Specify a Blender file and, for a new bake, the checked Morning studio pack')
    for dest in [opt.rig, opt.register]:
        if dest and dest.resolve().is_relative_to(Path(__file__).resolve().parents[4]):
            parser.error('Keep delivery files outside the checkout')
    args = [sys.argv[0], str(opt.rig)]
    if opt.read:
        args += ['--read','--every']
    else:
        with ZipFile(opt.studio_pack) as z:
            creator = json.loads(z.read('motion-credit.json'))['creator']
        if not isinstance(creator,str) or not creator.strip():
            raise ValueError('Missing motion credit')
        args += ['--credit',creator]
    with directed(), patch.object(armatures, 'studio', studio), patch.object(sys, 'argv', args):
        if opt.register:
            record(opt.register)
        armatures.main()


if __name__ == '__main__':
    main()

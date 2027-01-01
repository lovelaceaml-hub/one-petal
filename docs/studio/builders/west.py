"""Refresh the editable private shot records without burying the Morning set."""
from argparse import ArgumentParser
from pathlib import Path
import json
import re

WEST = 'one-petal.realistic-3d.west.1'
MORNING = 'one-petal.realistic-3d.morning.1'


def refresh(book, revision):
    if book['profile'] != MORNING or not re.fullmatch('[0-9a-f]{40}', revision):
        raise ValueError('Supply the archived Morning records and a pinned source revision')
    ds = {r['code']: r for r in book['designs']}
    if len(ds) != 14 or len(book['designs']) != 14:
        raise ValueError('Expected 14 different shot records')
    book.update(profile=WEST, source_revision=revision, edition='2026-12-28',
                title='One Petal | East to West | Design records',
                use='Frame numbers start at zero at 24 fps. OP examples belong to this film. '
                    'Follow each T code to the corresponding lesson in the Editing Field Guide. '
                    'Keep credits with every copy. Preserve the separate Morning edition.')
    ds['OP06'].update(
        at='01:07.79', frames=[1627, 1692, 1722],
        labels=['The east bank', 'Las Vegas in the glass', 'Clear the last edge'],
        desc='A single petal crosses the Hudson toward the lit offices. The lake on the Strip appears between the window frames before the view opens.',
        settings='“From the east” begins at 67.805 s. “To the west” enters at 70.893 s. The two cameras overlap for 64 frames, 1660 through 1723.',
        steps=[
            'Place the ferry low in the river. Separate the spire from the neighboring roofs with cooler light and a different rhythm of lit rooms.',
            'Save the window hits in an alpha channel. Mix the new city into the panes in linear light. Keep the mullions on the near side.',
            'Soften the rails as they pass the lens. Reuse one foreground petal and its continuous motion across both cameras.'],
        check='Read the skyline before the first word. The last two glass masks must be fully open. Listen through the pause and the end of “west”.',
        source='film/heart/west/README.md')
    ds['OP07'].update(
        desc='The camera descends along the lake before turning over the fountains. The tower, balloon, wheel and sphere identify the Strip without any labels.',
        steps=[
            'Start from the surveyed boulevard. Match the near arcade, pedestrian bridges and shore. Break up uniform rows of windows with varied room lighting.',
            'Keep the tower and balloon together for 5.42 s. At the spoken city name, allow at least 155 px between the petal edge and tower axis.',
            'Follow the moving jets as the lens banks over the water. Match the aerial camera’s position and velocity at 83.25 s.'],
        settings='The city name begins at 75.875 s. Use 32 samples per pixel through 1859, then 40 through 1997. Return to the existing aerial at 1998.',
        check='Follow the fountains through the bank. Watch 1992 through 2004 at normal speed for sliding lights. The division at 1908 is only for encoding.',
        source='film/heart/west/strip.py')
    ds['OP12'].update(
        check='Inspect the two lower lines against the moving crowd at 3670. Keep type and petal out of the background blur. Check the change of wording at 155.34 s.')
    ds['OP14'].update(
        desc='The flower drifts into daylight and settles on a ledge. The church, arriving members and parked cars stay soft from the first frame to the last.',
        settings='The 8.55 px base radius stays fixed across all 360 pictures. Near and far factors are 1.226 and 0.756. Contact is near 155.44 s.',
        check='Compare the roof edge at 3552, 3612 and 3776. Inspect 3730 through 3732 for a sliding shadow. Let the final flower hold.',
        source='film/heart/west/ending.py')
    return book


if __name__ == '__main__':
    ap = ArgumentParser(description=__doc__)
    ap.add_argument('source', type=Path)
    ap.add_argument('output', type=Path)
    ap.add_argument('revision')
    args = ap.parse_args()
    new = refresh(json.loads(args.source.read_text()), args.revision)
    with args.output.open('x') as f:
        json.dump(new, f, ensure_ascii=False, indent=2)
        f.write(chr(10))

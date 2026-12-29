"""Time the same ten-second television inset against four delivered prints."""
from argparse import ArgumentParser
from contextlib import redirect_stdout
from io import StringIO
import json
from pathlib import Path

from heart.journey import evidence
from heart.west.television import evidence as compare_panel


def reports(montage, delivery):
    source = evidence._digest(montage)[0]
    for rel, start in evidence.PANELS:
        path = evidence._file(delivery, rel)
        # Reuse the original lens and display transform, including the crop.
        captured = StringIO()
        with redirect_stdout(captured):
            compare_panel(montage, path, start)
        row = json.loads(captured.getvalue())
        row.update(path=rel, start=start, movie=evidence._digest(path)[0], inset=source)
        print(rel, row['median_luma_match'], row['min_luma_match'], flush=True)
        yield row


if __name__ == '__main__':
    cli = ArgumentParser(description=__doc__)
    cli.add_argument('montage', type=Path)
    cli.add_argument('delivery', type=Path)
    cli.add_argument('output', type=Path)
    args = cli.parse_args()
    results = list(reports(args.montage, args.delivery))
    with args.output.open('x', encoding='utf-8') as out:
        json.dump(results, out, indent=2)
        out.write('\n')

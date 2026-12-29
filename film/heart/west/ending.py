"""Keep the subject isolated, from the first church light until black."""
from pathlib import Path
import argparse
import numpy as np
from heart.fall.composite import FIRST, END
from heart.sunrise.lens import Lens, focus
from recut.picture import writer

# Choose one setting from the settled flower reference. Depth and the
# moving foreground still vary. The aperture is in *output* pixels after
# the push, not pixels in the 3200-wide scenery or in the foreground.
RADIUS = 8.55


class FixedLens(Lens):
    @staticmethod
    def iris(t):
        return RADIUS


def render(path, threads):
    if path.exists():
        raise FileExistsError('Choose a new reel')
    if not np.allclose([FixedLens.iris(i / 24) for i in range(FIRST, END)],
                       focus(3776 / 24), atol=.01):
        raise ValueError('Reference stop drift')
    lens = FixedLens()
    with writer(path, END-FIRST, threads) as pipe:
        for i in range(FIRST, END):
            picture = lens.picture(i)
            assert picture.dtype == np.uint16 and picture.shape == (1080, 1920, 3)
            pipe.write(np.ascontiguousarray(picture).tobytes())
            if (i + 1) % 24 == 0:
                print(i + 1 - FIRST, 'of', END - FIRST, flush=True)


if __name__ == '__main__':
    cli = argparse.ArgumentParser()
    cli.add_argument('output', type=Path)
    cli.add_argument('--threads', type=int, default=2)
    args = cli.parse_args()
    render(args.output, args.threads)

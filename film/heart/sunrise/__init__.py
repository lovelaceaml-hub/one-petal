"""Alternative closing reel at the same frame and sample boundaries as Heart."""
from pathlib import Path
import os

HOME = Path(os.environ['ONE_PETAL_WORK']) / 'daylight'


def density(i):
    """Number of Cycles samples per pixel in the moving exposure."""
    if 3573<=i<3735:
        return 16
    if 3552<=i<3573 or 3735<=i<3784:
        return 8
    return 6

"""Build the West geometry in a separate working directory."""
import os
from pathlib import Path

from heart.boulevard import district
from heart.west import architecture


def root():
    return Path(os.environ['ONE_PETAL_WORK']) / 'strip'


if __name__ == '__main__':
    district.build(root() / 'mesh', architecture)

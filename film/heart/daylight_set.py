"""A new Cycles negative from the existing building and survey, with a full lot."""
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'recut'))
from recut import daylight
from heart.cars import populate

if __name__ == '__main__':
    daylight.populate = populate
    daylight.main()

"""The New Jerusalem Pangyo Temple and the departure to the west, frames 312 to 549. attach() puts this work in place of the simple version in bloom.py."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))


def attach(sec):
    """sec: the module bloom.py. Nothing in that file is changed, its Section gets the new parts here."""
    import scene; scene.attach(sec)

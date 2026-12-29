"""Measured city title positions on the original Journey clock.

Use the output as center x, baseline y, cap height, width ratio, tracking in
cap heights, and opacity. A separate layer still supplies the petal mask.
Multiply the western word by the actual office transmission exactly once.
"""
from typing import NamedTuple


class Placement(NamedTuple):
    x: float
    baseline: float
    cap: float
    width: float
    tracking: float
    alpha: float


def _ease(i, a, b):
    u = min(1., max(0., (i - a) / (b - a)))
    return u*u*(3. - 2.*u)


def city(i, points):
    """Pass full-film frame and west.anchors(i) for an active exposure."""
    if 1582 < i < 1668:
        x, y = points['spire_roof']
        scale = (y - points['spire'][1]) / 151.
        gate = _ease(i, 1582, 1615) * (1. - _ease(i, 1642, 1668))
        return Placement(x - 12.*scale, y + 235.*scale, 222.*scale,
                         .87, .03, gate*.935)
    if 1670 < i < 1749:
        x, y = points['wheel']
        scale = (points['tower_mid'][1] - points['tower'][1]) / 312.
        gate = _ease(i, 1670, 1699) * (1. - _ease(i, 1729, 1749))
        return Placement(x - 58.*scale, y - 11.*scale, 191.*scale,
                         .84, .03, gate*.935)
    return None

"""Rebuild the coded cast and fleet register for the Morning camera."""

import argparse
import json
from dataclasses import asdict
from pathlib import Path

import numpy as np

from . import HOME, arrivals, vehicles


def manifest():
    # Import through the set entry point so that the camera module is on the search path.
    from heart.daylight_set import daylight

    from .manners import RELAX, TILT

    visitors, wardrobe, triangles, _, _ = arrivals.cast()
    people = []
    for index, (r, coat) in enumerate(zip(visitors, wardrobe, strict=True)):
        part = asdict(r.part)
        people.append(
            dict(
                id='Visitor %02d' % (index + 1),
                index=index,
                **part,
                width_scale=arrivals.WIDTH[index],
                depth_scale=arrivals.DEPTH[index],
                vertices=len(coat.xyz),
                triangles=len(coat.faces),
                arm_relax=float(RELAX[index]),
                tilt=float(TILT[index]),
                groom_seed=422 + index,
            )
        )
    if sum(row['triangles'] for row in people) != len(triangles):
        raise ValueError('Check clothing topology')
    cars = []
    layout = vehicles.layout(daylight.parking())
    recorded = json.loads((HOME / 'parked.json').read_text())
    for index, ((data, color), saved) in enumerate(zip(layout, recorded, strict=True)):
        if data[3] != saved[3] or not np.allclose(
            list(data[:3]) + list(data[4:]), saved[:3] + saved[4:]
        ):
            raise ValueError('Vehicle placement differs from the shot')
        x, y, angle, profile, scale, row = data
        value = np.clip(np.asarray(color)[:3], 0, 1)
        rgb = np.where(value <= 0.0031308, 12.92 * value, 1.055 * value ** (1 / 2.4) - 0.055)
        swatch = ''.join('%02X' % int(round(v * 255)) for v in rgb)
        cars.append(
            dict(
                id='Parked %02d' % (index + 1),
                row=int(row),
                x_m=float(x),
                y_m=float(y),
                yaw_rad=float(angle),
                profile=profile,
                size_factor=float(scale),
                paint_linear_rgb=value.tolist(),
                paint_srgb=swatch,
            )
        )
    if len(people) != 13 or len(cars) != 84:
        raise ValueError('Expected the production cast and lot')
    return dict(
        edition='Morning',
        rate=24,
        start=3528,
        stop=3888,
        scope='Fictional performers and unbranded vehicle designs. Local set coordinates only.',
        people=people,
        wardrobe_fields=['coat_srgb', 'skirt_srgb_or_null', 'hair_srgb', 'skin_srgb', 'cut', 'bag_side'],
        person_units=dict(
            cue='seconds at curb or start of hold, shot-local',
            lane='m',
            height='m',
            stride='m per step',
            beat='s per step',
            hold='s',
            waypoints='m in set coordinates',
        ),
        vehicles=cars,
        vehicle_units='Unscaled design dimensions in m, excluding mirrors.',
        profiles={k: d._asdict() for k, d in vehicles.FLEET.items()},
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    if args.output.resolve().is_relative_to(Path(__file__).resolve().parents[3]):
        parser.error('Write the register outside the checkout')
    records = manifest()
    raw = json.dumps(records, ensure_ascii=False, allow_nan=False, indent=2) + '\n'
    with args.output.open('x', encoding='utf-8') as out:
        out.write(raw)
    print(len(records['people']), 'visitor records,', len(records['vehicles']), 'placements')


if __name__ == '__main__':
    main()

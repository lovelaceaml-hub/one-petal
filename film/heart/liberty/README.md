# Liberty Island at dusk

The harbor approach uses a three-dimensional copper figure, pedestal and Fort Wood. The moving camera sees relief at the crown, face, raised date, folds and torch gallery. The figure comes from a scan of a small bronze. The upper pedestal, gilded flame and gallery are modeled for this shot. The mesh includes no photographic color layer.

## Build

Run from the project root on Linux with Python, NumPy, requests, g++ and the project's Embree 4.4.0 headers and libraries in `film/world/ext/embree`. The Embree archive and checksum are listed in [tools/sources.csv](../../../tools/sources.csv). Set `ONE_PETAL_WORK` to a writable work directory outside the checkout.

```sh
python film/heart/liberty/build.py --work "$ONE_PETAL_WORK/liberty"
python film/heart/liberty/check.py "$ONE_PETAL_WORK/liberty/liberty.npz"
```

The builder verifies both GLB checksums before extracting positions and triangle indices. It caches the sources and a local shared library in the work directory. It bakes 128 ambient rays per vertex by default and then tests visibility from the modeled light positions. The result is a single compressed `liberty.npz`. Use `--output` for a different destination. The renderer only needs the resulting mesh and its credit information.

## Placement and shading

The origin is at the center of the plinth at foot height. Units are metres, Z up. The face points along negative Y, with the torch on negative X. To place the model in an east, north, up world, rotate +33.05 degrees about Z and place the origin 46.90 m above grade. In the lower terrace source frame the center is offset 1.35 m east and 1.20 m south. The flame tip sits at local Z 46.00. The star fort extends from X -49.76 to +47.14 and Y -52.69 to +48.51. Its outermost wall and cap reach Z -36.30 and -36.05. The platform under the new pedestal sits at about -28.9.

| Array | Type and layout | Use |
| --- | --- | --- |
| v | float32, vertex × 3 | Position in local metres |
| n | float32, vertex × 3 | Unit normal. Rotate with the mesh |
| f | int32, triangle × 3 | Zero-based indices with outward winding |
| m | uint8, triangle | Surface ID |
| ao | uint8, vertex | Local sky visibility, 0 in a crevice to 255 in the open |
| tint | uint8, vertex × 3 | Weathering multiplier in RGB, divide by 200 |
| lamp | uint8, vertex | Softly compressed direct light from fixed floodlights, divide by 255 |

Surface IDs are 0 patinated copper, 1 gold leaf, 2 granite, 3 pale masonry, 4 fort stone, 5 iron, 6 window, 7 dark roof and 8 deep verdigris. Interpolate per-vertex colors and normals over each triangle. Use `ao` to modulate ambient light and `lamp` to add local illumination as the day fades. Preserve a warm base on the gold and let its lamp channel pick out ridges. The lamp positions are estimated for this staging. The 128-ray build was inspected from +21, 0 and -18 degrees across the approach. The lighting and patina stay fixed to the mesh as the viewpoint moves.

The architecture uses overlapping masonry and trim. This is an exterior film model. The source shape and the rounded scale used in the film make it unsuitable for survey measurements.

## Credits and changes

Keep the attribution for the adapted bronze with copies of the film and mesh. The source URLs and SHA-256 digests are in [the asset register](../../assets/SOURCES.csv).

- [Statue Of Liberty Bronze Model, credited to the creator on the Sketchfab model page](https://sketchfab.com/3d-models/statue-of-liberty-bronze-model-5b9aa58d51624f01b9009b52379bf18a) under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The [public model record](https://api.sketchfab.com/v3/models/5b9aa58d51624f01b9009b52379bf18a) supplies the creator credit for the film's companion notes. The mesh came through [Objaverse](https://huggingface.co/datasets/allenai/objaverse), whose database is licensed under [ODC-By 1.0](https://opendatacommons.org/licenses/by/1-0/). The figure was rescaled, the original base and torch top removed, the face and crown refined, and the inscription, torch, weathering and lighting rebuilt.
- [ImmersiveMap Statue of Liberty](https://immersivemap.dev/models/9644/12322/statue-of-liberty/) under [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/). The lower fort, stairs and terraces were realigned and given new materials. The shaft above the stairs was replaced with modeled courses, friezes, piers and an observation terrace. Map outline © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), ODbL.
- The National Park Service [measurements and features](https://www.nps.gov/stli/learn/historyculture/statue-statistics.htm), [monument reference](https://www.nps.gov/stli/learn/statue-of-liberty-facts.htm) and [floodlighting description](https://www.nps.gov/stli/learn/news/new-led-lighting-system-will-illuminate-statue-of-liberty-july-7.htm) informed the proportions, seven rays, 25 crown windows and reflected torch light.

# Lower Manhattan and the harbor

This is the set behind Liberty Island and the approach across the cove toward One World Trade Center. The foreground island and statue are separate. The city uses 153 published models, municipal building outlines and roof heights, actual borough waterlines, street centerlines and tree locations. The geometry also includes the bridge, moored ferries, marina, glass atrium, lamps, roofs, raised facade details and nearby island silhouettes. The set contains no photographs or image textures.

## Rebuild an approved set

Set `ONE_PETAL_WORK` to a writable directory outside the checkout. Use Linux with Python 3, NumPy, requests and Shapely ≥2.1 with GEOS ≥3.10. The checked build used NumPy 2.5.5, Shapely 2.2.0, GEOS 3.14.1 and requests 2.34.2. All paths below are relative to the project root.

1. Restore the approved numeric map snapshot to `$ONE_PETAL_WORK/ny/maps.zip`. The capture is kept with the private set. Its SHA-256 is `1f111564552fefd440ef23ce7ddbaf3fa0e6c75b5b5b6a6182a2b1741e921cbe`. It contains nine numbered JSON extracts of city geometry and numeric attributes.
2. Restore the optional cache of numbered models to `$ONE_PETAL_WORK/ny/models`. Missing meshes are fetched by content hash. The geometry builder needs 51,805,360 bytes of source models in total. It also supports a live fetch of missing map extracts using [maps.csv](maps.csv). The city updates those records. When their checksums change, use the approved snapshot to reproduce this cut.
3. Run the build and verification commands.

```sh
python film/heart/harbor/build.py
python film/heart/harbor/check.py
```

The builder checks the individual hashes in [meshes.csv](meshes.csv) and [maps.csv](maps.csv) before reading the geometry. Use `--work PATH` for another cache directory and `--output PATH` for another mesh destination. Pass that mesh as the positional argument to `check.py`. Checking the prepared mesh only requires the two CSV manifests, the scripts and NumPy with Shapely.

The approved build of `ny/city.npz` has 1,498,939 vertices, 1,660,696 triangles and SHA-256 `555ca7c7fbde1892196e4de6b571ff368a10331978f59959789e56ecf7a21d00`. The checker verifies winding, shading channels, building coverage, bounds and the midair corridor through the cove. Different geometry library versions can change triangle order. The renderer only needs the final mesh, the island outline if used, and [windows.h](windows.h).

## Coordinate and material key

X points east, Y north and Z up in metres. The frame is centered on the Liberty monument at water level. `data.coords` applies the same local east and north scale used by the camera. The ground plane is 3 metres above water. `island.npy` gives the closed counterclockwise outline of Liberty Island in this frame. `layout.csv` lists building codes, positions and upper elevations for shot planning. Tower 28 is One World Trade Center. Codes 106 and 27 flank the cove. The checks at the approved camera positions showed the unbroken skyline and the two bridge towers on approach, followed by the copper crowns framing the glass tower.

| Array | Shape and type | Contents |
| --- | --- | --- |
| v | N × 3 float32 | Position |
| f | M × 3 int32 | Triangle vertex IDs |
| n | M × 3 float32 | Flat world-space normals |
| m | M uint8 | Material code |
| rgb | M × 3 uint8 | Base sRGB or emitter color |
| id | M uint16 | Stable seed, usually one per building |
| uv | N × 2 float32 | Horizontal window bays and vertical storeys |
| glow | M uint8 | Nominal room occupancy or source intensity, 0 to 255 |

The surface codes are 0 land, 1 asphalt, 2 quay, 3 stone, 4 steel, 5 curtain glass, 6 individual pane, 7 brick, 8 masonry, 9 roof, 10 vegetation, 11 lamp, 12 beacon or tail light and 13 architectural accent. Interpolate UV on the triangle. Call `petal_ny::window(material, id, glow, u, v, pixelWidthMetres)` on surfaces 5 through 8. Pass the stored integer glow and the projected pixel width at the facade. `cover` blends the surface toward reflected glass, `warm` interpolates between cool and warm light, and `light` already includes the coverage. For codes 11 through 13, multiply the linearized source color by `glow / 255` and the chosen exposure.

The helper uses grouped rooms and a separate floor occupancy variation. At close range it adds partial shades, ceiling lights and desk silhouettes. At long range it integrates window widths and gradually averages the room patterns to limit flicker. Keep the reflection, aerial perspective, optical effects and exposure in the scene renderer.

## Sources and scope

- The 153 meshes from the [ImmersiveMap catalogue](https://immersivemap.dev/models/) were individually checked for [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/). [Catalogue terms](https://immersivemap.dev/terms/) explain the per-model licensing. Their placement, materials, facades and lighting were adapted. Map outlines © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), ODbL.
- [NYC Open Data](https://www.nyc.gov/opendata/get-started/FAQs) supplies the [footprints](https://data.cityofnewyork.us/d/5zhs-2jue), [borough boundaries](https://data.cityofnewyork.us/d/gthc-hcne), [streets](https://data.cityofnewyork.us/d/inkn-q76z) and [trees](https://data.cityofnewyork.us/d/uvpi-gqnh). The private capture contains geometry, feature classes, dimensions and years. Only the queries, numeric aliases, projected model anchors and hashes are stored here. See the [asset register](../../assets/SOURCES.csv) for individual downloads.
- The bridge follows the city centerline, [NYC DOT main span and clearance](https://www.nyc.gov/html/dot/html/infrastructure/brooklyn-bridge.shtml) and the [historic engineering record](https://tile.loc.gov/storage-services/master/pnp/habshaer/ny/ny1200/ny1234/data/ny1234data.pdf). The hero tower's office grid follows [the architect's 5-foot by 13-foot-4-inch glass module](https://www.som.com/projects/one-world-trade-center/). The [National Park Service overview](https://www.nps.gov/places/000/ellis-architectural-highlights.htm) informed the nearby island hall.
- The bridge, atrium, marina, vessels, equipment, street fixtures and island hall are modeled for this view. Roof setbacks, flat grade, urban lighting and canopy volumes are estimates. Where the atrium shares a large recorded height with an adjoining tower, the set uses a lower barrel vault to keep the passage above it open. Keep the source credits with the film.

## Evening camera

Use the Liberty build, both sunset skies from the existing Paris cache and the island outline from the city build. Set the same environment as for [the Strip](../boulevard/README.md) and run from the project root.

```sh
python film/heart/harbor/gardens.py
bash film/heart/harbor/bay.sh
python -m heart.harbor.port 1160:1724 --samples 8 --threads 2
```

The renderer writes frames 1160 through 1723 in `port/prints`. The last 64 images have a fourth channel for the reflection. The camera reaches the central pane as the reflection fills the aperture. The last two frames must have 255 in the entire glass channel. Use a different output directory for trial frames. Existing frames are skipped.

The flight starts by looking down into river water. A spectral surface carries the reflections through the Atlantic approach. The horizon turns pink, the flame clears the upper edge of the frame, the island passes left and the twilight falls to blue over the lights of the harbor. The detail in the sky comes from two of the production's terrestrial sunset environments. The city and statue have their own surface shaders. The camera approaches the west face of building 106. Its existing glass, metal uprights and floor edges supply a ray-tested mask. The first reflections are returned by the surrounding skyline. The view of the Strip grows inside those same openings, and the frame edges fall out of focus in the last metres. The flight compresses both geography and time.

Eight rays per pixel sample the shutter. The lens sums energy from water, sky and lamps before softening highlights. The saved backgrounds are 1920 by 1080 without the moving petal, grade or audio. Keep the two harbor credit entries with the private delivery.

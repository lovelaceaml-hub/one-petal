# Liberty Island | Journey

## Current work

West's narrow crown openings, flat corner stones and green frontal fill made the statue hard to read against the dusk sky. The revised model retains the pose and sculptural source. Warm gallery apertures and an angled fill on the oxidized copper bring back the folds, the face and the bronze silhouette. West remains a valid independent build and comparison point.

| Stage | What to inspect | Creative decision |
| --- | --- | --- |
| 54 s to 58 s | Atlantic into the harbor | Keep the sun offset and lift Liberty out of the haze with distance. Keep the reflected flame warmer than the sky. |
| 59 s | Two landing structures and the star-shaped retaining wall | Open lawn across the front. Concentrate the tree canopy along the rear mall. Let the water continue below both docks. |
| 60 s to 61 s | Statue and pedestal | Raking fill reveals the rolled garment. Protect the dark right side and keep the gallery lights distinct. |
| 60 s plus 22 frames | Frame 1462 at the orchestral return | Keep the crown and torch clear of the top edge. Check both in the wide composition with the petal in place. |
| 61 s to 63 s | Bank to Lower Manhattan | The Jersey shore crosses behind the pedestal and the figure exits on the left. Check for reflected geometry and sudden changes in brightness. |

## Reference decisions

The production comparison used a [published Google Maps satellite view](https://nygeschichte.blogspot.com/2020/02/bedloes-island-changes.html). The live link below is for rechecking orientation. The views span different dates, so cross-check permanent paths and docks against park records before building.

1. Compare the film's existing [construction and rights notes](../../liberty/README.md) with the [NPS dimensions](https://www.nps.gov/stli/learn/historyculture/statue-statistics.htm). Use local metres, the existing seven rays, 25 glazed openings, the raised tablet date and the reflected light on the gold leaf. The existing film figure is 46.00 m tall. NPS reports 46.05 m. The 5 cm difference preserves the earlier flight projection.
2. Use [the National Park Service lighting account](https://www.nps.gov/stli/learn/news/new-led-lighting-system-will-illuminate-statue-of-liberty-july-7.htm), [twilight front view](https://viewing.nyc/saturday-november-3rd-2018-good-evening/) and [light in the three gallery bays](https://unsplash.com/photos/statue-of-liberty-vdjLv8Gwo0g) for lighting direction and the relationship between bright gold leaf, green copper, dark windows and warm interiors. The exact lamp intensities and timing are artistic choices.
3. The [crown close-up](https://hyperallergic.com/unesco-report-details-how-climate-change-threatens-world-heritage-sites/) informed the doubled band around the glazing, warm upper transoms and channels in the rolled hair. The [pedestal photograph](https://panoramadelart.com/analyse/la-liberte-eclairant-le-monde) and [low angle view](https://commons.wikimedia.org/wiki/File:The_Statue_of_Liberty_(from_below_pedestal).jpg) show a smoother recessed panel between rusticated corner blocks, sculpted piers and the pitched caps above the shield frieze.
4. The [Fort Wood rehabilitation](https://www.nps.gov/stli/getinvolved/rehabilitating-the-terreplein-at-fort-wood.htm) and [NPS terrace panorama](https://www.nps.gov/articles/000/liberty-panos-fort-wood.htm) show pale pavers, capped walls and a slim path through the front lawn. Keep ground lighting subordinate to the lanterns in the pedestal.
5. Check [Google Maps over Liberty Island](https://www.google.com/maps/@40.689247,-74.044502,325m/data=!3m1!1e3) against the [NPS cultural landscape and labeled site diagram](https://www.nps.gov/articles/000/stli-liberty-island-650003.htm). Keep the broad mall, circular flag plaza, visitor landing and service dock in the NPS arrangement. An extra northern pier appears on one aerial. [NPS described a temporary construction pier](https://www.nps.gov/stli/learn/news/the-review-period-for-the-statue-of-liberty-national-monument-new-museum-construction-environmental-assessment.htm). The film follows the two permanent docks in the NPS diagram and the prior shoreline.

All photos and maps above were viewed as visual references. Their pixels are absent from the model and its materials. Preserve the [source and license record](../../liberty/README.md#credits-and-changes) with the film and model. The [CC BY 4.0 bronze](https://sketchfab.com/3d-models/statue-of-liberty-bronze-model-5b9aa58d51624f01b9009b52379bf18a) is reshaped again here at the face, hair and robe. The geometry of the crown glazing is replaced. The sculptural torch gets additional lattice work. The [CC0 base](https://immersivemap.dev/models/9644/12322/statue-of-liberty/) retains the star fort and steps. Changes include the cornice, split-face granite, piers, parapet and observation gallery. Keep the [harbor source notes](../../harbor/README.md) for the shoreline.

## Inputs

Reuse the private West source package. Check the two SHA-256 values before rebuilding. Do not replace the originals. Read all files relative to the configured work directory.

| Input | SHA-256 |
| --- | --- |
| `liberty/liberty.npz` | `81da99943a594962b5dd64de6d68bee6af8160074bf9914b9de06546b5243fe5` |
| `ny/island.npy` | `46861305855877c46c686c7b689cfacebefe22565c6539c3f6975f59406d2372` |

## Build and check

Use the existing Blender Python environment. The evaluated source build used Blender 5.3.1 with the bpy module, Python 3.13, NumPy 2.5.5, SciPy 1.18.1, Shapely 2.1.2 and OpenCV 5.1.0. The renderer also needs the matching Embree 4.4.0 headers and libraries, g++ and the [Journey harbor setup](../harbor/). Use an external writable work directory. Mount the matching West sky cache, city, ferry, plaza and Journey waterfront insert there before rendering the integrated frames.

1. Start at the repository root. Set `ONE_PETAL_WORK` to the external work directory. Use a clean interpreter with the packages above. A fresh source build and its two mesh outputs occupy about 46.3 MB. Reserve another 17 MB for the round-trip check. Use one CPU thread for model preparation.

```sh
export PYTHONPATH="$PWD/film:$PWD${PYTHONPATH:+:$PYTHONPATH}"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
export PYTHONDONTWRITEBYTECODE=1
python film/heart/journey/liberty/build.py
```

2. Open `liberty/Liberty.blend` in Blender. Scrub frame 1416 to see the island, 1462 to see the camera on the orchestral beat and 1486 to check the exit. Use Material Preview or Cycles for the procedural copper, gold, stone and rain marks. The film sees the evaluated meshes through the harbor renderer. Its shared water, sky, caustic highlights, city, surface response, exposure, moving shutter, grade and petal are separate stages. The Blender file includes an animated camera, an approximate environment, local preview water, review lights, curves and mesh attributes for further edits.

3. Reopen the file and evaluate the geometry again into its own directory. `check.py` validates winding, normals, bounds, surface arrays, the flame, the existing West tests, and the torch's screen position across 100 camera samples. With `--roundtrip`, both evaluations must have identical arrays.

```sh
python film/heart/journey/liberty/build.py \
  --export "$ONE_PETAL_WORK/liberty/Liberty.blend" \
  --out "$ONE_PETAL_WORK/liberty/verify"
python film/heart/journey/liberty/check.py "$ONE_PETAL_WORK/liberty" \
  --roundtrip "$ONE_PETAL_WORK/liberty/verify"
```

4. Switch to the configured harbor renderer environment. Use a fresh output directory for each revision because prior frame files are retained. Recompile after any header adjustment. The following command makes review images.

```sh
python film/heart/journey/harbor/render.py --build --garden liberty/garden \
  --threads 1 --samples 8 --width 1920 --out "$ONE_PETAL_WORK/liberty/review" \
  1416 1444 1462 1488
```

5. Compare the same time with West using a separate output directory and a different `--library` file. Pass `--base-city --base-statue --garden ny/garden` for the earlier scene. Inspect the exit at normal speed, the four corner seams of the gallery, the crown relative to the petal and the transition across the horizon. Keep the film's moving shutter enabled.
6. Keep the source, both evaluated meshes, the original attribution record and this guide in the production archive. The verification directory, compiler outputs, static crops and scratch renders can be retired after checks and verified delivery. Retain the parent film and original source package.

## Editing map

| File or object | Editable controls | Notes for the next pass |
| --- | --- | --- |
| [monument.py](monument.py) | `contour`, `diadem`, `gilded_flame`, `stonework`, `rustication` | Plate ridges, cheek and eyelid planes, rolled hair, crown frames, amber shell, balcony lattice, tapered panel and corner blocks. Use the [2024 front elevation](https://commons.wikimedia.org/wiki/File:Front_view_of_Statue_of_Liberty_2024_(cropped).jpg) to check the flame. It rises on the right when seen from the front. |
| [island.py](island.py) | `sea_edge`, `groves`, `docks`, `plaza` | Survey outline, local waterline rubble, open landing piles, low lamp posts, plaque-free museum, axial promenade, circles and groves. Check the [folded copper roof and glass](https://www.world-architects.com/zh/architecture-news/headlines/statue-of-liberty-museum-opens) and the [plaza paving](https://www.stoneworld.com/articles/90853-stony-creek-granite-used-for-new-statue-of-liberty-museum). Seed 475168 sets the island. Seed 9326 gives the secondary branches independent variation. |
| [build.py](build.py) | `filigree`, `surface`, `material`, `preview`, `evaluated` | Blender curve controls for chain links, tablet rim, torch and terrace rail. The animated camera is sampled directly from the existing flight lens. Blender evaluates the curves to 4,060 triangles. Material slots match the source surface codes. The `Harbor key` property selects the figure or island. |
| [liberty.hpp](liberty.hpp) | `verdigris`, `gilt`, `aperture`, `masonry`, `liberty_garden` | Camera and water rays use the same local coordinates. Keep fine texture filtered with projected pixel width. Keep the dark side of the robe cooler than the weathered crests. Indoor light rises as the camera approaches. |
| [check.py](check.py) | `report` | Detect a shifted torch or a changed export after manual adjustments. Major proportion changes require independent checks before replacing earlier framing criteria. |

For an edit in Blender, save a new file and run step 3 with the new path. The `--export` command uses evaluated object transforms and curve profiles. Changing the preview material nodes alone does not update the final harbor renderer. The statue uses `Reference normal`, `Weathering`, `Sky visibility`, `Floodlights` and its slot indices. The island uses its face attributes and `Local UV`. Preserve these layers. Substantial remeshing or sculpt edits require fresh normals and a lighting review. Prefer the procedural controls above for repeatable changes.

## Fidelity limits

The figure inherits a smaller worked bronze. Proportions, robe folds, base weathering, night lighting, tree heights, branch positions, landing details and the museum are approximations for a moving wide shot. The fort and terraces overlap at construction seams. This is an exterior film asset. It is unsuitable for dimensional survey, a pedestrian tour or historical analysis. At 1080p the rim, crown and glass catch light. The tablet date and small metal fittings have only a few pixels of coverage. Use a separate close lens to inspect these fine features.

## Verification record

The production source was saved, reopened in Blender, and evaluated a second time. The two resulting NPZ files were byte-identical to their first exports. The mesh and projection tests passed. The original film's source remained in its own `liberty.npz`.

| Output | Size in bytes | Geometry | SHA-256 of the checked copy |
| --- | ---: | --- | --- |
| `liberty/Liberty.blend` | 29,350,245 | Editable film insert and camera | `4e4cd6a69ba03097e059c134cd803a0856deb228b6dd26450f175d5810e18582` |
| `liberty/journey.npz` | 9,477,623 | 550,128 points and 531,701 triangles | `7e7075591cf83e3674dd0a06f540dab31a6251ccbfdf0dde1d1d9f1813f56132` |
| `liberty/garden.npz` | 7,468,897 | 289,974 points and 270,842 triangles | `b40970773bb9b660a9340c10b316a893c3fff3a35ccf3bd62404315a56683ec8` |

At frame 1462 the highest flame vertex projected to pixel (891.7, 141.1) in the 1920 × 1080 raster. The integrated harbor tests used eight shutter samples and one CPU thread. Frames 1444 and 1462 at full width took 9.73 and 9.83 CPU seconds respectively, including the frame-level lens pass. Frame 1488 at 1280 × 720 took 5.10 CPU seconds. These are measurements of individual review frames. A full sequence, petal composite, soundtrack and encoded master require their own checks. The native Blender preview is for placement and material work. It has no shared city layer.

# The standard

The owner said: "I only want the highest possible level of detail."

## The test

Review [Clear](STATUS.md#clear) at its native 1920 by 1080 and 24 fps. Inspect consecutive frames at the joins and play the complete film with sound. The following 4K checks describe source detail and earlier scene studies.

### Source studies
Open a still at 3840x2160 and look at parts of it at 100 percent, next to real photographs of the same thing. It passes only if a viewer would believe it was filmed. For atoms and space: that it came from the best science film. "Good for computer graphics" fails.

## What detail means here
- **Shape:** real geometry for everything wider than 3 pixels at 4K: edges, joints, frames, gutters, tiles, blades of grass, single leaves near the lens. Nothing perfectly flat, straight, clean, evenly spaced or evenly colored. Add the wear, dust, repairs, cables and vents the real place has.
- **Material:** scanned materials at 4K or 8K, in real size, at least two mixed so that no tiling shows. Petals, leaves and cell skins let light through.
- **Light:** a physical sky, bounced light, soft contact shadows, real haze, blur from real movement, the depth of field of a real lens, the exposure of a film camera. No glow that hides detail, no crushed blacks, no plastic colors.
- **Land:** real survey data at the finest free resolution, then finer detail that follows slope, water and rock layers.
- **Movement:** no crawling, flicker, popping or strobing. Look at consecutive frames of final quality, not only at stills.

Each scene gets a review by someone who did not build it, a repair, and a second look.

## What a scene must keep
- Use the [Heart edit clock](../film/heart/edit.py) for Clear. The early source renders use `film/spec.py` for time, zoom, lens, join colors, petal path and words. Coordinate changes to either clock.
- The command: `render.py --start F0 --end F1 --step K --size WxH --out DIR --quality draft|final`. Frame numbers count through the whole film, F1 is not included, files are `DIR/%05d.png`, without petal and words.
- The joins at both ends must match the neighbor.
- Every frame must render alone on a fresh machine from the checkout and the fetched data.
- The machines at GitHub have 4 cores, 16 GB memory and 14 GB disk, often without AVX-512. One 4K frame may take about 10 minutes and 10 GB there. Never lower detail to save time below that.
- C++ must run on every x86-64 with AVX2 and give the same picture with and without AVX-512.
- No fixed paths. The project folder comes from `ONE_PETAL_ROOT` or from the place of the file.
- Nothing above 90 MB in Git. Larger scans are fetched by script, with address and sha256.

## Sources
Allowed: CC0, public domain, ODbL, CC BY and similar open licenses, with credit. Not allowed: noncommercial or unclear licenses, and anything taken from Google, Esri, Bing or the photographs of the church. Those are only to look at, and never go into this repository, not even as a screenshot.

Every download gets a line in `film/assets/SOURCES.csv`: file, page, license, credit.

Good places: Poly Haven and ambientCG (materials, CC0), USGS 3DEP (height and lidar of the USA), Copernicus GLO-30, IGN (France), OpenStreetMap and Overture (buildings, roads), USDA NAIP (air photographs of the USA), NASA, Protein Data Bank.

## House rules
- No crosses, and nothing that reads as one: window bars, masts against beams, street crossings from above, poles with arms, stars with spikes.
- No doves, halos, or rings of light around a head or a building. No steeples. No single bright star over a building.
- No idols or statues of worship. The Sphinx is left out.
- Nothing of Christmas. The Sabbath is Saturday.
- Leave out readable license plates, brands, hotel names and logos. Keep the Statue of Liberty in New York.
- The original edit excludes people, the Sphere and the half-size tower. Daylight and Heart may show anonymous visitors arriving at the church in the final scene. For the Heart boulevard shot the owner approved real landmarks, including the replica tower. Use their shapes and lighting without commercial graphics or invented location signs.
- No long dashes in any text.

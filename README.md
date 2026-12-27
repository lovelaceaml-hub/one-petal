# One Petal

**Heart** is in production at 1920 by 1080. The new flight follows the paving, sand, river, harbor and city lights to Las Vegas. See the [edit and rebuild guide](film/heart/HANDOFF.md). Daylight remains available as the previous finished film.

**Daylight** follows a cherry blossom petal from the temple in South Korea to a church in Las Vegas. The camera pulls back past the galaxies, returns through the blossom and finds people arriving at the same church in daylight.

The private Daylight edit runs for two minutes at 1920 by 1080, with 2,880 frames at 24 frames per second. See [the review and frame ranges](docs/STATUS.md), [the editing guide](film/recut/HANDOFF.md) and [the Blender galaxy camera](film/recut/space/README.md). The original 78.75 second edit remains a source for this version.

## Before anyone starts a large render on GitHub
The owner requested a private review on up to 40 machines. [The review plan](tools/README.md) records the limits and the separate decision on the finished film. Ordinary runs still use the six hour project limit.

Whether that is allowed is a gray area. The [terms for GitHub Actions](https://docs.github.com/en/site-policy/github-terms/github-terms-for-additional-products-and-features#actions) allow the machines only for work on the software project in the repository, forbid a burden out of proportion to the benefit, and name no number. They also say that Actions may only be used to develop and test your applications, and that excessive use in a public repository can take the free machines away from your whole account. The penalty can fall on the whole account, not only on this repository: GitHub may stop jobs, restrict or disable, and in some cases suspend or close the account. The steps, and what to ask, are in [tools/README.md](tools/README.md).

## What is where

| Folder | What it holds |
| --- | --- |
| [`docs/`](docs/README.md) | **start here to work on the film:** status, how we work together, the standard, the plan, setup, lessons |
| `film/spec.py` | the clock, the camera, the words on screen. Every part reads it |
| `film/assemble/` | joins the parts, adds the petal, words and scale bars, checks every frame |
| `film/music/` | the score, played by recorded instruments, and the voiceover script. The voice recordings and every mix that holds them are not in this repository |
| `film/assets/SOURCES.csv` | every outside source with its address, license and credit |
| `tools/` | the check that runs before anything is published, and the programs that render the film |

## Credits
Every outside source is in [film/assets/SOURCES.csv](film/assets/SOURCES.csv), each with its address, its license and its full credit line. These are the ones whose license asks for credit. All of them were changed for this film. ESO and ESA/Hubble also ask that viewers can read the full credit in the film itself; how that is done is still open, see [tools/README.md](tools/README.md#the-credits).

| What | Who made it | License |
| --- | --- | --- |
| Piano | Salamander Grand Piano V3, recorded by Alexander Holm | [CC BY 3.0](https://creativecommons.org/licenses/by/3.0/) |
| Sound of the concert hall | Detmold Konzerthaus room responses by Amengual Gari, Sahin, Eddy and Kob | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) |
| Car models | Daniel Zhabotinsky (five cars) and Andrew Duong (the taxicab). Textures, badges, text and plates were removed | CC BY 4.0 |
| Cloud map of the Earth outside the Americas, maps of the other planets | Solar System Scope, INOVE | CC BY 4.0 |
| Photographs of galaxies | ESA/Hubble, NASA, ESO, and CTIO/NOIRLab/NSF/AURA/SMASH, with the teams and people named for each picture in `SOURCES.csv` | CC BY 4.0 |
| Map data: roads, buildings, land use, the line of the Great Wall | © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), Microsoft ML Buildings, Overture Maps Foundation | [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/) |
| Buildings, heights and woods of Paris | IGN BD TOPO and LiDAR HD, December 2026 | [Licence Ouverte 2.0](https://spdx.org/licenses/etalab-2.0.html) |
| Elevation data | see the notice below | [Copernicus DEM licence](https://docs.sentinel-hub.com/api/latest/static/files/data/dem/resources/license/License-COPDEM-30.pdf) |

The map files in this repository that were made from OpenStreetMap and Overture data stay under the ODbL.

Elevation: produced using Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018 provided under COPERNICUS by the European Union and ESA; all rights reserved. The organisations in charge of the Copernicus programme by law or by delegation do not incur any liability for any use of the Copernicus WorldDEM-30.

The fonts in `film/assets/fonts` are Inter by The Inter Project Authors, Source Sans by Adobe and Archivo Black by Omnibus-Type, under the SIL Open Font License, which lies beside them. The voices in the finished film are Nora and Alexander from the ElevenLabs library.

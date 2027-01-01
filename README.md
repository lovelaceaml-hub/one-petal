# One Petal

**Clear** is the current private edition of One Petal. A blossom petal travels from South Korea to Las Vegas. The Great Wall paving becomes sand. The edge of a pyramid reveals Paris. The Seine opens onto the ocean. The sun sets by Liberty Island and Manhattan gives way to the Strip in the glass of an office. The petal passes the church, then the camera pulls back to a heart of light. In daylight, a flower lands in front of the same church.

The 1920 by 1080 film runs 2 minutes 42 seconds at 24 fps. Start with [the film checks](docs/STATUS.md#clear), [pick-up guide](docs/HANDOVER.md#clear) or [rebuild procedure](film/heart/lettering/README.md#clear). The [studio](docs/studio/README.md) records shots, sources, type and sound. The media, annotated studies and living register stay in the private project folder. Follow the [delivery steps](docs/studio/WORKFLOW.md#private-delivery).

The [scene guide](docs/studio/SCENES.md) follows the petal across the cuts. Use the [production profile](docs/studio/journey/PROFILE.md) for lighting, camera, type and gestures. Clear [removes six environmental titles](docs/studio/TYPE.md#clear). The narration follows the petal from the blossoms to the spiral. The words at the heart and the closing invitation remain.

Earlier films and their reusable elements are indexed in [History](docs/studio/archive/README.md). Keep Journey as the picture and sound source for Clear. Light preserves the earlier lettering study.

## Before anyone starts a large render on GitHub
No render is planned. Clear is finished at 1920 by 1080 and is restored from saved files, and the 4K render was stopped on 26 December 2026. If a large render is ever wanted again, the project limit of six machine hours applies, and the owner decides first.

Whether a larger run is allowed is a gray area. The [terms for GitHub Actions](https://docs.github.com/en/site-policy/github-terms/github-terms-for-additional-products-and-features#actions) allow the machines only for work on the software project in the repository, forbid a burden out of proportion to the benefit, and name no number. They also say that Actions may only be used to develop and test your applications, and that excessive use in a public repository can take the free machines away from your whole account. The penalty can fall on the whole account, not only on this repository: GitHub may stop jobs, restrict or disable, and in some cases suspend or close the account. The steps, and what to ask, are in [tools/README.md](tools/README.md).

## What is where

| Folder | What it holds |
| --- | --- |
| [`docs/`](docs/README.md) | **start here to work on the film:** status, how we work together, the standard, the plan, setup, lessons |
| [film/heart/](film/heart/README.md) | current cut, including the route, lens, light, sound, arrivals, screen and delivery checks |
| [film/recut/](film/recut/HANDOFF.md) | the two-minute Daylight cut and shared finishing tools |
| `film/spec.py` | camera and timing definitions for the original cut |
| `film/assemble/` | joins the parts, adds the petal, words and scale bars, checks every frame |
| `film/music/` | the score, played by recorded instruments, and the voiceover script. The voice recordings and every mix that holds them are not in this repository |
| `film/assets/SOURCES.csv` | every outside source with its address, license and credit |
| `tools/` | the check that runs before anything is published, and the programs that render the film |

## Credits
The [source register](film/assets/SOURCES.csv) records the licenses and credits for the project, including early studies. Keep the matching source notices with each private film. The galaxy sequence in Heart uses [stars, dust and light created using Blender](film/heart/space/README.md). Earlier telescope studies are documented separately. None of those images appears in Heart.

| Source | Credit | License |
| --- | --- | --- |
| Piano | Salamander Grand Piano V3, recorded by Alexander Holm | [CC BY 3.0](https://creativecommons.org/licenses/by/3.0/) |
| Sound of the concert hall | Detmold Konzerthaus room responses by Amengual Gari, Sahin, Eddy and Kob | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) |
| Car models | Daniel Zhabotinsky (five cars) and Andrew Duong (the taxicab). Textures, badges, text and plates were removed | CC BY 4.0 |
| Cloud map of the Earth outside the Americas, maps of the other planets | Solar System Scope, INOVE | CC BY 4.0 |
| Photographs of galaxies in early studies only | ESA/Hubble, NASA, ESO, and CTIO/NOIRLab/NSF/AURA/SMASH, with the teams and people named for each picture in `SOURCES.csv` | CC BY 4.0 |
| Map data: roads, buildings, land use, the line of the Great Wall | © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), Microsoft ML Buildings, Overture Maps Foundation | [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/) |
| Buildings, heights and woods of Paris | IGN BD TOPO and LiDAR HD, December 2026 | [Licence Ouverte 2.0](https://spdx.org/licenses/etalab-2.0.html) |
| Elevation data | see the notice below | [Copernicus DEM licence](https://docs.sentinel-hub.com/api/latest/static/files/data/dem/resources/license/License-COPDEM-30.pdf) |

The map files in this repository that were made from OpenStreetMap and Overture data stay under the ODbL.

Elevation: produced using Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018 provided under COPERNICUS by the European Union and ESA; all rights reserved. The organisations in charge of the Copernicus programme by law or by delegation do not incur any liability for any use of the Copernicus WorldDEM-30.

The fonts in `film/assets/fonts` are Inter by The Inter Project Authors, Source Sans by Adobe and Archivo Black by Omnibus-Type, under the SIL Open Font License, which lies beside them. The voices in the finished film are Nora and Alexander from the ElevenLabs library.

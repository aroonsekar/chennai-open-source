# Licence boundaries and third-party notices

## Original implementation

The root MIT licence applies to original application logic, original procedural art generators and original prose. It does not override other rights in embedded/external data. The clean export distributes original code, own-game screenshots and separately licensed geographic data, not third-party game assets.

## Geographic data (not MIT)

`public/world/`, the optional `data/chennai/master/` GIS pack, OSM reference/source extracts, `src/world/geo/focus.json` and geographically derived coordinate arrays in `src/world/landmarks/*-data.ts` retain their data provenance. OSM-derived databases are © OpenStreetMap contributors, ODbL-1.0. Some authored geometry is mixed with source positions; treat the geographic data portions as ODbL rather than assuming all TypeScript literals are MIT.

Source imagery used for study does not become part of the game texture library. Own-game screenshots are produced works depicting OSM-derived data; preserve © OpenStreetMap contributors attribution when sharing them. Original code/art rights and underlying database rights remain distinct.

The inferred southern pilot uses Overture buildings and Google Open Buildings detections. Retain per-record provenance, Overture attribution and the applicable ODbL / CC BY 4.0 notices. It is optional and unverified. See `DATA_SOURCES.md`, `LICENSES/ODbL-1.0.txt`, `LICENSES/CC-BY-4.0.txt`, https://docs.overturemaps.org/attribution/ and https://sites.research.google/open-buildings/ .

## Excluded reference media

The private research repository contains Messenger comparison crops/screenshots and architectural reference photography with separate copyrights. These and the private research history are excluded from the clean export, including montage images that combine reference and generated images. No licence to Abeto's game assets, footage, name or backend is granted. Polam Right! is independently implemented and not affiliated with Abeto or People of City.

Architectural photos in the private archive retain their individual Wikimedia Commons CC BY/CC BY-SA notices in `data/chennai/references/photos/ATTRIBUTION.md`; their exclusion here avoids redistributing the photo collection. The original procedural landmark models remain simplified studies, not surveyed replicas.

## Runtime npm dependencies

Installed from the lockfile, not re-licensed under this project's MIT grant. Their full available licence notices are retained under `LICENSES/dependencies/`. The browser build bundles these libraries; ship the notice files with distributions.

| Package | Version | Licence | Full notice |
|---|---|---|---|
| mgrs | 1.0.0 | MIT | [mgrs-license.md](LICENSES/dependencies/mgrs-license.md) |
| proj4 | 2.23.0 | MIT | [proj4-LICENSE.md](LICENSES/dependencies/proj4-LICENSE.md) |
| three | 0.180.0 | MIT | [three-LICENSE](LICENSES/dependencies/three-LICENSE) |
| wkt-parser | 1.9.0 | MIT | [wkt-parser-LICENSE.md](LICENSES/dependencies/wkt-parser-LICENSE.md) |

Development tools (including TypeScript and Playwright under Apache-2.0, and Vite under MIT) keep their own package licences in `node_modules`; npm restores those notices. Node/Python/Chromium are external tools and are not bundled by the source export. Optional Python GIS tools have their own dependency licences; consult their packages before redistributing a Python runtime.

Licences describe reuse conditions; this record is not a claim of exact geographic accuracy or a guarantee that every use of third-party material is permitted.

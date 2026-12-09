# Polam Right!

**A miniature, walkable Chennai built from real geographic data.**

Explore Chennai on foot, carry a letter through Triplicane, or inspect the city from above. Polam Right! combines OpenStreetMap roads and building footprints with an original procedural character and a stylised Three.js world. It runs entirely in the browser: no backend, accounts or paid API keys.

![Walking through Triplicane](docs/images/walking.png)

This is a working browser prototype and a reusable Chennai world-building foundation. It is **not a complete architectural reconstruction**, a navigation service, or a multiplayer social world.

## Try it locally

Use **Node.js 22.12+** (Node 24 LTS recommended), npm and a modern WebGL-capable browser.

Clone this repository (or extract the source ZIP), then download `chennai-runtime.zip` from the matching [release](https://github.com/aroonsekar/chennai-open-source/releases/tag/v0.1.0). Extract it **into the project root**, so `public/world/manifest.json` exists. The optional GIS pack is not needed to play.

```sh
git clone https://github.com/aroonsekar/chennai-open-source.git
cd chennai-open-source
# Extract chennai-runtime.zip here before continuing.
npm ci
npm run data:verify
npm run dev
```

Open **`/play.html`** on the URL printed by Vite. For example, if Vite prints `http://localhost:5173`, open `http://localhost:5173/play.html`.

The dataset is a separate download of approximately 64 MB. `npm run data:verify` checks its 802 SHA-256 records. Release assets include `SHA256SUMS`; see [dataset setup and licensing](docs/DATASETS.md).

| Route | What it opens |
|---|---|
| `/play.html` | Current character gameplay and a short letter-delivery loop |
| `/roads.html` | Named street review, before/after toggle, crossings, signals and wear |
| `/world.html` | Geographic explorer, neighbourhoods, free flight and debug overlays |
| `/character.html` | Original procedural character, movement and scale study |
| `/auto.html` | Earlier auto-rickshaw delivery mode |
| `/` | Original fictional-city prototype, separate from mapped Chennai |

**Walking:** WASD/arrows move, Shift runs, Space jumps, E collects/delivers, R recovers to safe ground, P/Escape pauses. Drag to orbit and scroll to zoom. Touch devices have a joystick, run/jump/action controls and camera dragging. Progress and quality preferences save locally.

## What is included

- A metre-based Chennai world projected in **UTM zone 44N / EPSG:32644**, streamed in 2 km sectors.
- **246 retained sectors**, covering approximately **791 km²** of the retained study area. This is dataset coverage, not 791 km² of fully modelled architecture.
- A central-Chennai v1 focus of **16 areas / approximately 93.5 km²**; broader retained southern data remains available. Valasaravakkam is deferred as a focus-area deliverable.
- Source road topology, mapped building footprints, coastline/water/green-space layers, and simplified landmark studies.
- Procedural asphalt, edge/lane markings, crossings, dividers, static signals and illustrated surface wear.
- An original 1.72 m articulated courier, follow camera, keyboard/touch input, collision, jump and local-save delivery loop.
- GIS preprocessing, source provenance, geometry checks and browser test scripts.

![Road detailing](docs/images/roads.png)

## Reuse the parts you need

| Part | Start here | Notes |
|---|---|---|
| Chennai geographic data | `public/world/manifest.json`, optional GIS source pack | ODbL data, sector-local metre coordinates |
| Streaming and world rendering | `src/world/streaming/`, `src/world/rendering/` | Rebase around an anchor; nearby detail only |
| Road details | `src/world/roads/`, `scripts/roads/` | Separates source geometry from inferred decoration |
| Character and movement | `src/walking/` | Original implementation; not another game's source or backend |
| Geographic tools | `scripts/geo/` | Research pipeline; some commands require historical inputs |

See [architecture](docs/ARCHITECTURE.md), [datasets](docs/DATASETS.md) and [contributing](CONTRIBUTING.md). These modules may help another Chennai project, but integration into a different renderer is not assumed to be drop-in.

## Build and verify

```sh
npm test
npm run build
npm run preview
# In another terminal, with Chromium installed:
npm run test:roads:browser
npm run test:walking
```

The browser suites use the production preview at port **5175**. Set `CHROMIUM_PATH` if Chromium is elsewhere. On macOS, for example: `CHROMIUM_PATH="/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" npm run test:walking`.

`npm run test:roads` audits decoration support across all retained sectors. It refreshes generated reports, so run it in a disposable working tree when preserving evidence. Additional GIS scripts are research tools, not one-command rebuild guarantees; see [dataset reproduction](docs/DATASETS.md).

`npm run build` creates **`dist/`**, including installed runtime data. Serve that directory over HTTP with a static host. Do not open the HTML via `file://`. No deployment is performed by these commands. See [validation and limitations](docs/VALIDATION.md).

## Accuracy and limitations

OSM geometry is the source of truth for this pipeline, not a promise of complete or survey-grade street data. Building heights, most road widths, vertical profiles, architectural details and much road furniture are inferred. Missing building footprints remain gaps. Static signal heads do not control traffic; potholes are visual decals. Landmark studies are simplified and not exact replicas.

Character movement and art were inspired by Abeto's [Messenger](https://messenger.abeto.co/), but implemented independently. This project is not affiliated with Abeto or People of City. Third-party gameplay recordings, comparison crops, architectural photographs and private research history are excluded from the clean export.

Cloud software-WebGL checks verify operation and capture defects; they do not establish physical phone/GPU performance. See the measured results and open work in [validation](docs/VALIDATION.md).

## Licence and attribution

- **Original application code and original procedural art:** [MIT](LICENSE), subject to the explicit [licence boundaries](THIRD_PARTY_NOTICES.md).
- **OSM-derived geographic databases:** [ODbL 1.0](LICENSES/ODbL-1.0.txt), © OpenStreetMap contributors. Preserve attribution and applicable share-alike/source-access obligations when distributing derived databases or public produced works.
- **Optional inferred footprint pilot:** retains Overture / Google Open Buildings lineage and applicable ODbL / CC BY 4.0 terms. It is off by default and is not verified building truth.
- **Dependencies:** retain their own licences; see [third-party notices](THIRD_PARTY_NOTICES.md).

The MIT licence does **not** relicense map data, generated geographic coordinate arrays, third-party dependencies, photographs or reference media. [DATA_SOURCES.md](DATA_SOURCES.md) records geographic lineage.

## Project status and collaboration

This is the first open-source snapshot of the accepted character v1 and road-detailing prototype. It includes documentation, licences and independently checked release packaging. See [validation evidence](docs/VALIDATION.md) for the tested scope.

Useful next contributions: improve footprint coverage with documented licences; refine architectural studies; test on real phones/GPUs; improve intersection markings and source-aware furniture; or reuse the Chennai pipeline in another project. Describe what you want to reuse in an issue and include the relevant sector/OSM IDs when reporting geographic problems.

Contributions and reuse are welcome. This repository starts with a clean source snapshot; historical reference media and private research history are excluded. The code and map datasets have separate licences. See [CONTRIBUTING.md](CONTRIBUTING.md) before opening a pull request.

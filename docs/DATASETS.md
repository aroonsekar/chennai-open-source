# Datasets and reproduction

## Playable runtime

The paired `chennai-runtime.zip` is extracted **into the project root**. It contains `public/world/`, `DATASET_MANIFEST.json`, licence texts and attribution. Then run:

```sh
npm run data:verify
npm test
npm run build
```

The verifier checks every file listed in the generated dataset manifest using SHA-256 and validates the sector catalogue. The full private research checkout can also be checked before packaging: its catalogue and payload references are checked, but it has no release checksum manifest yet.

The clean source archive intentionally does not embed hundreds of megabytes of map data or Git history. A code-only checkout needs the paired dataset. Download the paired archives and `SHA256SUMS` from [v0.1.0](https://github.com/aroonsekar/chennai-open-source/releases/tag/v0.1.0). Map packs are versioned release assets, not Git blobs. Downloading source alone does not install the maps. Verify downloaded archives with `sha256sum --check SHA256SUMS --ignore-missing` (Linux), or compare `shasum -a 256 chennai-runtime.zip` with its entry on macOS. The runtime verifier then checks the extracted files. No automatic network download is performed by npm scripts.

The runtime includes accepted sector JSON/gzip, navigation network, road metadata and the optional inferred-footprint pilot. Historical screenshot galleries are replaced by explanatory archive notices in the clean dataset; the playable routes and geographic controls remain available.

## Optional master GIS pack

`chennai-gis-source.zip` retains `data/chennai/master/`, source/expansion acquisition ledgers, OSM source-reference metadata and data attribution, separated from application code. It includes roads/buildings/water and other retained GeoJSON layers, source node IDs, master boundaries and catalogue digests. It excludes photographs, recordings and private comparison media.

Source: Geofabrik southern-zone OSM snapshot `2026-11-14T21:20:41Z`, regional SHA-256 `8bd3841bec0eb4f758c6110ea943a71dedfcc5e78cfcb8a58f4922e41f7e33b9`. The raw ~534 MiB PBF is not bundled. The current `southern-zone-latest.osm.pbf` URL may have different content; an exact rebuild requires the pinned snapshot or a deliberately versioned new extraction.

The optional pack preserves master data, **not every historical experimental intermediate**. Some `scripts/geo/` commands require omitted candidate runs, raw PBFs, Python dependencies or older checked-out baselines. They are research tooling, not a supported single-command reconstruction of the current world. `scripts/geo/README.md` describes historical procedures. The clean source and runtime packs are sufficient for supported Node tests/build and browser play.

## Licence boundaries

OSM/Geofabrik-derived databases and geographic arrays retain ODbL-1.0 and © OpenStreetMap contributors attribution. Original program logic remains MIT. Keep licence/provenance alongside redistributed datasets, and provide the required database/source access when applicable. See https://www.openstreetmap.org/copyright and https://opendatacommons.org/licenses/odbl/1-0/ .

The optional inferred pilot retains per-feature source lineage from Overture / Google Open Buildings. Overture buildings data uses ODbL; Google Open Buildings inputs use CC BY 4.0. Preserve those notices and do not describe detections as verified footprints. It is off by default.

Original source-data fidelity does not imply current survey accuracy. Widths, heights, furniture and some vertical profiles are inferred. See `DATA_SOURCES.md` and the runtime manifest before reusing a layer.

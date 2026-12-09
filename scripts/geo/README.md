# Reproducible geographic pipeline

The handoff runtime contains 246 retained cells and is ready to run from the paired runtime dataset without regeneration. See `docs/DATASETS.md` for the clean release's included and omitted inputs. The commands below are **historical research procedures**, not a supported single-command rebuild of the handoff world. Some require candidate intermediates or older Git baselines that are intentionally not included in the history-free release. Use an appropriate archived research checkout when reproducing those experiments; acquisition/integration guards may reject a different baseline. Do not apply historical generators blindly to accepted runtime data.

For current validation (reports may be refreshed; runtime geometry is unchanged):

```sh
.venv/bin/python -m unittest discover -s tests -p 'test_geo_*.py'
.venv/bin/python scripts/geo/validate_geometry.py
.venv/bin/python scripts/geo/audit_graph_clipping.py
.venv/bin/python scripts/geo/seams.py
WORLD_COVERAGE_CHECK=1 .venv/bin/python scripts/geo/coverage_surface.py
npm run test:world:mesh
npm test
npm run build
```

South-02 source acquisition/proposal, supersampled references, 34-cell rejected iteration, 35-cell closure, solved profiles, actual rays and sealed payloads are retained in `data/chennai/expansion/south-02/`. `scripts/geo/save_south02.py` documents its complete candidate gates. `scripts/geo/south02_runtime_reports.py` validates the installed identity and publishes current reports. It replaces the previous checkpoint-specific report entry point; do not rerun old count-bound reporters over expanded data.

Historical bootstrap, from the repository root, with Python 3.12+ and Node 22.12+:

```sh
python -m venv .venv
.venv/bin/pip install -r scripts/geo/requirements.txt
.venv/bin/python scripts/geo/acquire.py
.venv/bin/python scripts/geo/extract.py
.venv/bin/python scripts/geo/master_extent.py
.venv/bin/python scripts/geo/extract_coastal_roads.py
.venv/bin/python scripts/geo/routes.py
.venv/bin/python scripts/geo/enrich_landmarks.py
.venv/bin/python scripts/geo/extract_building_parts.py
.venv/bin/python scripts/geo/geodesic_checks.py
.venv/bin/python scripts/geo/generate.py
.venv/bin/python scripts/geo/integrate_parts.py
.venv/bin/python scripts/geo/repair_clearance.py
.venv/bin/python scripts/geo/stadium_study.py
.venv/bin/python scripts/geo/landmark_audit.py
.venv/bin/python scripts/geo/coverage_surface.py
.venv/bin/python scripts/geo/render_references.py
.venv/bin/python scripts/geo/validate_geometry.py
.venv/bin/python scripts/geo/package_sectors.py
.venv/bin/python scripts/geo/sector_index.py
.venv/bin/python scripts/geo/seams.py
.venv/bin/python scripts/geo/audit_conflicts.py
npm ci
npm run build
npm exec vite preview -- --host 0.0.0.0 --port 5175
# Another terminal:
node tests/world-browser.mjs
.venv/bin/python scripts/geo/compare.py
.venv/bin/python scripts/geo/coverage.py
WORLD_LIMIT=0 node tests/world-browser.mjs
node tests/world-stress.mjs
npm exec tsx scripts/validate_world.ts
.venv/bin/python scripts/geo/write_reports.py
npm test
.venv/bin/python -m unittest discover -s tests -p 'test_geo_*.py'
# Build again to include the generated comparison gallery:
npm run build
```

The public regional PBF is ~533 MB and remains outside Git. The acquisition script verifies its MD5 before use; `master/acquisition.json` records SHA-256, source timestamp, extraction timing and feature counts. Keep that file to reproduce exactly; `latest` can change, so obtain the corresponding dated Geofabrik archive if repeating later.

`extract.py` uses libosmium multipolygon assembly and preserves complete source way geometry and node IDs before clipping. It makes two regional passes and currently invokes Python callbacks for the full regional source; initial acquisition can take several minutes. `generate.py` projects with pyproj and uses Shapely to partition the core into 2 km sectors, repair invalid polygons with an audit list, buffer roads using tagged or explicitly inferred widths, and produce source reference images and measured source-to-generated geometry differences.

All projected coordinates are EPSG:32644 metres; browser coordinates are `(easting − sector origin, height, sector northing − northing)`. Polygon rings preserve holes. Building heights use `height` or `building:levels`, otherwise 7 m or 12 m based on type. These values are inferred, not exact. Bridge layer vertical spacing is a visual inference (5 m/layer), not surveyed elevation. Underground routes remain in source/debug data; terrain is flat. Decorative vegetation is restricted to mapped green polygons away from footprint, water and buffered road geometry.

Road graph statistics use OSM shared node IDs, preserving grade-separated crossings. Source disconnected components include intentional access islands and extract-boundary effects; a component count alone does not prove an error. Width-derived road/building overlaps are measured and kept for review rather than deleting real footprints. No synthetic roads are added.

The browser test uses actual WebGL and geographic inspection controls. Its test-only `atlas.focusSector` changes the inspection camera and flat visual mode to capture a matched source comparison. This is an exploration tool, not gameplay driving evidence. CPU/software-WebGL timings should not be presented as physical-device GPU measurements.

`render_references.py` independently reads source polygons and supersamples the comparison maps; it must run after generation. `package_sectors.py` adds deterministic gzip payloads and manifest byte counts. `WORLD_LIMIT=0` runs navigation/performance/mobile checks without overwriting the complete 117-sector capture report. Reports distinguish short rolling frame samples from isolated benchmarks.

`generate.py --only utm44-207-716` can regenerate a targeted sector; rerun its reference, compression, relevant browser capture and comparison before accepting it. Height/width repair scripts record fixes to the earlier checkpoint; fresh generation already contains those corrected rules. `extract_building_parts.py` retains the additional source layer for review; `integrate_parts.py` applies and measures all 46 parts, preserving base footprints while replacing overlapping 3D volumes. Quantisation-aware overlay prevents collapsed slivers from extruding false walls.

A static server may return `.json.gz` already decompressed using Content-Encoding, or as raw gzip bytes. The loader detects either case. For servers without streaming decompression support it can use the retained raw JSON. The build contains the complete core dataset and comparison gallery, but startup fetches only nearby sectors. No API keys are embedded.

### Rejected elevation experiment

`apply_elevation.py` is isolated under `data/chennai/experiments/road-elevations`; it is **not** part of the accepted build pipeline. Its graph profiles satisfy shared-node continuity and 6% edge slopes, but nearest-line heights on triangulated road unions create 12,031 triangles above 10% slope. See `experimental-elevation-mesh-failure.json`. Source-node continuity alone is insufficient. The nominal-layer checkpoint remains in Git; the later validated source-way ribbon pipeline below now supplies the public world. Building passages stay at the ground layer, and bridges without a layer default to one visual bridge level.

Validate actual generated mesh coordinates with `npm exec tsx scripts/validate_world.ts`. To inspect an experimental dataset, set `WORLD_DATA_ROOT` and a separate `WORLD_MESH_REPORT`; never overwrite accepted evidence with an unverified experiment.

Optional Central reference acquisition: install `overturemaps==2.1.1` in the Python environment and run `scripts/geo/acquire_central_reference.py`. This uses a fixed release/bbox and the environment's configured proxy where present; it does not change the rendered OSM dataset. Source/licensing metadata and the unresolved landmark-identification finding are retained next to the GeoJSON.

Architectural study regression: `node tests/world-landmarks.mjs` (production preview on 5175). It exercises the 16-target menu and wheel zoom, writes a SwiftShader screenshot and runtime counters. `npm test` includes exact-footprint containment and mapped gateway passage checks. Architectural study screenshots do not replace matched top-down source comparisons.

`coverage_surface.py` can repair existing sector ground surfaces without regenerating OSM layers. Fresh `generate.py` already writes the same clipped coverage polygons. Run it before `package_sectors.py` when repairing an older dataset. Its measured report checks missing/excess ground beyond 1 mm; categorical comparison backgrounds intentionally remain 2 km squares.

Optional road-island review: `review_road_islands.py` obtains seven small current OSM API windows; `verify_island_snapshot.py` verifies their shared-node connections against the pinned PBF; `render_island_references.py` creates the scaled source-only gallery. These scripts never add construction roads to the active driveable graph or alter source features.

`repair_clearance.py` repairs existing base-building data; fresh generation also applies the same `building_clearance` helper. Explicit minimum-height tags take precedence. Source `building=roof` uses an inferred thin plate rather than solid walls; its footprint is unchanged. Python tests cover tag precedence, units and rejected invalid heights; Three.js tests check the actual tagged canopy clearance.

`stadium_study.py` adds the explicitly inferred Chepauk tiers and canopies inside OSM r60961. Its central field hole is retained. Interior roof peaks are triangulated and every piece is clipped back to the source footprint. Browser inspection: `node tests/world-stadium.mjs`. These architectural dimensions are not source height tags or survey measurements.

`node tests/world-flight.mjs` exercises continuous keyboard exploration for at least 4.5 km and back. It uses the ordinary Central button and actual Shift/WASD events, records geographic continuity and origin rebasing, and never calls the camera shortcut APIs during its travel legs. Horizontal render frames rebase after 4 km; sector geometry remains local. `npm test` also checks that a fetched tile is geographically placed before adjacent requests complete.

### Isolated road-ribbon and clearance experiments

These do **not** modify accepted sector data. Install `requirements-experiments.txt`, then run:

```sh
.venv/bin/python scripts/geo/experiment_ribbon_roads.py
.venv/bin/python scripts/geo/audit_ribbon_clearance.py
.venv/bin/python scripts/geo/experiment_clearance_solver.py
RIBBON_CONSTRAINED=1 .venv/bin/python scripts/geo/experiment_ribbon_roads.py utm44-206-719
RIBBON_CONSTRAINED=1 .venv/bin/python scripts/geo/experiment_ribbon_roads.py
WORLD_RIBBON_ROOT=data/chennai/experiments/ribbon-elevations/constrained WORLD_RIBBON_LABEL=constrained-anna node tests/world-ribbon.mjs
WORLD_DATA_ROOT=data/chennai/experiments/ribbon-elevations/constrained WORLD_MESH_REPORT=data/chennai/validation/ribbon-constrained-mesh-3d.json npm run test:world:mesh
.venv/bin/python -m unittest discover -s tests -p 'test_geo_*.py'
```

The browser test requires the production preview on 5175 and overrides only its own requests. Its banner identifies the experiment. Source/cache fingerprints reject stale constrained profiles. The ignored local experiment directory contains reproducible meshes and solver caches; tracked reports and screenshots preserve findings. Do not feed an untrusted pickle file to these local diagnostic scripts.

Ribbons follow each actual source way and are clipped to its width buffer. Junction plateaus use only connected buffer patches containing shared OSM nodes. Another crossing of the same two ways is not silently merged. The original nearest-station end-cap method caused a 3.707 m step; per-vertex arclength interpolation corrected it. Acute junction overlaps required source-connected patch extents rather than a fixed radius.

The first pilot has continuous surfaces and acceptable slopes, but its global clearance audit found 85 of 330 crossings below a 3 m diagnostic threshold. The first constrained LP reduced that to ten; the subsequent source review and full-core iteration below resolve those numerical conflicts. Source height/order assumptions still need to remain explicit. This is not a surveyed elevation dataset or a safe navigation clearance certificate. The 6% grade bound is a chosen inference.

Quantized triangles can introduce submillimetre sliver holes. Reports retain the large all-boundary Hausdorff result, the external-boundary deviation, hole count/area, and missing/excess area beyond 2 mm. Reporting only one of those metrics would conceal the topology issue. Cross-sector height seams, all remaining crossing cases and underground terrain cuts still require validation.

### Full-core ribbon validation and measured repairs

The later iteration removes plateaus at dense shape points and limits inferred junction blends to two local road widths. The source-review maps in `data/chennai/references/clearance/` explain why flattening whole parallel overlaps removed legitimate ramp length. All 330 diagnostic crossing constraints are now satisfiable at the chosen 6% grade / 3 m clearance assumptions; these remain inferred elevations.

The first full-core pass found one failing cap in `w189500786`: an extremely thin, 300 m-long overlay remnant became a steep triangle after individual vertex rounding. The generator now collapses sub-grid cap remnants on the declared 1 mm grid before triangulation. The exact source-road regression fixture is in `tests/fixtures/`; prior failures are retained in `validation/ribbon-iterations/`.

```sh
.venv/bin/python scripts/geo/experiment_all_ribbons.py --resume
.venv/bin/python scripts/geo/vertical_seams.py
WORLD_DATA_ROOT=data/chennai/experiments/ribbon-elevations/constrained WORLD_MESH_REPORT=data/chennai/validation/ribbon-constrained-mesh-3d.json npm run test:world:mesh
WORLD_RIBBON_ROOT=data/chennai/experiments/ribbon-elevations/constrained WORLD_RIBBON_LABEL=constrained-anna node tests/world-ribbon.mjs
WORLD_RIBBON_ROOT=data/chennai/experiments/ribbon-elevations/constrained WORLD_RIBBON_LABEL=constrained-kathipara WORLD_RIBBON_LANDMARK=Kathipara WORLD_RIBBON_ZOOM=-200 node tests/world-ribbon.mjs
```

The batch uses three independent preprocessing workers with unique outputs; its complete manifest is written only after all workers succeed. Resume compares source/profile/code fingerprints. Finish generation before browser testing. The seam test compares actual generated edges in a horizontal-position/elevation plane, so a missing neighboring surface or a height step fails. None of these commands publishes experimental sector data into `public/world`.

Matched image validation for experimental road geometry:

```sh
node tests/world-ribbon-comparisons.mjs
.venv/bin/python scripts/geo/compare_ribbon_maps.py
```

Reference mode projects the **actual road triangles** into XY; it cannot silently replace a missing mesh with its stored source polygon. Full comparison images remain in the local experiment directory until promotion; aggregate metrics and four matched reference/render/overlay/difference samples are committed. Accepted source-comparison galleries are unchanged. The software WebGL captures are not hardware GPU performance evidence.

### Indexed transport and underpass terrain validation

The validated pipeline adds lossless indexed transport, tagged-structure bounds, and terrain openings. OSM layers describe ordering, not metres: bridge/tunnel nominal targets remain 5/−4 m per layer; minimum inferred bounds are +1.5/−2.5 m. All tagged spans are audited, including spans with no driveable-road crossing. Ordinary road segments overlapping source water receive a nonnegative datum bound; mapped tunnel ways are excluded from that bound. None of these are survey measurements.

```sh
.venv/bin/python scripts/geo/pack_ribbon_meshes.py
.venv/bin/python scripts/geo/terrain_approaches.py --all
.venv/bin/python scripts/geo/terrain_probe_points.py
npm exec tsx scripts/validate_terrain.ts
.venv/bin/python scripts/geo/terrain_seams.py
WORLD_DATA_ROOT=data/chennai/experiments/ribbon-elevations/terrain-pilot WORLD_MESH_REPORT=data/chennai/validation/ribbon-terrain-mesh-3d.json npm run test:world:mesh
WORLD_RIBBON_ROOT=data/chennai/experiments/ribbon-elevations/terrain-pilot WORLD_UNDERPASS_LABEL=terrain-pilot node tests/world-underpass.mjs
```

Run these after the constrained full-core generation finishes. `pack_ribbon_meshes.py` compares hashes of ordered expanded XYZ coordinates before/after packing. Terrain cuts follow negative road meshes but retain mapped tunnel roofs. Retaining walls omit tunnel mouths and tile edges. Constrained triangulation preserves narrow boundary-attached notches which Earcut incorrectly filled in an observed source fixture. Original source geometry remains intact.

Actual Three.js downward rays check visible approaches; horizontal rays follow source tunnel endpoints and their real connected approaches in 1 m steps. They do not extrapolate a straight road across a T junction. Unconnected source endpoints are separately reported, not certified as usable exterior approaches. Ground triangle/polygon area differences, water overlaps and terrain seams are also measured. Failed iterations remain under `validation/ribbon-iterations/`. The production dataset is not changed by these commands.

Actual crossing/profile consistency (separate from the solver's own constraints):

```sh
.venv/bin/python scripts/geo/crossing_probe_points.py
npm exec tsx scripts/validate_crossings.ts
```

These rays sample actual rendered road triangles at all 330 source-centreline crossings. They do not certify clearance across whole deck widths, deck thickness, railway vertical placement or surveyed vehicle clearance. Before promoting an updated experiment, ensure its source/profile signatures and every full-core report refer to the same completed generation pass.

`seal_ribbon_validation.py` runs the numeric acceptance gates, confirms every original geographic field is unchanged, and records SHA-256 values for all 117 candidate sectors, their manifest and the supporting reports. It does not publish the candidate. `promote_ribbon_world.py` verifies this seal and source preservation, stages all compressed/raw files, then installs the sectors and manifest. The nominal-layer checkpoint remains at commit `424f2f5`; its metrics are archived under `validation/nominal-layer-checkpoint/`. Regeneration removes stale derived terrain fields before rebuilding them. Public-world streaming/resource checks must pass after promotion.

Mixed fixed-grid and floating-grid GEOS overlays produced an invalid measured difference despite equal polygons in sector `utm44-207-720`. `geometry_metrics.py` resets precision metadata to floating point for both measurement operands without changing their existing coordinates. Its exact regression and the rejected metric report are retained.

### Enable a sealed candidate

```sh
.venv/bin/python scripts/geo/seal_ribbon_validation.py
.venv/bin/python scripts/geo/promote_ribbon_world.py
npm test && npm run build
npm run test:world:mesh
npm run test:world
.venv/bin/python scripts/geo/compare.py
WORLD_LIMIT=0 npm run test:world
npm run test:world:stress
npm run test:world:flight
```

The browser commands require the production preview on 5175. After comparison assets change, rebuild `dist` before distributing it. A future generation must rerun all candidate checks before producing a new seal; do not reseal old measurements after changing geometry. The installed dataset retains source polygons alongside indexed visual triangle layers. No external service is published by this workflow.

### Government Museum Theatre architectural study

`museum_study.py` generates bundled geometry from the pinned w1126975451 theatre and w1126975457 parent footprints. It does not modify geographic sector files. The current OSM reference and public-domain 2007 photograph are recorded under `references/metadata/` and `references/photos/`. The source arc determines plan orientation; bay count, depth, heights and decorative treatment are inferred. The parent duplicates the whole theatre, so only its rendered remainder is retained in detailed mode. Both source records remain unchanged in geographic comparison mode.

```sh
.venv/bin/python scripts/geo/museum_study.py
npm test && npm run build
node tests/world-museum.mjs
# Matched actual-mesh view also needs the Vite dev server on 5173:
node tests/museum-comparison.mjs
.venv/bin/python scripts/geo/compare_museum_study.py
```

`world-museum.mjs` uses production preview port 5175 and exercises real selectors/zoom/orbit plus four loading/disposal round trips. The matched-view test uses a separate diagnostic page on 5173 so the inspection module stays out of the production bundle. It renders actual 3D study and parent geometry from the same 200 m north-up bounds used by the independent reference rasterizer. Geometry comparisons are primary; images supplement them. Both source footprints must still match before the architecture and parent clipping can activate. The gallery is `/world/museum-study/`.


### Lighting regression and comparison

The geographic payloads are unchanged. Run the production preview on 5175 and Vite development server on 5173 for the isolated pixel diagnostic:

```sh
node tests/world-shadow-cache.mjs
WORLD_LIGHTING_LABEL=accepted node tests/world-lighting.mjs
node tests/world-lighting-maps.mjs
node tests/world-lighting-controls.mjs
WORLD_FLIGHT_QUALITY=medium node tests/world-flight.mjs
```

The map test compares all 117 current WebGL PNG hashes with accepted geographic captures. A legitimate future geometry change requires new geographic validation before changing that baseline. Lighting timings are short SwiftShader samples; run them without other browser workloads. Diagnostic fixtures are not shipped in the production build. The checked-in lighting gallery preserves this milestone's matched views.


### Senate House silhouette study

```sh
.venv/bin/python scripts/geo/senate_study.py
npm test
npm run build
# Vite dev server on 5173, production preview on 5175:
node tests/senate-comparison.mjs
.venv/bin/python scripts/geo/compare_senate_study.py
WORLD_SECTORS=utm44-211-722 WORLD_HASH_REPORT=senate-source-map node tests/world-lighting-maps.mjs
node tests/world-senate.mjs
```

This generates bundled, source-guarded architectural geometry; no core sector files change. The study retains the coarse OSM rectangle. The actual-mesh comparison independently projects the original WGS84 source; heights and internal subdivisions remain inferred. Rebuild after comparison outputs change to include the latest gallery in `dist`. `tests/museum-comparison.mjs` also covers the shared diagnostic renderer.


### Road-island and tunnel-end source history

```sh
.venv/bin/python scripts/geo/review_topology_gaps.py
.venv/bin/python scripts/geo/render_island_references.py
npm run build
# Production preview on 5175:
node tests/world-topology-review.mjs
```

All API responses needed by this audit are checked in under `data/chennai/references/topology-review/`, with original URLs, dates and checksums. The script asserts pinned/current node and coordinate equality for all three investigated ways and reconstructs the old island from timestamp-correct node versions. It does not modify roads or fabricate a connection. The output is a source-review gallery, not a new 3D comparison pass. All generated gallery HTML explicitly declares UTF-8.

## Isolated southern source audit

These commands never regenerate or promote public sector payloads:

```sh
.venv/bin/python scripts/geo/extract_extension.py
.venv/bin/python -W ignore scripts/geo/audit_extension.py
npm run build
node tests/world-extension-audit.mjs
.venv/bin/python scripts/geo/write_reports.py
```

The extractor verifies the retained source SHA-256 before processing. It writes `data/chennai/expansion/south-01/source/`; the audit checks shared source identities against the core, measures projected scope/topology and writes source-only reference maps under `public/world/expansion/south-01/`. Reference style uses one-pixel road centrelines, not inferred width polygons, and is not suitable as-is for categorical road-surface IoU. Future actual-mesh comparisons must use a matched mesh-width reference layer. Rerunning the extractor preserves the snapshot but refreshes the acquisition timestamp/cost. The first measured pass took 381 seconds and the source audit/reference rendering 63 seconds.

Next implementation must parameterise source/output/scope paths rather than invoke the hard-coded core generator against replacement files. Keep the 9 shared core-edge cells intact, preserve the union of separately projected scopes, include neighbouring road-profile context and pass actual geometry/seam/browser gates before atomic promotion.

## Isolated southern mesh candidate

`POLAM_GEO_CONFIG` supplies explicit source/output/validation paths, projected scope and selected cells. Candidate writes are restricted to `data/chennai/experiments/`; unset the variable for historical core defaults. Never run the default core generator as a substitute for candidate configuration.

```sh
.venv/bin/python -W ignore scripts/geo/prepare_extension.py
export POLAM_GEO_CONFIG=data/chennai/experiments/south-01/config.json
.venv/bin/python -W ignore scripts/geo/generate.py
.venv/bin/python -W ignore scripts/geo/render_references.py
.venv/bin/python -W ignore scripts/geo/validate_geometry.py
.venv/bin/python -W ignore scripts/geo/seams.py
.venv/bin/python scripts/geo/package_sectors.py
node tests/world-extension-candidate.mjs
.venv/bin/python scripts/geo/compare.py
.venv/bin/python -W ignore scripts/geo/validate_extension_candidate.py
WORLD_DATA_ROOT=data/chennai/experiments/south-01/world WORLD_MESH_REPORT=data/chennai/expansion/south-01/candidate/mesh-3d.json npm exec tsx scripts/validate_world.ts
unset POLAM_GEO_CONFIG
```

The browser test substitutes candidate responses only inside its Playwright page. It exercises the production renderer with 153 combined candidate/retained cells without changing runtime files. Nominal vertical layers are explicitly unaccepted. All candidate payloads are saved under `data/chennai/expansion/south-01/candidate/world/`; they must not be copied into the runtime world as a shortcut.

For the retained raster flag in `utm44-209-709`, copy the candidate configuration to `config-detail.json`, changing only `validation` to `data/chennai/experiments/south-01/validation-detail`. Create its sector directory and copy the normal `reference.json` there. Then:

```sh
POLAM_GEO_CONFIG=data/chennai/experiments/south-01/config-detail.json GEO_REFERENCE_PIXELS=3072 .venv/bin/python -W ignore scripts/geo/render_references.py utm44-209-709
npm exec tsx scripts/extension_road_mesh.ts
node tests/world-extension-raster-detail.mjs
.venv/bin/python -W ignore scripts/geo/diagnose_extension_raster.py
.venv/bin/python scripts/geo/save_extension_candidate.py
.venv/bin/python scripts/geo/write_reports.py
npm run build
node tests/world-extension-gallery.mjs
```

The 768px flag is retained. A separate matched 3072px comparison and actual triangle/source-buffer measurements diagnose the small-feature antialiasing effect; acceptance thresholds are not relaxed. `save_extension_candidate.py` copies only candidate artifacts and comparison pages into their isolated namespaces and verifies the accepted manifest fingerprint. Candidate terrain, constrained continuous profiles and vertical seams remain the next required stage.

## Continuous southern profile candidate

Keep `POLAM_GEO_CONFIG` pointed at the nominal-input candidate configuration while solving/generating derived profiles. This preserves the preceding candidate and the accepted core experiment directory.

```sh
export POLAM_GEO_CONFIG=data/chennai/experiments/south-01/config.json
.venv/bin/python -W ignore scripts/geo/experiment_ribbon_roads.py utm44-208-712
.venv/bin/python -W ignore scripts/geo/audit_ribbon_clearance.py
.venv/bin/python -W ignore scripts/geo/experiment_clearance_solver.py
.venv/bin/python -W ignore scripts/geo/compare_extension_profiles.py
.venv/bin/python -W ignore scripts/geo/experiment_all_ribbons.py
.venv/bin/python -W ignore scripts/geo/pack_ribbon_meshes.py
.venv/bin/python -W ignore scripts/geo/vertical_seams.py
.venv/bin/python -W ignore scripts/geo/terrain_approaches.py --all
.venv/bin/python -W ignore scripts/geo/terrain_seams.py
.venv/bin/python -W ignore scripts/geo/extension_profile_probes.py
npm exec tsx scripts/validate_extension_profiles.ts
WORLD_DATA_ROOT=data/chennai/experiments/south-01/ribbon-elevations/terrain-pilot WORLD_MESH_REPORT=data/chennai/experiments/south-01/validation/profile-mesh-3d.json npm exec tsx scripts/validate_world.ts
unset POLAM_GEO_CONFIG
```

The expansion solver retains accepted source-node heights outside selected cell envelopes and rejects conflicts rather than relaxing those bounds silently. The accepted core profile cache must first be reproduced by the documented core pipeline; its digest is recorded in the candidate delta/seal. The original unrestricted-solver result is retained as evidence, not an accepted regeneration mode.

For profile browser comparisons, copy `config.json` to `config-profiles.json`, setting `output` to `data/chennai/experiments/south-01/ribbon-elevations/terrain-pilot` and `validation` to `data/chennai/experiments/south-01/validation-profiles`. Copy each nominal validation sector's reference.png, reference.json and metrics.json into that new validation directory; bounds/source fields are unchanged. Package using the new configuration, then run:

```sh
WORLD_EXTENSION_DATA_ROOT=data/chennai/experiments/south-01/ribbon-elevations/terrain-pilot WORLD_EXTENSION_VALIDATION_ROOT=data/chennai/experiments/south-01/validation-profiles WORLD_EXTENSION_REPORT_ROOT=data/chennai/expansion/south-01/profiles WORLD_EXTENSION_LABEL='Continuous-profile candidate' node tests/world-extension-candidate.mjs
POLAM_GEO_CONFIG=data/chennai/experiments/south-01/config-profiles.json .venv/bin/python scripts/geo/compare.py
WORLD_FLIGHT_CANDIDATE_ROOT=data/chennai/experiments/south-01/ribbon-elevations/terrain-pilot WORLD_FLIGHT_REPORT_ROOT=data/chennai/expansion/south-01/profiles node tests/world-flight.mjs
```

Repeat the separate 3072px diagnostic using `config-profiles-detail.json` with validation directory `validation-profiles-detail`. `WORLD_EXTENSION_DATA_ROOT`, `WORLD_EXTENSION_DETAIL_ROOT`, `WORLD_EXTENSION_TRIANGLES`, `WORLD_EXTENSION_VALIDATION_ROOT` and `WORLD_EXTENSION_REPORT_ROOT` select the profile dataset/diagnostic paths in the triangle-export, detailed-browser and diagnosis scripts; use `diagnostic-profile-road-triangles.json` to retain the nominal diagnosis. Then run `save_extension_profiles.py`, `write_reports.py`, `npm run build`, and `WORLD_EXTENSION_GALLERY=profiles node tests/world-extension-gallery.mjs`. The seal enforces all current gates and confirms source fields/accepted baselines before saving; it does not promote the dataset.


## Accepted153-cell runtime after south-01 integration

Default `pipeline_scope.settings()` now reads `master/runtime-scope.json` and the merged source catalogue. `profile_archive.accepted_profiles()` loads the portable gzipJSON archive and checks its source-road hash; no Cloud-only pickle is required to read accepted profiles. Explicit candidate configs still constrain writes beneath `data/chennai/experiments/`. Core-only extraction scripts now refuse to overwrite an integrated catalogue. Historical south-01 acquisition/sealing scripts require the pre-integration baseline; replay them at b4944c9 in an isolated checkout.

Read-only runtime checks (run at repository root; output reports are refreshed):

```sh
.venv/bin/python -W ignore scripts/geo/validate_geometry.py
.venv/bin/python scripts/geo/seams.py
WORLD_COVERAGE_CHECK=1 .venv/bin/python scripts/geo/coverage_surface.py
WORLD_DATA_ROOT=public/world WORLD_SEAM_REPORT=data/chennai/validation/runtime-vertical-seams.json .venv/bin/python scripts/geo/vertical_seams.py
WORLD_DATA_ROOT=public/world WORLD_SEAM_REPORT=data/chennai/validation/runtime-terrain-seams.json .venv/bin/python scripts/geo/terrain_seams.py
WORLD_DATA_ROOT=public/world WORLD_MESH_REPORT=data/chennai/validation/runtime-mesh-3d.json npm exec tsx scripts/validate_world.ts
npm run build
# With production preview running at 5175:
node tests/world-browser.mjs
WORLD_FLIGHT_SOUTHERN_PUBLIC=1 WORLD_FLIGHT_REPORT_ROOT=data/chennai/validation/browser/south-01 node tests/world-flight.mjs
WORLD_STRESS_SOUTHERN=1 node tests/world-stress.mjs
.venv/bin/python scripts/geo/compare.py
.venv/bin/python scripts/geo/runtime_reports.py
```

The runtime report requires153 public captures,280 seam checks,152 strict coarse map passes plus the separately diagnosed209-709 sampling flag. It refuses to silently relabel that flag. `integrate_south_01.py` is a one-time guarded installer with staged writes/rollback; do not rerun it after integration. Future extensions should stage new source/scope/profile candidates and use the current portable baseline, preserving prior payloads and comparing changed heights outside the proposed region.


## Optional southern footprint reference audit

`acquire_southern_footprint_reference.py` downloads a pinned Overture vector release into `data/chennai/references/south-01-buildings/`. Install `pip install -r scripts/geo/reference-requirements.txt` for the optional, version-pinned `overturemaps` / `pyarrow` packages; it uses those packages and existing authorized network/proxy settings. `audit_southern_footprints.py` checks per-feature geometry lineage, confidence, geometry and overlaps, retaining all rejected reasons and matched reference pairs. Neither script edits the accepted master/building/runtime payloads. The public gallery is linked from the explorer; `node tests/world-footprint-audit.mjs` checks 90 images and 45 matched-bound metadata records on desktop/mobile layouts. Screening is not physical verification; any future rendering must remain a separate, clearly labelled inferred layer.


## Separate inferred-footprint pilot

The pilot is optional and never edits accepted OSM sector payloads. `generate_inferred_pilot.py` tightens overlap screens, clips to the exact projected source scope, writes separate per-cell data with source lineage, and checks the accepted world manifest hash. All pilot heights are an explicit illustrative 6 m.

```sh
.venv/bin/python -W ignore scripts/geo/generate_inferred_pilot.py
npm exec tsx scripts/validate_inferred_mesh.ts
.venv/bin/python -W ignore scripts/geo/validate_inferred_mesh.py
npm run build
# With production preview running at port 5175:
node tests/world-inferred-pilot.mjs
.venv/bin/python scripts/geo/report_inferred_pilot.py
npm run build
node tests/world-inferred-gallery.mjs
```

Actual Float32 caps are checked against original projected vector references in full and roof-only LOD. Fragment groups must be unioned by source ID/cell before comparing split source polygons. Browser captures explicitly suppress inferred geometry during normal source validation. Evidence and the rejected harness iteration are retained in `data/chennai/validation/inferred-south-01/`. Source geometry fidelity is not a physical-footprint or architecture score.


## Scoped road graphs and boundary references

```sh
.venv/bin/python -W ignore scripts/geo/audit_runtime_graph.py
GRAPH_REFERENCE_OVERRIDES=data/chennai/validation/runtime-road-graph/reference-iteration-2.json .venv/bin/python -W ignore scripts/geo/extract_graph_references.py
.venv/bin/python -W ignore scripts/geo/review_runtime_graph.py
.venv/bin/python -W ignore scripts/geo/report_runtime_graph.py
.venv/bin/python -W ignore scripts/geo/plan_boundary_completion.py
npm run build
# Production preview at port 5175:
node tests/world-road-network-gallery.mjs
```

The full source graph and exact-scope clipped graph are separate. Every clipped edge preserves its OSM node identities; only cut endpoints get unique synthetic boundary IDs. No graph edge is created from spatial proximity/crossings. Paths are undirected diagnostic evidence, not legal/physical vehicle routing. The prior 46-component core audit is retained as the migration baseline. The old `audit_conflicts.py` now refuses expanded sources rather than overwriting that historical baseline.

Reference extraction uses the pinned local PBF, not a mixture of current API edits. Explicit override bounds reproduce the second iteration; without overrides, existing saved reference bounds are reused. Six matched reference/runtime-centreline plots record exact bounds/scale and do not pretend to be WebGL captures. `plan_boundary_completion.py` writes a proposal only and never updates the accepted runtime scope or sector data.

### Boundary-halo-01 candidate reproduction

This is a candidate checkpoint against the 153-cell accepted baseline; the seal refuses changed source/runtime hashes. All candidate generator writes stay under ignored `data/chennai/experiments/boundary-halo-01/`. Pinned PBF must already be downloaded with the documented checksum. Use the repository `.venv`, not the system Python.

```bash
.venv/bin/python scripts/geo/extract_boundary_halo.py
.venv/bin/python scripts/geo/prepare_boundary_halo.py
export POLAM_GEO_CONFIG=data/chennai/experiments/boundary-halo-01/config.json
.venv/bin/python scripts/geo/generate.py
.venv/bin/python scripts/geo/validate_geometry.py
.venv/bin/python scripts/geo/validate_candidate_layers.py
.venv/bin/python scripts/geo/render_references.py
.venv/bin/python scripts/geo/audit_boundary_halo_graph.py
.venv/bin/python scripts/geo/experiment_ribbon_roads.py utm44-205-710
.venv/bin/python scripts/geo/audit_ribbon_clearance.py
.venv/bin/python scripts/geo/experiment_clearance_solver.py
.venv/bin/python scripts/geo/compare_extension_profiles.py
.venv/bin/python scripts/geo/audit_retained_profile_support.py
.venv/bin/python scripts/geo/experiment_all_ribbons.py
.venv/bin/python scripts/geo/pack_ribbon_meshes.py
.venv/bin/python scripts/geo/terrain_approaches.py --all
.venv/bin/python scripts/geo/extension_profile_probes.py
WORLD_EXTENSION_ROOT=data/chennai/experiments/boundary-halo-01 npm exec tsx scripts/validate_extension_profiles.ts
.venv/bin/python scripts/geo/terrain_probe_points.py
WORLD_TERRAIN_ROOT=data/chennai/experiments/boundary-halo-01/ribbon-elevations/terrain-pilot WORLD_TERRAIN_VALIDATION=data/chennai/experiments/boundary-halo-01/validation npm exec tsx scripts/validate_terrain.ts
```

Run `.venv/bin/python scripts/geo/stage_boundary_halo_checks.py` after generating terrain to create the following configurations and combined assembly. `config-profiles.json` changes output to `ribbon-elevations/terrain-pilot` while retaining the same validation/source/scope; `config-detail.json` changes validation to `validation-detail`. Run `package_sectors.py` with profile config. `tests/world-extension-candidate.mjs` accepts `WORLD_EXTENSION_DATA_ROOT`, `WORLD_EXTENSION_VALIDATION_ROOT`, `WORLD_EXTENSION_REPORT_ROOT`, `WORLD_EXTENSION_LABEL`; use the candidate profile directory and tracked `expansion/boundary-halo-01/profiles` reports. Run `compare.py` with profile config. The 209-709 raster flag needs the same detailed-browser/export/diagnosis workflow above, additionally setting `WORLD_EXTENSION_ROOT` for `diagnose_extension_raster.py`.

For portal browser inspection use `tests/world-underpass.mjs`: `WORLD_RIBBON_ROOT` is candidate terrain data, `WORLD_UNDERPASS_REFERENCE` is the saved `profiles/underpass-reference.json`, `WORLD_UNDERPASS_REPORT_ROOT` is candidate profiles, and label `boundary-halo`. It uses a source-target camera visit and wheel/touch controls; it is not driving proof. `WORLD_DATA_ROOT`/`WORLD_SEAM_REPORT` select internal actual mesh/terrain seam checks. `scripts/validate_world.ts` accepts `WORLD_DATA_ROOT`/`WORLD_MESH_REPORT`.

A combined isolated assembly links 149 accepted payloads and four candidates, with its own manifest/config/validation; **do not run mutating packaging/coverage generation against symlinks**. Run `WORLD_COVERAGE_CHECK=1` and source/XY/vertical/terrain checks there. Shared edge helpers use polygonal coverage on both sides; coverage itself is independently checked against exact source scope. First-pass unmasked failures remain in `audit/iterations/`.

`save_boundary_halo.py` checks all gates and saves the four payloads, portable full profile archive, matched comparison/detail gallery and checksum seal. It does not install runtime sectors. `npm run build` followed by `node tests/world-boundary-halo-gallery.mjs` checks the production gallery entry, all images/JSON links and mobile layout. `npm test` and `.venv/bin/python -m unittest discover -s tests -p 'test_geo*.py'` cover application/geospatial regressions.

Combined checks (read-only payloads):

```bash
POLAM_GEO_CONFIG=data/chennai/experiments/boundary-halo-01/config-combined.json WORLD_COVERAGE_CHECK=1 .venv/bin/python scripts/geo/coverage_surface.py
POLAM_GEO_CONFIG=data/chennai/experiments/boundary-halo-01/config-combined.json .venv/bin/python scripts/geo/seams.py
WORLD_DATA_ROOT=data/chennai/experiments/boundary-halo-01/combined-world WORLD_SEAM_REPORT=data/chennai/experiments/boundary-halo-01/combined-validation/vertical-seams.json .venv/bin/python scripts/geo/vertical_seams.py
WORLD_DATA_ROOT=data/chennai/experiments/boundary-halo-01/combined-world WORLD_SEAM_REPORT=data/chennai/experiments/boundary-halo-01/combined-validation/terrain-seams.json .venv/bin/python scripts/geo/terrain_seams.py
.venv/bin/python scripts/geo/save_boundary_halo.py
```

### Installed boundary-halo-01 checkpoint

Candidate reproduction above is now historical against **d1843f6**. Use an isolated checkout at that commit to repeat extraction/merge/sealing; the guards intentionally reject changed accepted baselines. Do not rerun `integrate_boundary_halo.py` after installation. It stages source/scope/profile/payload bytes together, swaps the runtime manifest last, and rolls back on exceptions. The historical runtime archive is `validation/runtime-history/south-153/`; restore its source metadata/profile/manifest/four payloads together and recover old master GeoJSON from d1843f6 if rollback is needed.

Current read-only payload validation (report writes only):

```bash
.venv/bin/python scripts/geo/validate_geometry.py
WORLD_COVERAGE_CHECK=1 .venv/bin/python scripts/geo/coverage_surface.py
.venv/bin/python scripts/geo/seams.py
WORLD_DATA_ROOT=public/world WORLD_SEAM_REPORT=data/chennai/validation/runtime-vertical-seams.json .venv/bin/python scripts/geo/vertical_seams.py
WORLD_DATA_ROOT=public/world WORLD_SEAM_REPORT=data/chennai/validation/runtime-terrain-seams.json .venv/bin/python scripts/geo/terrain_seams.py
WORLD_DATA_ROOT=public/world WORLD_MESH_REPORT=data/chennai/validation/runtime-mesh-3d.json npm exec tsx scripts/validate_world.ts
.venv/bin/python scripts/geo/audit_boundary_halo_graph.py
.venv/bin/python scripts/geo/audit_boundary_optional_layer.py
```

With production preview on 5175, `WORLD_SECTORS=utm44-205-710,utm44-205-711,utm44-208-709,utm44-209-709 node tests/world-browser.mjs` runs core/control checks and recaptures four changed cells; copy its targeted report to `validation/browser/boundary-halo-01/report.json`. `WORLD_STRESS_BOUNDARY=1 node tests/world-stress.mjs` checks five cycles over nine locations. `WORLD_FLIGHT_BOUNDARY_PUBLIC=1 WORLD_FLIGHT_REPORT_ROOT=data/chennai/validation/browser/boundary-halo-01 node tests/world-flight.mjs` exercises real keyboard entry into added coverage and return. Initial camera positioning is disclosed; neither test uses candidate HTTP substitution.

`compare.py`, `coverage.py` and `sector_index.py` refresh current gallery/coverage. `write_reports.py` routes to `boundary_runtime_reports.py`, which checks all current gates/149 retained payload hashes and explicitly records four fresh captures plus 149 inherited captures. Build after public artifacts change. `WORLD_BOUNDARY_GALLERY_REPORT_ROOT=data/chennai/validation/browser/boundary-halo-01/gallery node tests/world-boundary-halo-gallery.mjs` checks the installed-evidence gallery without overwriting the historical candidate gallery test. Historical south-01 graph scripts are guarded; current topology is recorded by `audit_boundary_halo_graph.py`, and earlier six-component reference evidence remains untouched.

### Integrated southern source conflicts

`audit_southern_conflicts.py` performs unique footprint/at-grade-buffer triage on installed scope minus the original core. It is distinct from `audit_southern_footprints.py`, the preserved Overture lineage audit. Run the conflict audit, `acquire_footprint_history.py`, and `review_southern_footprints.py` with `.venv/bin/python scripts/geo/…`. Build production; with preview on 5175, run `node tests/world-footprint-conflicts.mjs`; then run `report_southern_footprints.py`, rebuild, and run `node tests/world-footprint-gallery.mjs`.

`atlas.focusBounds([west,south,east,north])` is a diagnostic capture helper for 50–4000 m square EPSG:32644 bounds. It loads the intersecting production cells and uses a flat north-up orthographic view; captures must use a square viewport. It is not a driving/exploration test or a clearance proof. These reports preserve all source/runtime geometry and leave physical conflicts unresolved.

### South-02 isolated candidate

Run `plan_south02.py`, `extract_south02.py`, `prepare_south02.py`, then `audit_south02.py` with the virtualenv Python. Exact source and scope guards protect the current runtime. Source/reference evidence is tracked in `data/chennai/expansion/south-02/`; reconstructed merged inputs/configs stay under ignored `data/chennai/experiments/south-02/`. Next generation/validation commands must set `POLAM_GEO_CONFIG=data/chennai/experiments/south-02/config.json`. Nominal heights are unaccepted until continuous profiles, actual geometry, all neighbouring seams and browser evidence pass.

## Exact renderer indexing checkpoint

Final generated meshes reuse vertices only when every Float32 attribute bit matches. Source data, ordered triangle attributes and map pixels remain unchanged. `scripts/validate_exact_index.ts` compares all 180 actual mesh pairs, including typed-array byte totals and construction cost. `WORLD_INDEX_PUBLIC=1 node tests/world-indexed-maps.mjs` compares all default-production maps to accepted captures; requires the preview on port 5175. `WORLD_RENDER_INDEX=1 node tests/world-render-cost.mjs` repeats matched camera/preset samples using `?geometry=expanded` as the diagnostic baseline. These are software-WebGL checks.

The historical no-MSAA/FXAA experiments were rejected. FXAA reproduction requires the archived recipe in `validation/render-cost-01/fxaa/`; the harness refuses to claim it ran if that recipe is absent. `report_render_cost.py` publishes measured evidence and appends current report sections; its source/manifest hashes identify the tested implementation.

## Reusable southern acquisition commands

`plan_southern_band.py south-03 80.18 12.72 80.32 12.78` writes a new measured proposal and refuses to overwrite an existing proposal. `southern_band.py acquire south-03`, `prepare south-03`, and `references south-03` reuse guarded ten-layer extraction, exact-ID merge, road-width rebuild closure and independent source reference generation. Run with `.venv/bin/python scripts/geo/…`. The source scan still processes the regional PBF; clipping area alone does not determine cost.

Use `POLAM_GEO_CONFIG=data/chennai/experiments/south-03/config.json` for nominal/profile generation. `southern_band.py stage-checks south-03` creates profile configs and a **read-only symlink** combined regression assembly after terrain generation. Never run generation/packaging on the combined assembly. `optional-overlaps south-03` checks retained optional fragments against new mapped geometry. Historical south-02 helpers retain their defaults. `world-flight.mjs` accepts `WORLD_FLIGHT_BAND='{"id":"south-03","start":[80.24,12.795],"boundary":12.78}'` for explicit continuous-keyboard boundary checks; initial positioning and candidate HTTP substitution remain disclosed.

`seal_southern_band.py south-03` enforces source/profile/mesh/coverage/seam/graph/browser/travel/resource gates before archiving a candidate and publishing its evidence gallery. Counts come from the measured proposal and source reports. The optional preview remains explicitly unverified. Run `WORLD_GALLERY_BAND=south-03 node tests/world-southern-gallery.mjs` after building the gallery; it checks all images, JSON links and a 390px layout. The candidate's zero terrain/portal samples mean none exist in its generated scope, not a clearance certification.

## South-03 installed checkpoint

The accepted world contains 207 cells. `integrate_southern_band.py south-03` is a **historical one-time install** against sealed commit 415afef; baseline guards reject reinstallation. Previous metadata/profiles/nine payloads/reports live in `data/chennai/validation/runtime-history/before-south-03/`; previous master GeoJSON is at 415afef. Restore those together and remove the 27 added payloads for rollback. Do not mix old source, profiles and manifests.

Installed validation uses default source settings, `validate_geometry.py`, `coverage_surface.py` with `WORLD_COVERAGE_CHECK=1`, `seams.py`, `vertical_seams.py`, `terrain_seams.py`, `validate_world.ts`, `audit_south02_graph.py south-03` and `audit_graph_clipping.py`. Set report/data paths as in the previous installed example. `report_southern_runtime.py south-03` checks manifest/scope/payload identities and all production gates before updating reports; `write_reports.py` routes to it for this/latest generic southern integration.

With preview on 5175, `WORLD_SECTORS` is the comma-separated list from the sealed `selected_cells`; run `world-browser.mjs`, then copy `browser/targeted-report.json` to `browser/south-03/report.json`. Run `world-flight.mjs` with the explicit band JSON above **without** `WORLD_FLIGHT_CANDIDATE_ROOT`; set `WORLD_FLIGHT_REPORT_ROOT=data/chennai/validation/browser/south-03`. Run `world-stress.mjs` with `WORLD_STRESS_BOUNDARY=1`, `WORLD_STRESS_CELLS=utm44-205-703,utm44-206-704,utm44-208-705,utm44-209-706`, `WORLD_STRESS_REPORT_ROOT=data/chennai/validation/browser/south-03`, and **without** `WORLD_STRESS_CANDIDATE_ROOT`. The reporter refuses candidate-substitution results as installed evidence. Refresh `compare.py`, `sector_index.py`, `coverage.py`, then reports and build. Use `WORLD_GALLERY_REPORT_ROOT=data/chennai/validation/browser/south-03/gallery` to preserve the sealed candidate gallery check.

## South-04 coastline and sampling safeguards

`coastline.py` classifies polygonised directed OSM shorelines in a rectangular envelope, then clips to the exact coverage polygon. Incomplete or ambiguous faces fail closed. `validate_coastline_sides.py` independently checks sea/land normal probes and retained-cell equivalence. Run it with the candidate profile config, then without a config after installation. Four regression tests cover stepped scope, islands, incomplete coast and long crossing segments.

For offshore sampling cell 212-702, `prepare_sea_crop.py south-04 utm44-212-702` prepares matched 100 m reference bounds; `world-sea-crop.mjs` captures the actual candidate with explicit HTTP substitution. `export_sea_triangles.ts` exports only actual indexed water triangles, excluding the reference background. `diagnose_sea_raster.py` reads `WORLD_EXTENSION_ROOT`, `WORLD_EXTENSION_REPORT_ROOT`, and `WORLD_EXTENSION_TRIANGLES`; preserve full-sector flags and proof hashes. See the script defaults for legacy paths. The candidate seal checks diagnosis hashes, triangle geometry and matched crop rather than lowering categorical thresholds. The gallery test also opens all four detail images and JSON links at 390px.

Use the generic southern pipeline with `south-04`. Its production flight band is `{"id":"south-04","start":[80.22,12.735],"boundary":12.72}`; resource cells are `utm44-203-700,utm44-205-701,utm44-208-701,utm44-211-702`. Production runs must omit candidate-root overrides. The combined stress harness rejects empty core visits and preserves retained cells while substituting candidates.

## Central Chennai version-1 focus

The user narrowed the goal to 16 central areas and deferred Valasaravakkam. `audit_central_focus.py` recreates the active polygon, source anchors and frontend selector data; it preserves the original 17-location audit in the checked-in history folder. `validate_central_focus.py` independently compares all focused source layers and shared-node topology. Window-clipping diagnostics use untrimmed opposite geometry before applying the unchanged 2 mm tolerance; raw clipped metrics remain visible and tests reject true missing/displaced features.

After `npm run build` with production preview on 5175, `node tests/world-central-focus.mjs` checks 16 actual selector visits, controls and 40 matched production captures. `WORLD_FLIGHT_REPORT_ROOT=data/chennai/focus/central-neighbourhoods/browser node tests/world-flight.mjs` starts through the Chepauk selector and performs actual keyboard travel toward Alwarpet and back. Its historical non-default candidate/band modes remain explicitly separate. Run `report_central_focus.py`, rebuild and `node tests/world-central-gallery.mjs` to publish and check the active gallery. Root validation/performance reports describe this narrower release; larger-runtime evidence remains preserved.

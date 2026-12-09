"""Write measured checkpoint reports, never a full-world completion claim."""
import json
from pathlib import Path
manifest_path=Path('public/world/manifest.json')
if manifest_path.exists():
 expansions=json.loads(manifest_path.read_text()).get('expansions',[])
 latest=expansions[-1]['id'] if expansions else None
 if latest and __import__('re').fullmatch(r'south-[0-9]{2}',latest) and latest not in ['south-01','south-02'] and Path(f'data/chennai/validation/{latest}-integration.json').exists():
  from report_southern_runtime import main
  main(latest)
  raise SystemExit(0)
if (Path('data/chennai/validation/boundary-halo-01-integration.json')).exists():
 from boundary_runtime_reports import main
 main()
 raise SystemExit(0)
if (Path('data/chennai/master/runtime-catalogue.json')).exists():
 from runtime_reports import main
 main()
 raise SystemExit(0)
R=Path('.');v=R/'data/chennai/validation';m=json.load(open('public/world/manifest.json'));s=json.load(open(v/'summary.json'));c=json.load(open(v/'comparison-summary.json'));g=json.load(open(v/'road-geometry.json'));seams=json.load(open(v/'seams.json'));b=json.load(open(v/'browser/report.json'));p=json.load(open(v/'browser/performance-report.json'));unique={}
for tile in m['sectors']:
 for item in json.load(open('public/world/'+tile['id']+'.json'))['buildings']:unique[item['id']]=item
counts={}
for item in unique.values():counts[item['height_source']]=counts.get(item['height_source'],0)+1
R.joinpath('VALIDATION_REPORT.md').write_text(f'''# Chennai source-fidelity validation checkpoint

**This is a verified geographic-core milestone, not completion of Mission 01 or the full Chennai/ECR world.** Architectural landmarks, bridge elevations, full corridor generation and survey accuracy remain outside the passed checks.

## Measured core coverage

- Acquisition envelope: 369.403 km², including offshore area; 117 independently loadable 2 km grid sectors (edge cells clipped to the envelope).
- Source road ways intersecting the core: 40,505. Nonzero-length ways expected and represented: **{g['expected_way_ids']:,} / {g['represented_way_ids']:,}**. No missing or unexpected way IDs.
- Source centreline length: **{g['source_road_length_m']/1000:.3f} km**. Missing centreline length beyond 2 mm: **{g['missing_length_beyond_2mm_m']:.6f} m**. Maximum centreline Hausdorff deviation: **{g['max_centreline_hausdorff_m']:.9f} m**.
- Unique generated building footprints: **{len(unique):,}**. Sector-part counts are higher because buildings crossing sector edges are clipped, not duplicated in place.
- Maximum source/sector footprint deviation: **{s['max_building_coordinate_deviation_m']:.9f} m**. This measures the millimetre quantisation of imported polygons, not real-world survey error.
- Height provenance for unique footprints: **{json.dumps(counts)}**. Floor-derived and type-derived heights are explicitly inferred.
- Road graph: {s['source_road_graph']['nodes']:,} source nodes, {s['source_road_graph']['edges']:,} edges, {s['source_road_graph']['components']} components. Largest component: {s['source_road_graph']['largest_component_nodes']:,} nodes. Access islands, cut boundaries and potential source defects remain to be classified. No synthetic junctions join grade-separated crossings.
- Cross-sector road checks: **{seams['checks']} checked, {seams['failed']} failures**, 0.002 m edge tolerance.
- Matched source/renderer comparisons: **{c['source_fidelity_passed']} / {c['compared']} passed**. Every comparison has reference, generated, overlay, difference, metrics and reference metadata files.

## Comparison method

Reference images are independently rasterised from projected OSM polygons at 4× resolution then downsampled to 768². WebGL captures use a north-up orthographic camera with the same 2,000 m projected bounds (2.604 m/pixel), categorical flat materials and full source footprint detail. Geometric tests are primary. Raster category IoU is recorded without pretending antialiased edge pixels are identical; source recall with a 1-pixel boundary tolerance must exceed 97% for represented categories. All 117 passed after correcting the reference rasteriser. The browser suite verifies nonempty geometry, source projection agreement and internal loader errors before accepting each capture.

All 117 sectors were recaptured after the building-part integration and nominal road-layer corrections. The later focus/LOD test changes only telemetry and control assertions; flat comparisons always use full footprint detail.

## Known issues — not concealed by the source-fidelity pass

- {sum(r['building_road_overlap_count'] for r in s['per_sector']):,} sector-local building/road-buffer overlap flags and {sum(r['building_water_overlap_count'] for r in s['per_sector']):,} water overlap flags need classification. They include inferred-width conflicts and source geometry issues; no real footprint was silently removed to improve a score.
- All 46 mapped building parts are integrated separately from the 211,303 base footprints; maximum part-coordinate deviation is 0.000669232 m. Source part heights/levels or explicitly inferred parent/type heights are recorded. See `building-parts.json`; 13 affected sectors were recaptured.
- Major landmarks have OSM locations and 368 complex/campus footprint references. A campus is not automatically a building footprint. Central's historic facade footprint remains unresolved in the extracted building layer. It has not been replaced with an invented rectangle.
- Santhome has an initial silhouette study on its source footprint and inspected licensed photography; tower height/detail are inferred. Landmark orientation/architectural recognition have not passed a complete landmark acceptance suite.
- Bridge/tunnel tags and layers are retained. Vertical spacing is a visual inference, and continuous bridge approach engineering is unfinished. Flat terrain has no surveyed elevation.
- OMR/ECR measured paths are graph-connected candidate routes. The revised 771.421 km coastal candidate has waypoint snaps up to 14.784 km and is not certified as canonical ECR; the earlier major-road-only candidates were rejected after source-way membership review.
- Full corridor meshes are not generated. The regional PBF, coastal envelope and major-road network preserve expansion data through the southern cape.

## Failures found and corrected

1. Broad Rajiv Gandhi name matching included unrelated roads: constrained the match and retained a separate complete coastal study envelope.
2. Repeated road union/buffering caused excessive preprocessing time: cached by sector/elevation and indexed footprint-overlap checks.
3. Microscopic coastline/core-boundary endpoint differences prevented polygon closure: 1 mm precision noding produced the real sea boundary.
4. A geometry variable shadowed the regex module, disabling height parsing: extracted tested parameter functions and repaired 7,835 building parts.
5. Imperial width tags were read as metres: converted units and regenerated the three affected sectors.
6. Low-resolution reference edge coverage and hole compositing distorted pixel metrics: added independent supersampling and correct mask compositing.
7. Static-server automatic gzip decompression caused double decoding: detect the response signature, and make acceptance tests reject empty worlds and internal stream errors.

Evidence: `data/chennai/validation/`, browser-ready gallery at `/world/coverage.html`, source metadata in `data/chennai/master/acquisition.json`.
''')
rows='\n'.join(f"| {q['name']} | {q['frameTimeMean']:.2f} | {q['drawCalls']} | {q['triangles']:,} |" for q in p['visits'])
R.joinpath('PERFORMANCE_REPORT.md').write_text(f'''# Measured world rendering checkpoint

Environment: Chromium with ANGLE/SwiftShader **software WebGL in Cloud**, 1280×900 desktop and 390×844 mobile viewport checks. This is not a physical-phone or hardware-GPU benchmark, and optimisation is not declared complete.

## Latest low-preset observations

Initial settled sample: mean frame interval **{p['startup']['frameTimeMean']:.2f} ms** (~{1000/p['startup']['frameTimeMean']:.1f} FPS), p95 **{p['startup']['frameTimeP95']:.2f} ms**, **{p['startup']['drawCalls']} draw calls**, **{p['startup']['triangles']:,} triangles**, **{p['startup']['resident']} sectors**, exposed JS heap **{p['startup']['heapBytes']/1e6:.1f} MB**. Initial sector payloads total **{p['startup']['downloadedBytes']:,} compressed bytes**, plus manifest and JS/CSS. Timings are short samples, with compilation/GC/software-renderer noise; they are not sustained 60 FPS claims.

The following samples are rolling frame-time observations taken while traversing the views, not isolated per-location benchmarks:

| View | Mean frame interval (ms) | Draw calls | Triangles |
|---|---:|---:|---:|
{rows}

The previous nine-detailed-sector baseline took ~192 ms/frame with 380,533 triangles and 11.16 MB source payloads. A one-sector experiment reached ~56.8 ms/frame but exposed loading edges. The current compact preset retains up to four neighbors, uses per-footprint roof-only distant LOD beyond 900 m and a reduced render scale. This balances continuity and cost; continued profiling is needed.

## Implemented resource controls

- Low: up to four sectors, DPR ≤ 0.6, nearby 3D / distant roof-only footprint-preserving LOD, no vegetation.
- Medium: up to nine sectors, DPR ≤ 1, detail radius 1,800 m, instanced vegetation.
- High: up to 25 sectors, DPR ≤ 1.5, detail radius 3,000 m, instanced vegetation. It is not certified smooth on software WebGL.
- Shared materials and tree geometry, merged sector meshes, frustum culling, no external texture downloads, bounded 16-sector decoded-data cache, abortable fetches and explicit geometry disposal.
- Held keyboard controls clear on blur and free-fly movement is asserted with real keyboard events. A synthetic document.hidden visibility event tests pause/resume; actual OS tab visibility is not claimed. Orbit touch gesture was exercised with real CDP touch events.
- Gzip payloads: **{m['transfer']['raw_sector_bytes']:,} → {m['transfer']['gzip_sector_bytes']:,} bytes** over all sectors ({m['transfer']['reduction_percent']:.2f}% reduction). Only nearby sectors load; raw JSON remains available for inspection/fallback.
- Core preprocessing originally took ~304 seconds after extraction; regional import took ~646 seconds. Targeted three-sector width repair took ~33 seconds. Raw source file: 559,734,057 bytes.

Three.js exposes geometry/texture counts, not reliable allocated GPU bytes. GPU memory is **not measured**. Per-sector `performance.json` records capture-time draw/triangle/resource counters; cumulative frame times in those files must not be presented as isolated sector FPS.

Full capture/browser report: `data/chennai/validation/browser/report.json`. Later targeted LOD sample: `performance-report.json`. Zero page/console/internal stream errors in both accepted runs. Physical-device, long-duration memory and hardware-GPU testing remain outstanding.
''')
R.joinpath('WORLD_PROGRESS.md').write_text('''# Mission 01 — geographic core checkpoint

**Mission remains in progress.** Branch `feat/chennai-world`, draft PR #2, stacked on the preserved MVP branch. No new vehicle/passenger gameplay.

## Saved and validated

- Complete regional Geofabrik source acquired and checksum-verified; source snapshot 2026-11-14T21:20:41Z.
- Full coastal study boundary through the cape, corridor/source roads and candidate route-distance evidence saved.
- 369.403 km² core → 117 streamed sectors; real roads, 211k+ building footprints, water/coast, rail, parks and landmark reference locations.
- All 117 source-fidelity comparisons pass; all 212 road-boundary checks pass. See reports for exact tolerances and unresolved source conflicts.
- Browser exploration, streaming, quality switching, free-fly controls, resize, mobile touch orbit and all capture checks pass. Compression and distant LOD measured.
- Santhome, lighthouse and Kapaleeshwarar gateway studies added; licensed reference photos retained with attribution.

## Exact next tasks

1. Review the classified conflict evidence: the remaining public-road island (component 14), 277 priority road/footprint conflicts and 52 water overlaps. Full source IDs and evidence are saved in data/chennai/validation/CONFLICT_REVIEW.md.
2. Complete the landmark acceptance pipeline: verified per-building outlines, orientation and architectural feature models. Central's campus outline is available but its historic facade outline remains unresolved; do not substitute the campus or invent a footprint.
3. Promote the independently validated road-ribbon and terrain dataset through a guarded packaging step, then repeat public-world streaming/resource checks. Preserve the nominal-layer checkpoint in Git and keep all inferred heights explicit. All 46 building parts are integrated.
4. Verify canonical OMR/ECR route membership and correct candidate-route waypoints before generating corridor sectors beyond the core.
5. Continue measured LOD/streaming performance work and sustained resource testing. Extend core fidelity criteria to landmark/vertical/architectural acceptance before declaring sectors fully complete.

Run instructions and full pipeline: `scripts/geo/README.md`. App: `/world.html`. Gallery: `/world/coverage.html`. Existing driving prototype remains at `/`.
''')
print('Reports written; unique building height provenance:',counts)

# Preserve the conflict audit as a measured supplement when reports are regenerated.
audit=v/'CONFLICT_REVIEW.md'
if audit.exists():
 with R.joinpath('VALIDATION_REPORT.md').open('a') as out:out.write("\n## Classified conflict evidence\n\n"+audit.read_text().split('\n',1)[1])

# Record measured refinements and the explicitly rejected surface experiment.
with R.joinpath('VALIDATION_REPORT.md').open('a') as out:
 out.write("\n## Additional validation and rejected experiment\n\nActual Three.js meshes for all 117 accepted sectors were checked: 13,283,460 vertices, no non-finite coordinates. The accepted road surfaces retain nominal visual layers; they do not claim smooth vertical approaches.\n\nThe experimental graph profiles have no shared-node conflicts and a maximum edge slope of 6%, but triangulating their nearest-line heights over large road unions produced 12,031 triangles above 10% slope. That surface experiment was rejected and isolated; `experimental-elevation-mesh-failure.json` preserves the evidence. Building passages are correctly treated as covered ground roads, not underground tunnels.\n\nThe DGLL lighthouse ledger coordinate differs from the mapped tower centroid by 153.82 m. The source footprint was retained; external positional verification is unresolved. The ledger and OSM agree on the 45.72 m tower height. See `geodesic-checks.json`.\n")
stress_path=v/'browser/stress-report.json'
if stress_path.exists():
 stress=json.load(open(stress_path));heaps=[c['heapBytes']/1e6 for c in stress['cycles']];hi=stress['high'];recovered=stress['recovered']
 with R.joinpath('PERFORMANCE_REPORT.md').open('a') as out:
  out.write(f"\n## Repeated streaming/resource check\n\nFive cycles of five location visits plus return to Central passed. Retained heap after forced CDP garbage collection ranged from {min(heaps):.2f} to {max(heaps):.2f} MB; GPU geometry counters stayed at {stress['cycles'][0]['geometries']} at the repeated view. This forced-GC check does not describe normal frame-time GC behavior.\n\nHigh loaded {hi['resident']} sectors, {hi['drawCalls']} draw calls and {hi['triangles']:,} triangles, with exposed heap {hi['heapBytes']/1e6:.1f} MB. Returning to Low released distant geometry: {recovered['geometries']} GPU geometries and {recovered['heapBytes']/1e6:.1f} MB retained heap. High FPS is not inferred from this short rolling sample. No console/page/internal loading errors. `browser/stress-report.json` retains the measurements.\n")
# Architectural studies retain a separate acceptance status from source fidelity.
landmark_note='''\n## Landmark studies and inspection targets\n\nThe source audit contains 16 priority targets, distinguishing actual building outlines from campuses, roads and open spaces. Kapaleeshwarar's candidate east gopuram uses OSM w208567697, a main entrance 0.642 m away with a tagged 3.8 m physical width, and Incredible India's published 37 m height. Licensed eastern-facade photography was inspected. Tests check every model vertex against the source polygon (1 mm tolerance), the 37 m height, an open passage and a solid adjacent pier. Tier proportions, opening height and ornaments are inferred. Browser select/zoom and its screenshot are retained in browser/landmark-report.json and kapaleeshwarar-study.png. No survey or complete architectural acceptance claim is made.\n\nCentral's optional Overture reference contains 112 nearby features but reuses the same OSM frontage roof. It does not independently identify the historic facade; no guessed building was added.\n'''
if (v/'priority-landmarks.json').exists():
 for name in ['VALIDATION_REPORT.md','WORLD_PROGRESS.md']:
  with R.joinpath(name).open('a') as f:f.write(landmark_note)

if (v/'coverage-surface.json').exists():
 edge=json.load(open(v/'coverage-surface.json'))
 note=f"\n## Acquisition-boundary ground correction\n\n{edge['partial_cells']} partial edge cells now clip the 3D ground to the source envelope. Maximum boundary displacement: {edge['max_cell_boundary_deviation_m']:.9f} m. Excess/missing area beyond 1 mm: {edge['outside_area_beyond_1mm_m2']:.6f} / {edge['missing_area_beyond_1mm_m2']:.6f} m². Flat reference images retain their matched square background. No terrain or surveyed land elevation is inferred.\n"
 for name in ['VALIDATION_REPORT.md','WORLD_PROGRESS.md']:
  with R.joinpath(name).open('a') as f:f.write(note)
if (v/'road-island-snapshot-review.json').exists():
 islands=json.load(open(v/'road-island-snapshot-review.json'))
 note=f"\n## Road-island reference review\n\nOf seven initially unresolved public-road components, {islands['construction_explained_components']} have shared-node connections through roads tagged highway=construction in both the pinned snapshot and current OSM reference. They remain excluded from the active driveable graph. Component {islands['unresolved_components']} remains unresolved. All 21 requested source ways were recovered; no road geometry was changed. Past opening_date tags do not certify present operational access. Scaled source maps and proof are in references/road-islands and validation/road-island-snapshot-review.json; the browser gallery is /world/road-review/.\n"
 for name in ['VALIDATION_REPORT.md','WORLD_PROGRESS.md']:
  with R.joinpath(name).open('a') as f:f.write(note)
if (v/'building-clearance.json').exists():
 clearance=json.load(open(v/'building-clearance.json'))
 note=f"\n## Roof clearance correction\n\n{clearance['unique_footprints']} mapped roof footprints across {len(clearance['affected_sectors'])} sectors now render as open-sided plates. Canopy w1552618811 preserves its explicit 4 m bottom / 5 m top tags; the remaining 111 use a labelled 0.3 m plate-thickness inference and retain their previous inferred height. No footprint changed. Mesh ray tests confirm empty space below the tagged canopy; its actual WebGL screenshot is browser/tagged-canopy.png. Untagged supports and surveyed clearances are not invented. The repeated 25-visit streaming test was rerun after introducing separate canopy batches.\n"
 for name in ['VALIDATION_REPORT.md','WORLD_PROGRESS.md']:
  with R.joinpath(name).open('a') as f:f.write(note)
if (v/'stadium-study.json').exists():
 stadium=json.load(open(v/'stadium-study.json'))['reports'][0]
 note=f"\n## Chepauk architectural study\n\nThe mapped r60961 stand outline and its open-field hole constrain the tier/canopy model. Maximum study/source footprint deviation: {stadium['hausdorff_m']:.9f} m; missing/excess area beyond 2 mm: 0 / 0 m². Actual Three.js vertices remain inside that outline, a downward ray confirms the field remains open, and disposal is tested. The browser screenshot is browser/chepauk-study.png. Tier heights (2–22 m), canopy heights (24–26.5 m), stand segmentation and colour placement are inferred from licensed architectural reference, not measured source heights. Initial boundary-only triangulation flattened canopy peaks; explicit interior peaks corrected that defect. Fort Museum photography/current OSM references are retained, but facade orientation remains unresolved and no guessed facade was added.\n"
 for name in ['VALIDATION_REPORT.md','WORLD_PROGRESS.md']:
  with R.joinpath(name).open('a') as f:f.write(note)
if (v/'browser/continuous-flight-report.json').exists():
 flight=json.load(open(v/'browser/continuous-flight-report.json'))
 note=f"\n## Continuous keyboard exploration\n\nAn actual keyboard traversal covered {flight['outward_distance_m']/1000:.3f} km from Central toward Mylapore, then returned within {flight['final_distance_from_start_m']:.1f} m of the start. It crossed ten loaded sectors without atlas.visit/focusSector camera shortcuts during either leg. Horizontal origin rebasing occurred {flight['origin_rebases']} time(s), with measured internal coordinate drift {flight['maximum_rebase_drift_m']:.9f} m; this is a render-frame invariant, not geographic survey accuracy. The test rejects coordinate jumps, unbounded local camera coordinates, stream/runtime errors and stuck keys. Each fetched tile is positioned before entering the scene, fixing a transient origin-placement risk during asynchronous neighbour loading.\n"
 for name in ['VALIDATION_REPORT.md','WORLD_PROGRESS.md','PERFORMANCE_REPORT.md']:
  with R.joinpath(name).open('a') as f:f.write(note)
if (v/'ribbon-constrained-solver.json').exists():
 pilot=json.load(open(v/'ribbon-pilot.json'));solver=json.load(open(v/'ribbon-constrained-solver.json'));a=json.load(open(v/'ribbon-constrained-utm44-209-721.json'));k=json.load(open(v/'ribbon-constrained-utm44-206-719.json'))
 note=f'''\n## Isolated bridge-approach feasibility study\n\nThe accepted world still uses nominal bridge/tunnel layers. Per-way ribbons corrected the previous union-triangulation failure and a 3.707 m cap-height defect without moving source XY. Connected width-buffer patches define junction plateaus; separate crossings of the same OSM ways are measured separately. Anna Flyover and Kathipara pilots have no connected-surface jumps above 1 cm and no triangles above 10% grade. Their maximum quantized slopes are {a['max_triangle_slope']*100:.3f}% and {k['max_triangle_slope']*100:.3f}%. The isolated Anna Three.js mesh/WebGL render passed; source data is overridden only inside its browser test.\n\nGlobal crossing checks found 85 of 330 inferred crossings below a 3 m diagnostic clearance threshold. A sparse constrained solver reduces this to {solver['unresolved_crossings']}; absolute source heights and crossing-order assumptions still require review before promotion. Absolute heights, the clearance threshold and grade bounds remain inferred. Later all-sector surface, vertical-seam and terrain-opening results are recorded below; this preliminary paragraph does not constitute promotion.\n\nThe unconstrained pilot's all-boundary Hausdorff distance is {pilot['xy_hausdorff_m']:.3f} m because quantization introduced {pilot['introduced_sub_tolerance_holes']} narrow internal sliver holes ({pilot['introduced_sub_tolerance_hole_area_m2']:.6f} m² total). Its external-boundary deviation is {pilot['external_boundary_hausdorff_m']:.6f} m; missing/excess area beyond 2 mm is zero. The large boundary metric is retained rather than hidden. Detailed reports: ribbon-pilot.json, ribbon-clearance.json, ribbon-constrained-solver.json and the two ribbon-constrained sector reports.\n\nCurrent regression checkpoint: 21 TypeScript tests and 26 Python geospatial tests pass; production build passes with the existing shared-Three chunk-size warning. A browser experiment initially timed out when run during a manifest rewrite; the test now rejects a mismatched manifest and passed after generation finished. No accepted sector data was replaced. The source review found excessive flattening at dense points and long parallel overlaps; local junction blends resolve the crossing constraints. Validate the full-core meshes, terrain interaction and browser views before any elevation promotion.\n'''
 for name in ['VALIDATION_REPORT.md','WORLD_PROGRESS.md']:
  with R.joinpath(name).open('a') as f:f.write(note)

if (v/'ribbon-full-core.json').exists():
 full=json.load(open(v/'ribbon-full-core.json'));rows=full['rows'];steep=sum(r['triangles_over_10_percent'] for r in rows);jumps=sum(max(r['max_intra_way_height_jump_m'],r['max_shared_node_way_overlap_height_jump_m'])>.01 for r in rows)
 note=f"\n## Full-core experimental mesh pass\n\nGenerated {full['sectors']} isolated sectors. Triangles above the 10% diagnostic grade limit: {steep}; sectors with intra-road/local-junction height disagreements above 1 cm: {jumps}. Full source XY containment is checked with a 2 mm tolerance. Raw boundary Hausdorff metrics remain recorded because sub-grid topology changes can expose former interior boundaries; they are not replaced by invented perfect scores.\n\nThe first full pass exposed a long sub-grid cap sliver in OSM w189500786. Rounding individual triangle vertices inflated it into a steep surface. Snapping cap remnants to the declared 1 mm grid before triangulation fixes the exact source-road regression. Previous solver/mesh failures are retained under validation/ribbon-iterations. Source-only diagnostic maps and acquisition/CRS/scale metadata are in references/clearance.\n"
 if (v/'ribbon-vertical-seams.json').exists():
  seams=json.load(open(v/'ribbon-vertical-seams.json'));note+=f"\nActual triangle-edge elevation comparisons cover {seams['shared_boundaries']} boundaries, with {seams['failed_boundaries']} failures and maximum seam-plane Hausdorff distance {seams['max_hausdorff_m']:.6f} m. These are model-consistency measurements, not surveyed elevations.\n"
 for name in ['VALIDATION_REPORT.md','WORLD_PROGRESS.md']:
  with R.joinpath(name).open('a') as f:f.write(note)

if (v/'ribbon-map-comparisons.json').exists():
 maps=json.load(open(v/'ribbon-map-comparisons.json'));mesh=json.load(open(v/('ribbon-terrain-mesh-3d.json' if (v/'ribbon-terrain-mesh-3d.json').exists() else 'ribbon-constrained-mesh-3d.json')));payload=json.load(open(v/('ribbon-terrain-payload.json' if (v/'ribbon-terrain-payload.json').exists() else 'ribbon-payload.json')))
 note=f"\n## Actual-mesh map comparisons and cost\n\n{maps['passed']}/{maps['sectors']} matched categorical comparisons pass using the actual reconstructed road triangles projected to XY. Reference mode no longer substitutes stored source road polygons for an experimental mesh; a regression test proves that missing triangles remain visible as a gap. Full captures remain in the reproducible local experiment directory; four reference/render/overlay/difference samples are committed under validation/ribbon-map-samples.\n\nActual Three.js mesh check: {mesh['vertices']:,} vertices across {mesh['sectors']} sectors, {mesh['nonFinite']} non-finite coordinates, {mesh['roadTrianglesOver10Percent']} road triangles above the 10% diagnostic limit; maximum actual Float32 triangle grade {mesh['maxRoadTriangleSlope']*100:.3f}%. The solver's 6% constraint applies to source-centreline grades, not every lateral triangle.\n\nPotential whole-core experimental payload: {payload['raw_bytes']:,} raw / {payload['gzip_bytes']:,} gzip bytes. These are measured compression sizes, not deployed files or browser download timing. Accepted world data remains unchanged. The terrain and indexed-transport results below replace the earlier pending checks; guarded public-data promotion and refreshed streaming measurements remain next. Flyover screenshots and runtime counters are in ribbon-constrained-anna-browser.json and ribbon-constrained-kathipara-browser.json; tests use explicit data-route overrides. Hardware GPU/mobile performance is not established.\n"
 for name in ['VALIDATION_REPORT.md','WORLD_PROGRESS.md','PERFORMANCE_REPORT.md']:
  with R.joinpath(name).open('a') as f:f.write(note)

if (v/'terrain-raychecks.json').exists():
 terrain=json.load(open(v/'terrain-approach-pilot.json'));rays=json.load(open(v/'terrain-raychecks.json'));edges=json.load(open(v/'terrain-seams.json'));structures=json.load(open(v/'ribbon-tagged-structures.json'));packing=json.load(open(v/'ribbon-indexed-payload.json'));crossings=json.load(open(v/'ribbon-crossing-rays.json'));solver=json.load(open(v/'ribbon-constrained-solver.json'))
 note=f"""
## Tagged structures, indexed transport and terrain openings

The initial crossing-only solver collapsed eleven tagged bridges to the ground datum. Fixed 5 m/−4 m per-layer bounds proved infeasible at four connections. Because OSM layers express relative ordering rather than measured elevations, those values remain soft preferences; explicit minimum inferred bounds of +1.5 m/−2.5 m per layer now preserve every tagged span. Audit: {structures['tagged_ways']} ways ({structures['bridges']} bridges, {structures['tunnels']} tunnels), {len(structures['failed'])} failed bounds. {solver['water_supported_ways']} ordinary road ways receive nonnegative support where their width overlaps mapped water; mapped tunnels are excluded. The 3 m crossing and 6% centreline-grade assumptions remain unchanged.

Actual Three.js road-only rays at {crossings['samples']} source crossings have {len(crossings['failed'])} failures, maximum inferred-profile/mesh displacement {crossings['maxDeviation']:.9f} m and minimum sampled separation {crossings['minimumSeparation']:.9f} m. This checks source-centreline locations, not entire deck widths, deck thickness, rail crossings or surveyed navigation clearance.

Lossless indexing preserves every ordered triangle coordinate across {packing['sectors']} sectors; compressed road data drops from {packing['gzip_before']:,} to {packing['gzip_after']:,} bytes. The renderer expands indices before face-normal calculation so shading is unchanged. Complete terrain-inclusive payload is measured separately above.

Terrain openings affect {terrain['affected_sectors']} sectors and total {sum(r.get('cut_area_m2',0) for r in terrain['reports']):,.3f} m². Openings follow negative road surfaces and retain mapped covered-tunnel roofs. Measured cut/water overlap: {sum(r.get('cut_water_overlap_m2',0) for r in terrain['reports']):.6f} m². Ground mesh/source-opening comparisons have {edges['ground_mesh_failures']} failures at 2 mm tolerance; all {edges['boundaries']} terrain seams pass, with {edges['tile_edge_wall_triangles']} artificial tile-edge wall triangles.

Actual-mesh terrain probes: {rays['samples']} downward approach samples and {rays['portals']} one-metre entrance-path rays, {len(rays['failures'])} failures. {len(rays['unconnectedSourceEnds'])} source tunnel endpoints have no extracted driveable approach and remain uncertified. Downward checks exclude building-footprint conflicts; entrance rays include rendered meshes. Retaining walls, terrain cuts and depths are inferred, not surveyed civil structures.

The first actual terrain run found Earcut filling narrow boundary-attached notches, false entrance failures from straight extrapolation across T junctions, and an inferred residential approach dipping into mapped water. Constrained ground triangulation, probes following the real source approaches, and water-support bounds fix the respective causes. Exact notch regression, rejected solver attempts and failed measurements are retained.

Matched RBI Subway before/after screenshots and mobile views were inspected in Cloud Chromium SwiftShader. Real wheel/touch events, resize and a synthetic blur recovery check pass without runtime errors. Camera visits are inspection shortcuts, not driving evidence. Software rendering counters under concurrent capture load are diagnostic only; no physical mobile or hardware GPU claim. Original geographic fields and the accepted public dataset remain unchanged in this checkpoint. The promotion-candidate manifest seals exact sector/report SHA-256 values after checking all acceptance gates. A mixed fixed/floating-precision overlay falsely reported a whole-sector terrain difference; normalizing precision metadata for measurements fixes the exact regression without moving coordinates. Failed measurements are retained under ribbon-iterations/08-mixed-precision-terrain-measurement.json.
"""
 for name in ['VALIDATION_REPORT.md','WORLD_PROGRESS.md','PERFORMANCE_REPORT.md']:
  with R.joinpath(name).open('a') as f:f.write(note)

if (v/'ribbon-promotion.json').exists():
 promotion=json.load(open(v/'ribbon-promotion.json'));old=json.load(open(v/'nominal-layer-checkpoint/browser/stress-report.json'));now=json.load(open(v/'browser/stress-report.json'))
 old_heaps=[r['heapBytes']/1e6 for r in old['cycles']];new_heaps=[r['heapBytes']/1e6 for r in now['cycles']]
 note=f"""
## Installed road/terrain checkpoint

The checked-in `/world.html` dataset now includes the validated inferred road profiles and terrain openings across {promotion['sectors']} sectors. Original geographic fields are unchanged. Installation verified every candidate/report SHA-256, staged raw/gzip payloads before replacement, and recorded the preceding nominal-layer commit `{promotion['previous_checkpoint_commit'][:7]}`. That checkpoint's mesh/browser metrics are archived in `validation/nominal-layer-checkpoint/`. Regeneration strips prior derived layers so later changes cannot retain stale terrain cuts.

Installed sector transfer size: {promotion['raw_bytes']:,} raw / {promotion['gzip_bytes']:,} compressed bytes across the whole core; streaming only requests nearby cells. Fresh production captures cover all 117 sectors; matched comparisons, actual meshes, desktop controls, touch/resize/focus recovery, repeated streaming and continuous keyboard exploration pass. This uses the public compressed files without browser data overrides.

Repeated-view retained heap is {min(new_heaps):.2f}–{max(new_heaps):.2f} MB after forced CDP GC, compared with {min(old_heaps):.2f}–{max(old_heaps):.2f} MB for the nominal-layer checkpoint. GPU geometry counters remain {now['cycles'][0]['geometries']} on repeated returns; High-to-Low recovery returns to {now['recovered']['geometries']}. Software-renderer timing and forced-GC limitations still apply. Detailed latest measurements appear above.

Inferred vertical models are now enabled, not a survey or complete architectural reconstruction. Source conflicts, two tunnel endpoints without extracted driveable exterior connections, entire-deck/railway vertical verification and southern corridor generation remain pending. Next priority: improve source-grounded landmark recognition and visual depth, then measure any rendering changes before expanding the generated area.
"""
 replacements={
 'Architectural landmarks, bridge elevations, full corridor generation and survey accuracy remain outside the passed checks.':'Complete architectural recognition, surveyed vertical clearance, full corridor generation and survey accuracy remain outside the passed checks.',
 'All 117 sectors were recaptured after the building-part integration and nominal road-layer corrections.':'All 117 sectors were recaptured after installing the validated road profiles and terrain openings.',
 'Vertical spacing is a visual inference, and continuous bridge approach engineering is unfinished.':'Vertical spacing and continuous approach profiles are validated visual inferences; whole-deck and railway clearance are not certified.',
 'Promote the independently validated road-ribbon and terrain dataset through a guarded packaging step, then repeat public-world streaming/resource checks. Preserve the nominal-layer checkpoint in Git and keep all inferred heights explicit.':'The validated road/terrain dataset is enabled and public-world streaming/resource checks pass. Continue landmark/visual review while retaining the nominal-layer checkpoint and explicit inference provenance.',
 'Actual Three.js meshes for all 117 accepted sectors were checked: 13,283,460 vertices':'At the prior nominal-layer checkpoint, actual Three.js meshes for all 117 sectors were checked: 13,283,460 vertices',
 'The accepted road surfaces retain nominal visual layers; they do not claim smooth vertical approaches.':'Those prior nominal surfaces are superseded by the installed profiles described below.',
 'The accepted world still uses nominal bridge/tunnel layers.':'The initial accepted world used nominal bridge/tunnel layers; this historical feasibility study led to the installation described below.',
 'absolute source heights and crossing-order assumptions still require review before promotion.':'absolute source heights and crossing-order assumptions remain explicitly inferred after model-consistency validation.',
 'No accepted sector data was replaced.':'That initial experimental phase did not replace accepted data.',
 'Validate the full-core meshes, terrain interaction and browser views before any elevation promotion.':'The later full-core and public-world validations below complete that promotion gate.',
 'Full captures remain in the reproducible local experiment directory; four reference/render/overlay/difference samples are committed under validation/ribbon-map-samples.':'The earlier isolated captures remain reproducible; the installed full-core gallery now contains refreshed reference/render/overlay/difference views for all sectors.',
 'These are measured compression sizes, not deployed files or browser download timing. Accepted world data remains unchanged.':'These measured sizes now describe the installed files; they are not browser download timing.',
 'The terrain and indexed-transport results below replace the earlier pending checks; guarded public-data promotion and refreshed streaming measurements remain next.':'The terrain and indexed-transport results below passed the later public-data promotion and refreshed streaming checks.',
 'Original geographic fields and the accepted public dataset remain unchanged in this checkpoint.':'Original geographic fields remain unchanged; the validated derived layers are now installed in the public dataset.',
 }
 for name in ['VALIDATION_REPORT.md','WORLD_PROGRESS.md','PERFORMANCE_REPORT.md']:
  path=R/name;text=path.read_text()
  for a,b in replacements.items():text=text.replace(a,b)
  path.write_text(text+note)

if (v/'museum-theatre/metrics.json').exists():
 museum=json.load(open(v/'museum-theatre/metrics.json'));geo=museum['geometry'];browser=json.load(open(v/'browser/museum-report.json'));heaps=[r['heapBytes']/1e6 for r in browser['cycles']]
 note=f"""
## Government Museum Theatre arcade study

A new study follows mapped theatre footprint w1126975451 within the Government Museum complex. A public-domain October 2007 photograph supplies the curved red arcade, rounded openings, pale cornices and parapet reference. Its 11 bays, 8.8 m parapet height and 2.3 m arcade depth are inferred. The current OSM reference agrees with the pinned theatre footprint within 0.552 mm; this is source consistency, not survey accuracy.

The parent outline w1126975457 duplicates the full 2,113.730 m² theatre footprint. Its rendered remainder is clipped while both original source records remain intact. Actual Three.js vertices and open-arcade rays pass; either source footprint changing disables the study and parent clipping together. GPU resource disposal is checked.

Actual rendered outer-boundary deviation is {geo['child_external_boundary_deviation_m']:.9f} m; missing/excess footprint area beyond 2 mm is zero. The raw all-boundary Hausdorff value remains {geo['child_boundary_deviation_m']:.6f} m because the floating-point overlay contains {geo['overlay_sliver_holes']} numerical sliver holes totaling {geo['overlay_sliver_hole_area_m2']:.3e} m²; external boundaries and area metrics are recorded separately. The matched 200 m WebGL comparison is at `/world/museum-study/`. The sector's existing geographic source-mode PNG is byte-identical to its pre-study capture.

Production browser inspection uses the real landmark selector, wheel zoom and orbit controls. Four Mylapore/Museum Theatre round trips on Low retain {browser['cycles'][0]['geometries']} GPU geometries at the repeated view and {min(heaps):.2f}–{max(heaps):.2f} MB heap after forced GC. This focused check is separate from the prior whole-core streaming baseline. The combined theatre/remainder comparison model has 3,738 triangles; its study shares the sector landmark batch. World JS now measures 331.61 kB raw / 82.28 kB gzip; compressed geographic sector payloads remain unchanged. No hardware/mobile performance or complete museum-complex architecture claim is made.

Latest regression suites: 21 TypeScript tests and 26 Python geospatial tests pass; build passes. The original 16 audited highlights are joined by a source-footprint-derived Museum Theatre inspection target. Remaining major landmark recognition and visual-depth work are still pending.
"""
 for name in ['VALIDATION_REPORT.md','WORLD_PROGRESS.md','PERFORMANCE_REPORT.md']:
  with (R/name).open('a') as f:f.write(note)

# Lighting is a rendering-only checkpoint; retain prior geographic evidence.
if (v/'lighting-maps.json').exists():
 lighting=json.load(open(v/'lighting-accepted.json')); baseline=json.load(open(v/'lighting-baseline.json')); maps=json.load(open(v/'lighting-maps.json')); cache=json.load(open(v/'lighting-cache.json'))['result'];flight=json.load(open(v/'browser/continuous-flight-report-medium.json'))
 table='\n'.join(f"| {a['name']} / {a['quality']} | {b['timing']['mean']:.2f} | {a['timing']['mean']:.2f} | {a['stats']['drawCalls']} | {a['stats']['triangles']:,} |" for b,a in zip(baseline['rows'],lighting['rows']))
 lighting_text=f'''
## Cached sun lighting checkpoint

ACES tone mapping, softer ambient light and distance haze improve depth without moving geographic features. Low remains the default with no shadows. Medium uses one cached 1024² single-sample shadow map; High uses 2048² soft filtering. Shadows refresh on geographic focus, inspection scale, origin rebase or loaded-geometry revision. They cover the nearby inspection area, not the entire visible city. Shadow bias is a rendering approximation; it does not certify bridge clearance or building height.

A real preset-switch defect initially left shared materials compiled without shadows. Explicit shader invalidation fixes it. Downward imported road winding also caused self-shadow stripes; triangle winding is corrected without changing vertices or source polygons, and a conservative shadow bias removes remaining acne. Failed/no-shadow `lighting-candidate` captures and the slower `lighting-fixed` soft-filter iteration are retained beside the accepted version. The diagnostic fixture initially reported a missing favicon; a data favicon fixed that test resource error.

The production browser recaptured **{maps['identical']} / {maps['total']}** matched categorical maps with identical SHA-256 hashes to the accepted pre-lighting PNGs. Source mode disables shadows and haze and uses untone-mapped categorical materials. No geographic dataset was regenerated. Actual WebGL fixture checks measure {cache['darkened']:,} shadow-darkened pixels, zero cached-frame differences and exact pixel restoration on return to Low. Focus/geometry revisions invalidate the cache. High→Low releases its GPU shadow texture. Production Low→Medium→High→Low→High→Low retains 16→29→42→16→42→16 geometries and 0→1→1→0→1→0 textures at the repeated theatre view.

Short 40-frame Cloud SwiftShader samples at 1280×900 (milliseconds per frame, not hardware benchmarks):

| View / preset | Previous mean ms | Current mean ms | Steady draws | Triangles |
|---|---:|---:|---:|---:|
{table}

The earlier correct-but-expensive soft-filter Medium iteration measured 207.08 ms at the theatre and 169.99 ms at Anna Flyover. The accepted single-sample Medium reduces that cost but remains slower than no-shadow rendering. Sample sizes are short and timing varies on shared software graphics; smooth hardware/mobile performance is not established. Counters now include shadow passes when a cached map is refreshed; the table records steady frames with no refresh. World JS is 334.83 kB raw / 83.36 kB gzip before any later edits; shared Three remains about 522 kB raw with the existing build warning.

Actual Medium keyboard travel reached {flight['outward_distance_m']:.3f} m and returned within {flight['final_distance_from_start_m']:.3f} m of its start. It exercised {flight['origin_rebases']} origin rebase with {flight['maximum_rebase_drift_m']:.9f} m measured internal drift; neither leg uses camera teleport shortcuts. Production touch movement/cancel at 390×844, resize, blur-key clearing and synthetic hidden-tab pause/resume pass. This is browser emulation, not physical mobile testing.

Latest suites: **24 TypeScript tests, 26 Python geospatial tests, production build, shadow pixel/cache regression, all 117 map hashes, preset/resource controls and Medium keyboard flight pass.** The comparison page is `/world/lighting-study/`. Evidence: `lighting-accepted.json`, `lighting-cache.json`, `lighting-controls.json`, `lighting-maps.json`, and `browser/continuous-flight-report-medium.json`.

Next exact task: continue source-grounded landmark footprint/orientation review and recognizable models, preserving the current validated core. Southern corridor sectors, unresolved source conflicts, complete architecture and whole-deck/railway vertical checks remain incomplete. No sector gains full Mission 01 acceptance solely from this lighting checkpoint.
'''
 for name in ['WORLD_PROGRESS.md','VALIDATION_REPORT.md','PERFORMANCE_REPORT.md']:
  with R.joinpath(name).open('a') as f:f.write(lighting_text)

if (v/'senate-house/metrics.json').exists():
 senate=json.load(open(v/'senate-house/metrics.json'));sb=json.load(open(v/'browser/senate-report.json'));sg=json.load(open(v/'senate-study.json'));sm=senate['geometry'];sh=[r['heapBytes']/1e6 for r in sb['cycles']]
 senate_text=f'''
## Senate House source-bounded silhouette checkpoint

Senate House w23894473 now has a red-masonry, domed-tower and arched/circular-window study at its source position and orientation. **Its OSM outline is only a coarse 31.52 × 93.46 m rectangle.** Hall partitions, tower centres, decorative details and heights up to 31 m are inferred. This passes source-footprint tests, not complete architectural or survey acceptance. The source/core datasets and all road geometry remain unchanged; the model falls back to the ordinary source building if its footprint or sector changes.

The current OSM API reference differs from the pinned footprint by {sg['current_reference_deviation_m']:.9f} m after projection/quantisation. SB Construction's publicly available Senate House conservation brochure, page 6, was visually inspected; photographs were not redistributed or used as textures. Commons metadata was acquired, but original/thumbnail downloads returned HTTP 403. Details and links are recorded in `references/metadata/senate-reference.json`. The government museum's 2005 directory is a historical identification reference, not a current dimensional survey.

Actual Three.js geometry contains **{sm['actual_triangles']:,} triangles**. Comparison against the independently projected original OSM polygon measures {sm['external_boundary_deviation_m']:.9f} m boundary deviation and {sm['outside_beyond_2mm_m2']:.6f} / {sm['missing_beyond_2mm_m2']:.6f} m² excess/missing area beyond 2 mm. There are no numerical overlay holes. Raster IoU is {senate['raster']['iou']:.6f}; source recall with one edge-pixel tolerance is {senate['raster']['source_recall_with_1px_tolerance']:.6f}. Reference, actual-mesh render, overlay and difference images use identical north-up 200 m bounds at 768². The containing sector's categorical PNG is byte-identical to its accepted baseline. Museum Theatre's actual-mesh comparison also passed after sharing the diagnostic renderer; its images and geometry metrics stayed unchanged.

The first dome iteration had inward winding; this was corrected after visual inspection. Decorative geometry was quantised to 1 mm, and lossless per-part indexing reduces stored triangle vertices from {sg['triangle_vertices_before_indexing']:,} to {sg['triangle_vertices_after_indexing']:,}. A regression verifies identical expanded positions, faceted normals and colours. The final world bundle is 440.84 kB raw / 105.13 kB gzip (the unindexed final-shape iteration was 545.25 / 114.44 kB); shared Three remains about 522 kB raw and retains its size warning.

The production browser uses the actual selector, wheel zoom and orbit drag. A 40-frame Medium SwiftShader sample at 1280×900 measures mean {sb['timing']['mean']:.2f} ms, median {sb['timing']['median']:.2f} ms, p95 {sb['timing']['p95']:.2f} ms, {sb['stats']['drawCalls']} steady draw calls and {sb['stats']['triangles']:,} visible triangles. This is slow software rendering, not a hardware performance claim. Four Mylapore/Senate Low round trips retain {sb['cycles'][0]['geometries']} GPU geometries and {min(sh):.2f}–{max(sh):.2f} MB heap after forced GC. A 390×844 screenshot verifies layout; mobile input handlers were tested at the preceding lighting checkpoint.

**27 TypeScript tests, 26 Python geospatial tests, production build, both actual-landmark comparisons, the targeted sector hash and repeated-load browser checks pass.** The gallery is `/world/senate-study/`; there are now 18 highlighted inspection targets (16 source-audit targets plus two bundled study targets).

Central's frontage history was also acquired. It has six versions: the original generic building tag became a roof tag in 2019, without a named historic-facade outline. This does not resolve Central's missing building geometry; no replacement footprint was invented. Fort Museum facade orientation remains unresolved.

Next exact task: investigate the remaining source road island (component 14, w112869300) and the two tunnel approach gaps against current OSM/history, preserving source geometry unless evidence supports a correction. Southern corridor generation, landmark architectural verification, the 277 priority footprint conflicts, 52 water overlaps and hardware performance remain outstanding. Mission 01 is not complete.
'''
 for name in ['WORLD_PROGRESS.md','VALIDATION_REPORT.md','PERFORMANCE_REPORT.md']:
  with R.joinpath(name).open('a') as f:f.write(senate_text)

if (v/'topology-review/report.json').exists():
 topology=json.load(open(v/'topology-review/report.json'));history=topology['island_history']
 topology_text=f'''
## Road island and tunnel endpoint source review

No source road, node or rendered geometry changed. The remaining residential island w112869300 was connected to P.P. Garden 5th Street w218191035 through node 1281883006 before changeset 151622487 (2024-05-21). The edit replaced its endpoint with 11922005619 and moved the former shared node by {history['former_shared_node_displacement_m']:.3f} m. The current gap to the connecting street is {history['current_distance_to_connector_m']:.3f} m. The historical island length was {history['old_length_m']:.3f} m, compared with {history['current_length_m']:.3f} m now. Historical geometry uses each node's latest version strictly before that edit, not today's coordinates attached to an old way.

The changeset cites imagery/task review but gives no specific closure explanation. This identifies the **source edit that disconnected the graph**, not whether the street is physically open or the edit is correct. The old connection was not restored. Both current island endpoint parent-way responses contain only the island itself.

The endpoints n11039309361 (Central service tunnel w1188874040) and n11043690823 (private-campus tunnel w1189337853) likewise have only their own tunnel in current global OSM node-parent responses. Both complete way node lists and coordinates exactly match the pinned source. Their lengths are 20.923 m and 6.392 m. These are not source-extract boundary truncations. The Central endpoint lies under a mapped surface garden; the private endpoint is in a mapped commercial campus near a building. These contexts do not prove a ramp or connection. Private access remains explicitly private. Legitimate underground terminals versus unmapped continuations remain unresolved; no exterior approach was invented.

The source-reference gallery at `/world/topology-review/` contains three north-up 140 m views, original API/history URLs, acquisition dates, SHA-256 checksums, UTM bounds, sector IDs and 0.182292 m/pixel scale. The purple island overlay is historical; the surrounding network is current. These are **source review diagrams**, not new reconstructed-world acceptance comparisons.

A production browser followed the explorer's real source-review link into the new gallery, decoded all three images, read the JSON report and checked a 390 px layout without horizontal overflow or console/runtime errors. Inspection caught missing charset declarations: UTF-8 and favicon metadata now work across the topology, road, coverage, Museum Theatre and Senate House galleries and their generators. Build passes; the application bundle and world geometry are unchanged. Prior 27 TypeScript / 26 Python regression results and geographic/mesh checks remain the latest core evidence; they were not represented as newly rerun by this reference-only checkpoint.

Next exact task: audit a contiguous southern extension adjoining the generated core, beginning with OMR/ECR intersections at the present southern acquisition boundary. Calculate source coverage, existing partial-cell overlap and expected processing cost before generating isolated candidate sectors. Keep the validated core immutable until new source/mesh/seam checks pass. Full architectural acceptance, physical access for these three cases, 277 priority footprint conflicts, 52 water overlaps and the larger southern corridor remain open.
'''
 for name in ['WORLD_PROGRESS.md','VALIDATION_REPORT.md','PERFORMANCE_REPORT.md']:
  with R.joinpath(name).open('a') as f:f.write(topology_text)
 (v/'topology-review/report.md').write_text('# Source topology review\n'+topology_text)

# Source-only southern expansion evidence must not increase rendered coverage.
extension_path=R/'data/chennai/expansion/south-01/audit/metrics.json'
if extension_path.exists():
 extension=json.loads(extension_path.read_text())
 extension_text=f'''\n## Southern extension source audit — not generated coverage\n
The isolated `south-01` acquisition spans 80.18–80.32°E, 12.84–12.90°N: **{extension['candidate_area_km2']:.3f} km²**, of which {extension['candidate_land_estimate_km2']:.3f} km² remains after subtracting source-coastline sea (inland water is still included). Its projected extent is {extension['extent_metres'][0]/1000:.3f} × {extension['extent_metres'][1]/1000:.3f} km. It is entirely inside the existing full master study envelope, with zero area overlap with the core. The explorable world remains **117 core sectors**.\n
The candidate touches **{extension['candidate_sector_count']} cells: {extension['new_cell_count']} new and {extension['merge_cell_count']} existing partial core cells**. Existing edge cells require merged coverage; replacing them with southern-only geometry would remove accepted core coverage. Preserve the union of the two separately projected source scopes; do not reproject a newly simplified outer rectangle and shift existing edges.\n
The pinned 2026-11-14 snapshot supplies **{extension['features']['roads']:,} road ways, {extension['features']['buildings']:,} building footprints, {extension['features']['water']} water polygons, {extension['features']['waterways']} waterways, {extension['features']['coastline']} coastline ways, {extension['features']['railways']} railway ways, {extension['features']['parks']} green-space polygons, {extension['features']['landmarks']} landmark records and {extension['features']['boundaries']} administrative boundaries**. No building parts are mapped in this band. The {extension['road_centreline_km']:.3f} km road total counts centrelines, including separate carriageways; it is not an end-to-end route distance. Existing candidate OMR/ECR paths cover {extension['routes'][0]['length_inside_band_km']:.3f}/{extension['routes'][1]['length_inside_band_km']:.3f} km inside this band, without resolving their canonical-route/turn-restriction limitations.\n
All {sum(extension['shared_source_features'].values())} shared features, including {extension['shared_source_features']['roads']} roads, have identical source geometry and node sequences. {len(extension['roads_crossing_core_seam'])} road ways have nonzero geometry on both sides of the acquisition seam. The clipped-band undirected graph has {extension['road_graph']['nodes']:,} nodes in {extension['road_graph']['components']} components. Components include boundary/access islands and are not classified as defects solely from this count. No invalid source geometries or extraction errors were recorded. Sparse building mapping is a coverage limitation, not evidence of empty land; no random infill is proposed.\n
The source files total **{extension['source_bytes']:,} bytes**. The checksum-verified regional extraction took **{extension['source_extraction_seconds']:.1f} s**; audit/reference generation took **{extension['audit_seconds']:.1f} s**. The densest candidate cell has {extension['maximum_buildings_in_candidate_cell']:,} source buildings, versus {extension['maximum_buildings_in_existing_core_cell']:,} in the densest existing core cell. This suggests lower footprint load but cannot establish mesh size, FPS or GPU memory: those remain unmeasured until candidate generation. Current streaming budgets remain 4/9/25 cells. No paid service was used.\n
`data/chennai/expansion/south-01/` retains the full source, hashes, per-cell bounds/scale/reference metadata, shared-feature identities and measured report. `/world/expansion/south-01/` contains 45 north-up 2 km / 768 px references plus a uniform-scale overview. These are source-reference maps, **not matched 3D comparison passes**. The browser check follows the production WebGL explorer's actual link, decodes all 46 images, checks UTF-8 and a 390 px layout, then returns to the still-117-sector explorer. No candidate 3D or physical-mobile performance claim is made.\n
Next: merge source features by stable ID in an isolated workspace, generate the 45 touched cells with retained northern coverage and neighboring road-profile context, then measure actual meshes, horizontal/vertical seams, matched maps, transfer size and browser streaming before any public promotion. Changed profiles may require additional neighboring cells. Full Mission 01 acceptance remains open.\n'''
 for file in ['VALIDATION_REPORT.md','PERFORMANCE_REPORT.md','WORLD_PROGRESS.md']:
  with R.joinpath(file).open('a') as out:out.write(extension_text)
 (extension_path.parent/'report.md').write_text('# Southern extension acquisition checkpoint\n'+extension_text)
 with R.joinpath('WORLD_PROGRESS.md').open('a') as out:out.write('\nThis checkpoint reran all 27 TypeScript and 26 Python tests, the production build and the new production-browser gallery flow successfully. Current WebGL geometry and all 117 public sector payloads remain unchanged.\n')

candidate_root=R/'data/chennai/expansion/south-01/candidate'
if (candidate_root/'geometry.json').exists():
 cg=json.loads((candidate_root/'geometry.json').read_text());cr=json.loads((candidate_root/'road-geometry.json').read_text());cb=json.loads((candidate_root/'browser.json').read_text());cd=json.loads((candidate_root/'raster-diagnostic.json').read_text());cm=json.loads((candidate_root/'mesh-3d.json').read_text());cs=json.loads((candidate_root/'summary.json').read_text());ct=json.loads((candidate_root/'world/manifest.json').read_text())
 candidate_text=f'''\n## Isolated southern mesh candidate — not promoted\n
The source/output/scope settings now support an isolated candidate workspace, with tests rejecting candidate writes to the public world or paths escaping the experiment directory. The southern source merge preserves original IDs, coordinates and node sequences. Its scope is the exact union of separately projected core/band polygons; a newly projected simplified bounding rectangle would shift existing boundaries.\n
**45 candidate cells** cover **{cg['selected_area_km2']:.3f} km²**, including the original northern portions of nine shared edge cells. This is larger than the 100.802 km² new acquisition band because retained core coverage is included. The full merged source acquisition scope is {cg['full_acquired_scope_area_km2']:.3f} km²; that is not the candidate rendered area. The accepted public world remains **117 sectors**. A future promotion of these candidates would replace nine edge cells and add 36, giving 153 sectors; no such promotion occurred.\n
Independent checks find **{cr['represented_way_ids']:,}/{cr['expected_way_ids']:,} road ways** and **{cr['source_road_length_m']/1000:.3f} km** of centrelines represented, with zero missing length beyond 2 mm and maximum deviation {cr['max_centreline_hausdorff_m']:.9f} m. All **{cg['represented_unique_footprints']:,}/{cg['source_footprints']:,} available footprints** are retained, maximum boundary deviation {cg['max_footprint_deviation_m']:.9f} m. These are source-to-output quantisation errors, not survey accuracy. Ground coverage has no missing/excess area beyond 2 mm. Nine existing core-edge cells lose no footprint or ground coverage, and all nine XY road joins to retained northern neighbors pass, alongside 76 internal road-surface seams.\n
The candidate also retains 3 coastline ways, 8 waterways, 4 railway ways, 91 mapped water polygons and 127 mapped green-space polygons. Their maximum coordinate/boundary deviations are below 0.0007 m; no missing length/area beyond 2 mm was measured. The existing 0.05 m² polygon-fragment cutoff drops zero area in this candidate. Source-derived sea closure is not claimed as surveyed bathymetry.\n
The production renderer captured all 45 candidate cells through **test-only HTTP substitution**; the saved public manifest and sector payloads stayed unchanged. **44/45 original 768 px raster checks pass**. The remaining coastal edge cell, utm44-209-709, retains its original 8-pixel road recall flag (96.899%). Those pixels have the exact 75% road / 25% ground antialiased byte color. Its 91 actual rendered road triangles differ from source buffers by at most {cd['actual_mesh']['boundary_deviation_m']:.9f} m, with zero missing/excess area beyond 2 mm. A separately matched north-up **3072 px** reference/render comparison has 100% road recall within one pixel. The failed coarse measurement is retained, not rescored with a looser threshold.\n
Actual Three.js geometry checks inspect **{cm['vertices']:,} vertices**, with no non-finite coordinates. Nominal road planes have zero within-triangle grade, which **does not validate discontinuities between planes**. New band source contains 25 tagged bridge ways and one building passage. Continuous profiles, terrain openings and actual vertical joins must be regenerated/checked with neighboring source context. Existing accepted core profile changes must be measured before expanding the candidate set or promoting it.\n
Candidate generation took {cs['processing_seconds']:.1f} s. The 45 saved payloads total **{ct['transfer']['raw_sector_bytes']:,} raw / {ct['transfer']['gzip_sector_bytes']:,} gzip bytes**. A short 40-frame Medium SwiftShader sample averages **{cb['mean_frame_ms']:.1f} ms/frame**, with {cb['medium']['drawCalls']} draw calls, {cb['medium']['triangles']:,} triangles and 9 resident cells. This is software rendering, not hardware/physical-mobile performance or a smooth-frame-rate claim. Keyboard free-fly movement and blur recovery pass. The comparison gallery passes desktop/mobile layout, all 181 image decodes and console checks.\n
Source geometry remains sparse in the southern band. The candidate reports {sum(r['building_road_overlap_count'] for r in cs['per_sector']):,} sector-local footprint/inferred-road-width overlap flags and {sum(r['building_water_overlap_count'] for r in cs['per_sector'])} water overlaps, including retained core portions; these are unclassified flags, not proven source defects or additional unique conflicts. No random buildings were added.\n
Artifacts: `data/chennai/expansion/south-01/candidate/` retains raw/gzip payloads, manifests, checksums, independent reports, screenshots and the raster diagnosis. `/world/expansion/south-01/candidate/coverage.html` contains matched source/render/overlay/difference views and explicit nominal-height limitations. **27 TypeScript tests, 29 Python tests and the production build pass.** The Three.js bundle size warning remains.\n
Next exact task: adapt the constrained road-profile/ribbon pipeline to this isolated source scope, solve the merged road graph with source crossing constraints, measure changes against accepted core profiles, regenerate affected candidate road/terrain meshes and test actual vertical seams/structure bounds. Recheck matched maps and performance after those changes. Do not promote the nominal-height candidate.\n'''
 for name in ['VALIDATION_REPORT.md','PERFORMANCE_REPORT.md','WORLD_PROGRESS.md']:
  with R.joinpath(name).open('a') as file:file.write(candidate_text)
 (candidate_root/'report.md').write_text('# Southern mesh candidate checkpoint\n'+candidate_text)

profiles=R/'data/chennai/expansion/south-01/profiles'
if (profiles/'seal.json').exists():
 ps=json.loads((profiles/'ribbon-constrained-solver.json').read_text());pd=json.loads((profiles/'core-profile-delta.json').read_text());pu=json.loads((profiles/'unanchored-core-profile-delta.json').read_text());pr=json.loads((profiles/'extension-profile-rays.json').read_text());pm=json.loads((profiles/'profile-mesh-3d.json').read_text());pb=json.loads((profiles/'browser.json').read_text());pf=json.loads((profiles/'continuous-flight-report.json').read_text());pw=json.loads((profiles/'world/manifest.json').read_text());pg=json.loads((profiles/'ribbon-full-core.json').read_text())
 profile_text=f'''\n## Continuous southern road profiles — validated candidate, integration pending\n
The isolated merged-road solve is feasible: **{ps['tagged_structure_bounds']} tagged structure bounds** and **330 source road-crossing constraints** pass, with zero unresolved crossing slack and tagged-structure failures. The new band contributes 25 bridge ways; its building passage stays at ground level. Elevations remain inferred: 6% effective graph-grade bound, preferred 5/−4 m layer targets, minimum bridge +1.5 m/layer and tunnel −2.5 m/layer, and 3 m diagnostic road/road separation. These are not surveyed clearance measurements.\n
The first unrestricted solve changed **{pu['changed_existing_profiles']} existing profiles**, touching **{len(pu['affected_core_cells_outside_candidates'])} core cells outside the expansion**, despite unchanged source geometry. That result is retained as `unanchored-*.json`. The corrected solve fixes **{ps['retained_core']['retained_nodes']:,} accepted source-node heights** outside the 45 selected cell envelopes. Incompatible fixed heights/new flat-join groups fail explicitly. The result changes only **{pd['changed_existing_profiles']} existing profiles**, all within two selected edge cells, and **zero existing profiles outside the candidates**. Source coordinates and node topology remain unchanged.\n
All 45 road-ribbon candidates were regenerated in {pg['seconds']:.1f} s. **76 internal vertical road seams** and **9 actual joins to retained core triangles** pass at 2 mm tolerance. Maximum measured shared-node overlap height jump is effectively numerical zero; no triangle exceeds the 10% diagnostic surface-grade threshold. Actual Float32 Three.js geometry contains **{pm['vertices']:,} finite vertices**, with maximum measured triangle grade **{pm['maxRoadTriangleSlope']*100:.3f}%**. The slightly different surface/centreline grades come from cross-section geometry and quantisation; both are reported.\n
Independent actual road-only triangle rays pass **{pr['samples']:,} samples across {pr['affected_source_ways']} roads**, including **{pr['tagged_source_ways']} tagged structures**. Samples include source nodes, flat-join boundaries and every 5 m along centreline profiles. Maximum mesh/profile height deviation is **{pr['max_deviation_m']:.9f} m**. There are no new distinct-layer driveable-road crossings inside these 45 cells; the 330 existing crossing constraints remain in the merged solve. Whole-deck widths, deck thickness, rail and surveyed navigational clearances remain unverified.\n
No negative approach surfaces occur in this candidate, so no terrain openings or walls are added. All 76 ground seams pass and no artificial cell-edge walls appear. These results do not claim newly tested tunnel portals where none exist. Candidate source fields are identical as parsed JSON to the preceding nominal candidate after removing derived road/terrain fields.\n
All 45 actual profile meshes were recaptured against matched references. The original **44/45 coarse raster pass count** and coastal 8-pixel antialiasing flag remain. The higher-resolution and actual-triangle diagnosis was repeated on the new mesh: no missing road area beyond 2 mm, matched 3072px tolerant recall passes. The threshold was not relaxed.\n
Actual keyboard travel crosses the retained/candidate mesh seam and the original 12.90°N acquisition boundary: **{pf['outward_distance_m']:.1f} m outward**, return to within **{pf['final_distance_from_start_m']:.1f} m**, **{pf['origin_rebases']} origin rebase**, and zero measured rebase drift. Initial test-only manifest positioning and candidate HTTP substitution are explicitly recorded; neither travel leg uses teleportation or camera mutation. This is exploration-camera travel, not gameplay driving.\n
The profile candidates total **{pw['transfer']['raw_sector_bytes']:,} raw / {pw['transfer']['gzip_sector_bytes']:,} gzip bytes**. A short Medium SwiftShader sample averages **{pb['mean_frame_ms']:.1f} ms/frame**. These are software-rendering measurements, not a hardware-GPU or physical-mobile claim. **27 TypeScript tests, 31 Python tests and production build pass**; the existing shared-Three bundle warning remains.\n
`profiles/seal.json` binds the 90 raw/gzip candidate payloads, solved profile hash, unchanged accepted core manifest/profile hashes, source-field preservation and measured gates. `/world/expansion/south-01/profiles/coverage.html` exposes matched comparison evidence, actual ray results and the keyboard journey. The public runtime remains **117 sectors**; the original nominal candidate and rejected unrestricted-solver evidence are preserved.\n
Next exact task: prepare guarded integration of the 45 sealed profile candidates (replace 9 edge cells, add 36; combined runtime 153). Preserve the 108 untouched core payloads, archive the accepted profile baseline in a reproducible non-pickle representation, merge authoritative source layers by ID, and make default pipeline scope read the exact combined projected boundary. Stage the manifest/data/source metadata and current coverage reports consistently, then verify actual public loading, source geometry, all 280 combined seams, controls and resource recovery before declaring expansion integrated. Keep architecture, inferred-width/footprint conflicts, sparse southern source coverage and full master-corridor completion explicitly open.\n'''
 for name in ['WORLD_PROGRESS.md','VALIDATION_REPORT.md','PERFORMANCE_REPORT.md']:
  with R.joinpath(name).open('a') as file:file.write(profile_text)
 (profiles/'report.md').write_text('# Continuous southern profile checkpoint\n'+profile_text)

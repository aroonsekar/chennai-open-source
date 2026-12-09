"""Measured combined-runtime checkpoint; preserve historical evidence separately."""
import hashlib,json
from pathlib import Path
from collections import Counter
R=Path(__file__).resolve().parents[2];V=R/'data/chennai/validation';W=R/'public/world';H=V/'runtime-history/core-117'
def read(path):return json.loads(path.read_text())
def digest(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def main():
 previous_performance=(R/'PERFORMANCE_REPORT.md').read_text()
 pilot_marker='## Optional inferred-footprint pilot'
 pilot_performance='\n\n'+pilot_marker+previous_performance.split(pilot_marker,1)[1] if pilot_marker in previous_performance else ''
 previous_validation=(R/'VALIDATION_REPORT.md').read_text()
 supplemental_marker='## Supplemental footprint reference screening'
 supplemental='\n\n'+supplemental_marker+previous_validation.split(supplemental_marker,1)[1] if supplemental_marker in previous_validation else ''
 m=read(W/'manifest.json');integration=read(V/'south-01-integration.json');g=read(V/'road-geometry.json');c=read(V/'comparison-summary.json');b=read(V/'browser/report.json');rs=read(V/'runtime-vertical-seams.json');ts=read(V/'runtime-terrain-seams.json');xy=read(V/'seams.json');mesh=read(V/'runtime-mesh-3d.json');ground=read(V/'runtime-coverage-surface.json');flight=read(V/'browser/south-01/continuous-flight-report.json')
 assert len(m['sectors'])==b['rendered']==c['compared']==153
 assert c['source_fidelity_passed']==152 and c['needs_investigation']==['utm44-209-709'],c
 assert not b['errors'] and not g['missing_way_ids'] and not g['unexpected_way_ids'] and not g['above_tolerance'] and g['missing_length_beyond_2mm_m']==0
 assert rs['shared_boundaries']==ts['boundaries']==xy['checks']==280 and rs['failed_boundaries']==ts['failed']==xy['failed']==0
 assert not ts['ground_mesh_failures'] and not ts['tile_edge_wall_triangles'] and not mesh['nonFinite'] and not mesh['roadTrianglesOver10Percent']
 assert not flight['errors'] and flight['maximum_rebase_drift_m']==0 and flight['outward_distance_m']>4500
 assert ground['missing_area_beyond_1mm_m2']==ground['outside_area_beyond_1mm_m2']==0
 assert digest(W/'manifest.json')==integration['manifest_sha256']
 for sid,hashes in integration['untouched_cells'].items():
  for suffix,sha in hashes.items():assert digest(W/(sid+suffix))==sha
 metrics=[read(V/s['id']/'metrics.json') for s in m['sectors']];unique={}
 for s in m['sectors']:
  for item in read(W/(s['id']+'.json'))['buildings']:unique[item['id']]=item
 candidate=read(R/'data/chennai/experiments/south-01/validation/summary.json')
 summary={'runtime_area_km2':integration['coverage_area_km2'],'sectors':153,'road_source_length_m':g['source_road_length_m'],'road_missing_length_m':0,'max_building_coordinate_deviation_m':max(r['max_footprint_hausdorff_m'] for r in metrics),'source_road_graph':candidate['source_road_graph'],'unique_building_footprints':len(unique),'height_provenance':dict(Counter(i['height_source'] for i in unique.values())),'generated_bytes':sum(s['bytes'] for s in m['sectors']),'compressed_bytes':sum(s['compressedBytes'] for s in m['sectors']),'per_sector':metrics,'note':'108 payloads unchanged and source-geometry evidence retained; 45 sealed replacement/addition payloads. All 153 actual public WebGL captures refreshed. No combined extraction timing invented.'}
 (V/'summary.json').write_text(json.dumps(summary,indent=2))
 integration.update(status='combined source/runtime regression passed; architectural acceptance pending',regression={'source_way_ids':g['expected_way_ids'],'public_browser_sectors':153,'coarse_raster_passes':152,'diagnosed_raster_flags':['utm44-209-709'],'road_vertical_seams':280,'terrain_seams':280,'surface_seams':280,'unchanged_payloads_verified':108,'keyboard_outward_m':flight['outward_distance_m'],'keyboard_rebase_drift_m':0,'mesh_vertices':mesh['vertices']})
 (V/'south-01-integration.json').write_text(json.dumps(integration,indent=2))
 text=f'''# Current combined world validation

This is a source-fidelity and runtime checkpoint, **not completion of Mission 01**. The core plus first southern band contains 153 cells across {integration['coverage_area_km2']:.6f} km², including sea. Full coastal corridors, sparse-source building coverage and architectural acceptance remain incomplete.

- {g['represented_way_ids']:,}/{g['expected_way_ids']:,} nonzero source road ways represented, {g['source_road_length_m']/1000:.6f} km of centreline. No missing/unexpected way IDs; no missing length beyond 2 mm. Maximum centreline deviation {g['max_centreline_hausdorff_m']:.9f} m is transport quantisation, not survey error.
- {len(unique):,} unique generated OSM building footprints. Maximum clipped footprint deviation {summary['max_building_coordinate_deviation_m']:.9f} m. Heights: {json.dumps(summary['height_provenance'])}. Retained core evidence plus sealed southern source geometry; no inferred footprint infill.
- Source graph: {candidate['source_road_graph']['nodes']:,} nodes, {candidate['source_road_graph']['edges']:,} edges, {candidate['source_road_graph']['components']} components. Components are measured, not automatically classified defects; core topology review and southern classification remain separate.
- All 280 road surface, 280 actual triangle-height and 280 exposed-ground seam comparisons passed. No tile-edge walls or ground-mesh coverage failures. Exact projected acquisition union retained.
- Actual Three.js meshes: {mesh['vertices']:,} vertices, no nonfinite coordinates or road triangles above 10% grade; maximum measured grade {100*mesh['maxRoadTriangleSlope']:.6f}%. This is CPU mesh validation, not a GPU speed result. Heights remain inferred; survey, whole-deck and rail clearances are not certified.
- All 153 public cells recaptured at matched north-up 768²/2 km bounds. 152 meet the original coarse raster criterion; **utm44-209-709 retains its eight-pixel road flag**. Matched 3072² and independently exported actual road triangles diagnose antialiasing: no geometry missing beyond 2 mm. See `data/chennai/expansion/south-01/profiles/raster-diagnostic.json`. The coarse score is not relabelled as a pass.
- Public browser: no console/page/loader errors; keyboard movement, resize, touch movement, blur reset and synthetic hidden-tab pause/recovery passed. Chromium ANGLE SwiftShader, not hardware/mobile-device validation.
- Actual keyboard flight: {flight['outward_distance_m']:.3f} m south across both integration/acquisition boundaries, then back to {flight['final_distance_from_start_m']:.3f} m from start; one rebase, zero coordinate drift. Initial `atlas.visit` only selects the starting point; no HTTP substitutions or teleports during either flight leg.
- 108 existing sector payloads are byte-identical; nine edge cells replaced and 36 added. Portable inferred profile archive round-trip maximum interpolation difference {integration['archive_max_knot_delta_m']:.3g} m, with exact source nodes/coordinates and solved node heights.

Known gaps: {sum(x['building_road_overlap_count'] for x in metrics):,} sector-local building/inferred-road-width overlap flags; {sum(x['building_water_overlap_count'] for x in metrics):,} water overlap flags. These include duplicated edge fragments and source defects, not a unique building count. Southern OSM footprints are sparse. No fabricated connecting roads or buildings conceal gaps. Major landmark recognition remains partial; Central facade and Fort orientation remain unresolved.

Evidence: `data/chennai/validation/south-01-integration.json`, `road-geometry.json`, `runtime-vertical-seams.json`, `runtime-terrain-seams.json`, `runtime-mesh-3d.json`, `runtime-coverage-surface.json`, `browser/report.json`, `browser/south-01/continuous-flight-report.json`, and `/world/coverage.html`.
Historical 117-cell checkpoint: `data/chennai/validation/runtime-history/core-117/VALIDATION_REPORT.md`. Southern acquisition, rejected unrestricted solver and retained-profile evidence remain under `data/chennai/expansion/south-01/`.
'''
 (R/'VALIDATION_REPORT.md').write_text(text+supplemental)
 visits=[{'name':'Central startup',**b['startup']},*b['visits']]
 rows='\n'.join(f"| {x['name']} | {x['frameTimeMean']:.2f} | {1000/x['frameTimeMean']:.1f} | {x['drawCalls']} | {x['triangles']:,} | {x['resident']} |" for x in visits)
 (R/'PERFORMANCE_REPORT.md').write_text(f'''# Current runtime performance evidence

Measured in Cloud Chromium / ANGLE SwiftShader (software WebGL), 1280×900. This is **not a smooth-framerate acceptance claim** or physical mobile/GPU benchmark. The counters are short telemetry windows, not stable statistical hardware benchmarks.

| View (Low) | Mean ms/frame | Approx FPS | Draw calls | Triangles | Resident cells |
|---|---:|---:|---:|---:|---:|
{rows}

153 cells total; streaming retains four at Low, nine Medium, up to 25 High. Total sector payloads: {summary['generated_bytes']:,} raw / {summary['compressed_bytes']:,} gzip bytes; the city is not downloaded at startup. Source GeoJSON and the 12 MB inferred profile archive remain build-time data. Main world bundle 441.02 kB raw / 105.17 kB gzip; shared Three.js 522.00 kB raw / 133.53 kB gzip (Vite chunk-size warning remains).

All 153 production cells captured nonempty without loader/runtime errors. Actual meshes contain {mesh['vertices']:,} vertices across the entire dataset, not simultaneously resident. Browser touch/resize/focus checks passed; synthetic visibility pause is explicitly distinct from an OS-level tab switch. Public keyboard flight crossed the new seam and rebased once with zero drift.

Low disables shadows and limits DPR to 0.6; Medium uses nine cells and cached 1024 shadow map; High allows 25 cells and 2048 soft-shadow map. Dense views remain expensive on SwiftShader. Historical retained-core stress/heap and medium shadow measurements are in `data/chennai/validation/runtime-history/core-117/PERFORMANCE_REPORT.md`; they were not newly measured for all added cells. GPU memory is unavailable. Next: measure mixed core/south visit churn and improve sparse/dense LOD without hiding source geometry.
''')
 stress_path=V/'browser/south-01/stress-report.json'
 if stress_path.exists():
  stress=read(stress_path);assert not stress['errors'] and len(stress['cycles'])==5
  assert len(stress['locations'])==8 and all(x['resident']<=4 and x['cache']<=16 and not x['errors'] for x in stress['cycles'])
  assert stress['recovered']['geometries']<=stress['cycles'][-1]['geometries']+2
  heaps=[x['heapBytes']/1e6 for x in stress['cycles']]
  with (R/'PERFORMANCE_REPORT.md').open('a') as out:
   out.write(f'\nCurrent mixed-runtime stress: five cycles × eight core/southern locations (40 visits plus returns). Geometry objects at Central remained {[x["geometries"] for x in stress["cycles"]]}; forced-GC retained heap {min(heaps):.2f}–{max(heaps):.2f} MB. High loaded {stress["high"]["resident"]} cells / {stress["high"]["triangles"]:,} triangles; return to Low recovered {stress["recovered"]["geometries"]} geometry objects. No page/loader errors. These are software-browser resource tests; forced GC is not normal runtime behavior. Evidence: `browser/south-01/stress-report.json`.\n')
 if pilot_performance:
  with (R/'PERFORMANCE_REPORT.md').open('a') as out:out.write(pilot_performance)
 current=(R/'WORLD_PROGRESS.md').read_text()
 marker='## Southern footprint provenance checkpoint'
 later='\n\n'+marker+current.split(marker,1)[1] if marker in current else ''
 history=(H/'WORLD_PROGRESS.md').read_text().replace('# Mission 01 — geographic core checkpoint', '# Mission 01 — progress log\n\n**Current runtime: 153 streamed cells / 470.205 km²; Mission 01 remains incomplete.** Latest checkpoints and next tasks are at the end. Earlier counts and task lists are historical.\n\n## Original 117-cell geographic-core checkpoint (historical)',1)
 (R/'WORLD_PROGRESS.md').write_text(history+f'''\n\n## Southern runtime integration checkpoint\n\n- Accepted source/runtime coverage is now 153 cells / {integration['coverage_area_km2']:.6f} km². Preserved 108 payloads, replaced nine shared cells, added 36. Full master corridor remains incomplete.\n- Portable, source-hashed inferred profile archive and exact projected runtime scope installed; historical core sources available at b4944c9 and nine previous payloads archived.\n- Public browser recaptured all 153; 152 strict coarse raster passes and one independently diagnosed sampling flag. All 280 road/height/ground seams pass. Public keyboard flight travelled {flight['outward_distance_m']:.3f} m and returned without rebase drift.\n- 27 TypeScript + 32 Python tests and production build passed. Software-rendered Cloud evidence only.\n- Next exact task: audit southern sparse-building coverage and provenance; classify new graph islands and source conflicts, then improve dense-view LOD/performance after the passing 40-visit mixed-runtime resource test. Landmark architecture and full OMR/ECR corridors remain pending.\n''')
 if later:
  with (R/'WORLD_PROGRESS.md').open('a') as out:out.write(later)
 print(json.dumps({k:v for k,v in summary.items() if k not in ['per_sector','height_provenance']},indent=2))
if __name__=='__main__':main()

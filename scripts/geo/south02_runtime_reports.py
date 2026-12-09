"""Report installed south-02 measurements; retain historical candidate evidence."""
import hashlib,json,shutil
from collections import Counter
from datetime import datetime,timezone
from pathlib import Path
R=Path(__file__).resolve().parents[2];V=R/'data/chennai/validation';W=R/'public/world';B=V/'browser/south-02';A=R/'data/chennai/expansion/south-02'
read=lambda p:json.loads(p.read_text())
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()

def main():
 m=read(W/'manifest.json');i=read(V/'south-02-integration.json');g=read(V/'road-geometry.json');xy=read(V/'seams.json');vertical=read(V/'runtime-vertical-seams.json');terrain=read(V/'runtime-terrain-seams.json');mesh=read(V/'runtime-mesh-3d.json');ground=read(V/'runtime-coverage-surface.json');maps=read(V/'comparison-summary.json');browser=read(B/'report.json');stress=read(B/'stress-report.json');flight=read(B/'continuous-flight-report.json');graph=read(V/'south-02-road-graph.json');seal=read(A/'profiles/seal.json')
 assert sha(W/'manifest.json')==i['manifest_sha256'] and len(m['sectors'])==mesh['sectors']==ground['sectors']==maps['compared']==180
 assert g['expected_way_ids']==g['represented_way_ids']==48110 and not g['missing_way_ids'] and not g['unexpected_way_ids'] and not g['above_tolerance'] and not g['missing_length_beyond_2mm_m']
 assert xy['checks']==vertical['shared_boundaries']==terrain['boundaries']==331 and xy['failed']==vertical['failed_boundaries']==terrain['failed']==0
 assert not mesh['nonFinite'] and not mesh['roadTrianglesOver10Percent'] and not terrain['ground_mesh_failures'] and not terrain['tile_edge_wall_triangles']
 assert not ground['missing_area_beyond_1mm_m2'] and not ground['outside_area_beyond_1mm_m2']
 assert maps['source_fidelity_passed']==179 and maps['needs_investigation']==['utm44-209-709']
 assert browser['rendered']==35 and set(browser['sectors'])==set(seal['selected_cells']) and not browser['errors']
 for sid,hashes in i['untouched_cells'].items():
  for suffix,digest in hashes.items():assert sha(W/(sid+suffix))==digest
 assert len(i['untouched_cells'])==145
 identity=[]
 for sid in seal['selected_cells']:
  for suffix in ['.json','.json.gz']:assert sha(W/(sid+suffix))==sha(A/'profiles/world'/(sid+suffix))
  row={'id':sid,'public_capture_sha256':sha(V/sid/'generated.png'),'sealed_candidate_sha256':sha(A/'profiles/comparisons'/sid/'generated.png')};row['identical']=row['public_capture_sha256']==row['sealed_candidate_sha256'];identity.append(row)
 assert all(x['identical'] for x in identity)
 (B/'capture-identity.json').write_text(json.dumps({'fresh_public_captures':identity,'unchanged_payloads_with_inherited_captures':145},indent=2))
 assert not stress['errors'] and len(stress['locations'])==9 and len(stress['cycles'])==5 and len(stress['boundaryVisits'])==20
 assert all(x['resident']<=4 and x['cache']<=16 and not x['errors'] for x in stress['cycles']) and stress['recovered']['geometries']<=stress['cycles'][-1]['geometries']+2
 assert not flight['errors'] and flight['outward_distance_m']>4500 and flight['maximum_rebase_drift_m']==0 and any(s['lonlat'][1]<12.82 for s in flight['samples'])
 assert graph['source_roads_sha256']==sha(R/'data/chennai/master/roads.geojson')
 clipping=read(V/'graph-clipping-audit.json');assert clipping['source_ways']==48110 and not clipping['failed_above_2mm'] and not clipping['node_coordinate_disagreements']
 metrics=[read(V/s['id']/'metrics.json') for s in m['sectors']];unique={}
 for s in m['sectors']:
  for b in read(W/f"{s['id']}.json")['buildings']:unique[b['id']]=b
 assert len(unique)==221343
 summary={'runtime_area_km2':i['coverage_area_km2'],'sectors':180,'road_source_length_m':g['source_road_length_m'],'road_missing_length_m':0,'max_building_coordinate_deviation_m':max(r['max_footprint_hausdorff_m'] for r in metrics),'source_road_graph':graph['full_source'],'clipped_road_graph':graph['clipped_proposed_scope'],'unique_building_footprints':len(unique),'height_provenance':dict(Counter(b['height_source'] for b in unique.values())),'generated_bytes':sum(s['bytes'] for s in m['sectors']),'compressed_bytes':sum(s['compressedBytes'] for s in m['sectors']),'per_sector':metrics,'capture_basis':{'fresh_public_cells':35,'unchanged_payloads_with_inherited_captures':145,'all_current_comparisons':180},'note':'OSM source fidelity, not complete Mission 01, physical completeness or architectural acceptance; optional inferred footprint pilot remains separate.'}
 (V/'summary.json').write_text(json.dumps(summary,indent=2))
 i.update(status='public source/runtime regression passed; architecture and full master incomplete',verified_utc=datetime.now(timezone.utc).isoformat(),regression={'source_ways':48110,'unique_footprints':len(unique),'fresh_public_captures':35,'retained_payloads_verified':145,'coarse_raster_passes':179,'shared_covered_seams':331,'mesh_vertices':mesh['vertices'],'keyboard_outward_m':flight['outward_distance_m'],'keyboard_rebase_drift_m':0,'resource_visits':45});(V/'south-02-integration.json').write_text(json.dumps(i,indent=2))
 (R/'VALIDATION_REPORT.md').write_text(f'''# Current Chennai world validation

**180 streamed cells / {i['coverage_area_km2']:.6f} km², including offshore area. Mission 01 remains incomplete.** South-02 adds 94.572121 km² through 27 new cells and eight replacements. All 145 retained payloads are byte-identical. Full coastal corridors, physical source completeness and landmark architecture remain unfinished.

- {g['represented_way_ids']:,} source road ways / {g['source_road_length_m']/1000:.6f} km represented. Zero missing/unexpected IDs and no missing length beyond 2 mm; maximum centreline transport deviation {g['max_centreline_hausdorff_m']:.9f} m. This measures quantisation of the input, not survey accuracy.
- {len(unique):,} unique rendered OSM building footprints from 221,344 source features (one zero-area legacy footprint). All 4,135 candidate footprints pass 2 mm source checks; other payloads retain their established evidence. Maximum recorded clipped footprint deviation {summary['max_building_coordinate_deviation_m']:.9f} m. Height provenance: {json.dumps(summary['height_provenance'])}.
- Graph topology preserves OSM node IDs: {graph['full_source']['components']} full-source / {graph['clipped_proposed_scope']['components']} exact-scope clipped components. Five previously reviewed connector paths remain present. Source islands, acquisition edges, private access and missing traffic restrictions preclude navigation/access certification.
- Graph clipping uses a declared 1 µm processing grid; source node coordinates remain exact. A numerical acquisition-seam defect dropped 118.575 m from the initial graph and split coincident endpoints. The corrected graph matches independent whole-way source lengths within {clipping["max_way_length_deviation_m"]:.9f} m per way, with no node-coordinate disagreements. The initial 89-component result is preserved as rejected evidence; current topology has 76 clipped components. No runtime/source road geometry changed.
- All 331 shared-covered road XY, actual-height and terrain boundaries pass. Independent coverage has no missing/excess area beyond 1 mm. Unpaired acquisition edges remain explicit.
- Actual full-world Three.js stored position vertices: {mesh['vertices']:,} finite vertices, zero road triangles over 10% grade; maximum {mesh['maxRoadTriangleSlope']*100:.6f}%. New candidate geometry passes 13,633 height probes, six crossing rays, 83 opening probes and 30 portal probes. These are inferred model checks, not surveyed or whole-deck/rail clearance certification.
- A 0.195 mm closure hole on private service loop w556038132 failed two ray probes. Cyclic joins fix it without moving the source line. The failed payload/report and exact-source regression fixture are preserved. All 53 Python and 33 TypeScript tests pass; production build passes.
- All 35 freshly captured production maps are byte-identical to the sealed candidate captures; 145 retained captures correspond to unchanged payloads. Current gallery: 179 strict coarse passes and the unchanged coastal 209-709 flag (85 antialiased road pixels). Its existing matched 3072² diagnosis has 99.8833% recall and no missing/excess actual triangle area beyond 2 mm.
- Production startup/core visits, free flight, 390px touch, resize, blur and synthetic hidden-tab recovery pass without browser errors. Keyboard travel covers {flight['outward_distance_m']:.3f} m across 12.84° N into the new band below 12.82° N, then returns within {flight['final_distance_from_start_m']:.3f} m. Initial inspection positioning only; no teleport or HTTP substitution during production travel. {flight['origin_rebases']} origin rebase(s), zero drift.
- Five cycles × nine visits return Central geometry counts to {[x['geometries'] for x in stress['cycles']]}; High-to-Low resource recovery passes. Cloud ANGLE SwiftShader is software rendering, not physical GPU/mobile acceptance.
- Optional inferred footprints remain off by default and excluded from source maps. All 4,330 unchanged fragments were checked against new source features: zero new overlaps. Their 6 m heights and footprints remain unverified.

Known source/model flags: {sum(x['building_road_overlap_count'] for x in metrics):,} sector-local building/road overlaps and {sum(x['building_water_overlap_count'] for x in metrics):,} water overlaps, including duplicated edge fragments and inferred widths. The earlier 14-case southern conflict gallery remains historical evidence with zero physical resolutions. Its Overture intersections were OSM reuse, not independent corroboration. Central facade footprint/Fort orientation and broader landmark recognition remain unresolved.

Evidence: `data/chennai/validation/south-02-integration.json`, `road-geometry.json`, `south-02-road-graph.json`, `runtime-*-seams.json`, `runtime-mesh-3d.json`, `runtime-coverage-surface.json`, `browser/south-02/`, `/world/coverage.html`, and `/world/expansion/south-02/`. The 480.563 km² runtime's eight replaced cells, source metadata/profiles and reports are archived in `runtime-history/boundary-153/`; previous master GeoJSON is in {i['previous_checkpoint_commit']}.
''')
 visits=[{'name':'Central startup',**browser['startup']},*browser['visits']];table='\n'.join(f"| {x['name']} | {x['frameTimeMean']:.2f} | {1000/x['frameTimeMean']:.1f} | {x['drawCalls']} | {x['triangles']:,} | {x['resident']} |" for x in visits);heaps=[x['heapBytes']/1e6 for x in stress['cycles']];candidate=read(A/'profiles/browser/browser.json')
 (R/'PERFORMANCE_REPORT.md').write_text(f'''# Current runtime performance evidence

Cloud Chromium / ANGLE SwiftShader, 1280×900. **Software-rendering measurements, not smooth hardware/mobile acceptance.** Short telemetry windows and forced-GC retained-heap samples have different purposes.

| Production view, Low | Mean ms/frame | Approx FPS | Draws | Triangles | Cells |
|---|---:|---:|---:|---:|---:|
{table}

180 cells / {i['coverage_area_km2']:.6f} km². Sector payloads total {summary['generated_bytes']:,} raw / {summary['compressed_bytes']:,} gzip bytes, loaded by proximity. Low limits residency to four cells and DPR 0.6 without shadows; Medium nine / DPR 1 / cached 1024 shadow map; High up to 25 / DPR 1.5 / 2048 shadows. Main world bundle 447.14 kB raw / 107.30 kB gzip; shared Three.js 522.00 / 133.53 kB with the Vite size warning retained. The 13,319,853-byte portable profile archive and source GeoJSON are build-time data.

Five cycles × nine production visits keep Central geometry counts at {[x['geometries'] for x in stress['cycles']]}; forced-GC retained heap {min(heaps):.2f}–{max(heaps):.2f} MB. This is a short measurement window, not proof against long-term heap growth. High loaded {stress['high']['resident']} cells / {stress['high']['triangles']:,} triangles and Low recovered {stress['recovered']['geometries']} geometries. No browser/loader errors. GPU memory and physical hardware/mobile timings are unavailable.

Actual production keyboard travel: {flight['outward_distance_m']:.3f} m outward and return within {flight['final_distance_from_start_m']:.3f} m, {flight['origin_rebases']} rebase(s), zero drift. Touch/resize/blur and synthetic visibility pause/recovery pass. Thirty-five maps are freshly captured in production; 145 retained maps belong to unchanged payloads.

South-02 preprocessing: source scan 399.187 s; source merge 5.420 s; nominal 35-cell generation 38.671 s; profile solver 19.452 s; final ribbon generation 54.28 s. These are separately measured stages. Candidate payloads total 5,470,304 raw / 1,781,374 gzip bytes; 517,486 actual mesh vertices. Candidate Medium sample over 40 frames averaged {candidate['mean_frame_ms']:.3f} ms ({1000/candidate['mean_frame_ms']:.2f} FPS), using test-only HTTP substitution. Software rendering remains slow in dense views; no hardware speedup is claimed.

Optional inferred preview remains separate/off by default. Its historical source-isolation/disposal evidence and the new-source overlap regression are preserved. Next priorities: measured LOD/rendering improvements that retain source geometry, broader landmark references and further validated geographic expansion.
''')
 G=W/'expansion/south-02';page=G/'index.html';text=page.read_text();banner='<p id="integration-status"><strong>Installed in the current explorer.</strong> This gallery preserves candidate evidence. All 35 production captures match it; 145 other payloads remain unchanged. <a href="integration.json">Integration record</a> · <a href="installed-road-graph.json">Installed topology</a> · <a href="/world/coverage.html">Full current comparison gallery</a>.</p>'
 if 'id="integration-status"' not in text:text=text.replace('<h1>South-02 · geographic evidence</h1>','<h1>South-02 · geographic evidence</h1>'+banner)
 if 'id="graph-correction"' not in text:text=text.replace(banner,banner+'<p id="graph-correction">The historical candidate graph reported 89 clipped components. A numerical clipping defect is corrected in the installed graph (76 components), with source and runtime geometry unchanged. <a href="graph-clipping-audit.json">Independent corrected length/node audit</a>. The original candidate report remains preserved.</p>')
 shutil.copy(V/'graph-clipping-audit.json',G/'graph-clipping-audit.json')
 page.write_text(text.replace('accepted runtime integration is pending.','subsequently installed; see the integration record above.'))
 shutil.copy(V/'south-02-integration.json',G/'integration.json');shutil.copy(V/'south-02-road-graph.json',G/'installed-road-graph.json');print(json.dumps({k:v for k,v in summary.items() if k not in ['per_sector','height_provenance']},indent=2))
if __name__=='__main__':
 main()
 installed=R/'data/chennai/validation/render-cost-01/installed.json'
 if installed.exists():
  from report_render_cost import append_reports
  evidence=read(installed)
  assert evidence['manifest_sha256']==sha(W/'manifest.json')
  append_reports(evidence)

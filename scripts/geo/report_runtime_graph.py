"""Publish scoped connectivity evidence without claiming physical route permission."""
import json,hashlib,html,math,shutil
from pathlib import Path
from shapely.geometry import shape,LineString,box
from shapely.ops import transform
from pyproj import Transformer
from pipeline_scope import settings
R=Path(__file__).resolve().parents[2];V=R/'data/chennai/validation/runtime-road-graph';O=R/'public/world/road-review/south-01';C=settings();read=lambda p:json.loads(p.read_text())
def main():
 if (R/'data/chennai/validation/boundary-halo-01-integration.json').exists():raise RuntimeError('Historical south-01 audit: replay d1843f6 in isolation; use audit_boundary_halo_graph.py for the installed boundary extension.')
 graph=read(V/'summary.json');review=read(V/'reference-review.json');merged=read(V/'merged-core-paths.json');assert graph['source_components']==51 and graph['clipped_components']==75 and review['source_identity_checks']==53 and review['unexpected_in_scope_drive_ways']==0 and review['unresolved_in_bounded_reference']==0
 assert hashlib.sha256((C['output']/'manifest.json').read_bytes()).hexdigest()==graph['source_manifest_sha256'];assert hashlib.sha256((C['source']/'roads.geojson').read_bytes()).hexdigest()==graph['source_roads_sha256']
 P=Transformer.from_crs(4326,32644,always_xy=True).transform;master=transform(P,shape(read(C['source']/'boundary.geojson')['features'][0]['geometry']));built={s['id'] for s in read(C['output']/'manifest.json')['sectors']};expansion=[]
 for c in review['components']:
  path=c['drive_class_path']
  if not path:continue
  g=LineString(path['coordinates']);outside=g.difference(C['scope']);a,b,x,y=outside.bounds;cells=[]
  for ix in range(math.floor(a/2000),math.floor(x/2000)+1):
   for iy in range(math.floor(b/2000),math.floor(y/2000)+1):
    clip=outside.intersection(box(ix*2000,iy*2000,(ix+1)*2000,(iy+1)*2000))
    if clip.length>.002:
     id=f'utm44-{ix}-{iy}';cells.append({'id':id,'connector_length_m':clip.length,'runtime_cell_exists':id in built,'status':'requires broader source coverage within existing partial cell' if id in built else 'planned cell; not generated'})
  expansion.append({'component':c['component'],'connector_length_m':g.length,'outside_current_scope_m':outside.length,'outside_master_beyond_1mm_m':g.difference(master.buffer(.001)).length,'affected_cells':cells,'scope':'Prioritisation evidence, not acquired/generated expansion or an access-approved route.'})
 (V/'boundary-expansion-candidates.json').write_text(json.dumps(expansion,indent=2));shutil.copy(V/'boundary-expansion-candidates.json',O/'boundary-expansion-candidates.json')
 path=merged[0]['prior_visible_island_to_current_main_path'];assert path is not None
 captions=[];articles=[]
 for i,c in enumerate(review['components']):
  chosen=c['drive_class_path'] or c['all_highway_path'];classes=sorted({t['highway'] for t in chosen['way_tags'].values()});access=sorted({t.get('access','unspecified') for t in chosen['way_tags'].values()});bounds=c['reference_metadata']['map_bounds'];cid=c['component'];finding=html.escape(c['finding']);length=chosen['length_m'];out=chosen['outside_rendered_scope_m']
  captions.append(f"| {cid} | {c['source_way_count']} | {length:.3f} | {out:.3f} | {', '.join(classes)} | {', '.join(access)} |")
  articles.append(f'<article><h2>Case {i+1} · {c["source_way_count"]} source ways</h2><p><code>{cid}</code></p><p>{finding}</p><p>Minimum undirected component connector: {length:.2f} m; {out:.2f} m outside current coverage. Classes: {", ".join(classes)}. Access tags: {", ".join(access)}. This is not a legal/drivable route determination or a travel distance from a player start.</p><div>'+''.join(f'<figure><a href="{cid}/{mode}.png"><img loading="lazy" src="{cid}/{mode}.png" alt="{label}"></a><figcaption>{label}</figcaption></figure>' for mode,label in [('reference','Pinned OSM reference · all highway classes'),('runtime','Actual runtime JSON centrelines · selected classes, clipped')])+f'</div><p>North up · EPSG:32644 · {(bounds[2]-bounds[0]):.0f} m square · 768 px. <a href="{cid}/reference.json">Reference metadata</a> · <a href="{cid}/review.json">Paths, IDs, tags and finding</a></p></article>')
 summary={k:v for k,v in graph.items() if k!='component_classifications'};summary.update(new_component_findings={k:review[k] for k in ['components_reviewed','source_identity_checks','drive_class_boundary_paths','excluded_class_paths','unresolved_in_bounded_reference','unexpected_in_scope_drive_ways']},prior_visible_core_island_link_m=path['length_m'],full_source_component_link_m=merged[0]['full_source_path']['length_m'],reference_iterations=2,physical_route_permissions_certified=False)
 (V/'report-summary.json').write_text(json.dumps(summary,indent=2));(O/'summary.json').write_text(json.dumps(summary,indent=2));shutil.copy(V/'merged-core-paths.json',O/'merged-core-paths.json')
 report=f'''# Integrated road-network reference audit

The integrated **full-way source graph has51 components**, while exact clipping to the rendered geographic scope yields **75 visible components**. They answer different questions. The original core had46 full-source and65 clipped components. Graphs preserve OSM node IDs; crossings in space never create synthetic junctions. Zero-length explicitly shared-node edges are retained in the general algorithm (none occurs in this snapshot).

Current source graph:162,768 nodes /184,516 edges. Visible graph:160,425 nodes /182,029 edges; largest visible component159,873 nodes. Visible source-edge length is{graph['visible_source_edge_length_m']/1000:.6f}km, matching the independent road-geometry audit. This is undirected structural connectivity, not one-way/access/turn-aware routing.

## Change from the original core

Six new source components were added, one former core component merged with the main source network, and44 other core components were retained:46+6−1=51. A shortest undirected source-component connector is289.098m. Restricting the start to nodes actually visible in the original core and the target to original-core nodes in the largest current visible component yields a **{path['length_m']:.3f}m** path, wholly within the new rendered scope. This path includes Kalaingar Karunanidhi Salai (one-way tagged) and an unpaved permissive residential way; it is not a vehicle-route permission claim. See merged-core-paths.json.

## Six new cases — pinned snapshot evidence

All53 island source ways retain identical node IDs/coordinates in the broader reference extract from the same2026-11-14T21:20:41Z PBF. Five have selected-class source connections beyond the current acquisition boundary. One uses the excluded highway=track, surface=unpaved way w390882996 inside the scope. Track exclusion is a current class-selection policy, not proof that a track is physically undriveable. A private-tagged service connector is also preserved as evidence, not public-access authorization.

| Component | Source ways | Connector m | Outside current scope m | Highway classes | Access tags |
|---|---:|---:|---:|---|---|
'''+ '\n'.join(captions)+'''

No selected-class road missing inside the exact current projected scope was found in these six reference windows. This does not certify completeness across every Chennai street or all transport classes.

The first reference windows left three searches unresolved. Their reached networks extended beyond those windows, so treating them as missing junctions would have been incorrect. The second iteration expands to include the reached geometry and200m padding, resolving all six structural separations. Initial sources/maps/reports are preserved under iteration-1/. No runtime or master-road geometry was changed.

## Matched reference maps

Six north-up pairs share exact projected bounds, orientation and scale, recorded per case. Left: all-highway pinned OSM reference. Right: centrelines read from actual runtime sector JSON, clipped to current scope. These are vector diagnostic plots, **not new WebGL captures** or architectural scores. Gray: selected road classes; orange: excluded classes; red: reviewed component; green: representative source path; gold: acquisition boundary; dots: tagged barriers. Existing actual WebGL sector comparisons remain separate.

## Expansion priorities and limitations

boundary-expansion-candidates.json lists the cells intersected by the five outside connectors and measures any extent beyond the master study boundary. These are future acquisition priorities, not new generated coverage. Partial existing cells need their source envelope expanded, not a copied or invented connector. The unpaved track needs a deliberate, attributed transport-class policy before inclusion. Existing core physical-access questions, one-way/turn restrictions, landmark architecture, inferred elevations and the full corridor remain unresolved.
'''
 report=report.replace('has51','has 51').replace('had46','had 46').replace('and65','and 65').replace('graph:162','graph: 162').replace('/184','/ 184').replace('graph:160','graph: 160').replace('/182','/ 182').replace('component159','component 159').replace('is6061','is 6061').replace('and44','and 44').replace('retained:46','retained: 46').replace('is289','is 289').replace('All53','All 53').replace('same2026','same 2026').replace('and200m','and 200 m')
 (V/'report.md').write_text(report)
 (O/'index.html').write_text(f'<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width"><link rel="icon" href="data:,"><title>Southern road-network audit</title><style>body{{font:15px system-ui;max-width:1150px;margin:24px auto;padding:0 16px;background:#eee7d6;color:#294d44}}article{{padding:18px;background:#fff8e8;border-radius:16px;margin:24px 0}}article div{{display:flex;flex-wrap:wrap}}figure{{width:48%;margin:4px}}img{{width:100%}}a{{color:#286b66}}code{{overflow-wrap:anywhere}}@media(max-width:600px){{figure{{width:100%}}}}</style><h1>Southern road-network audit</h1><p><strong>51 full-source components; 75 components inside rendered coverage.</strong> Geographic clipping can separate roads whose connections lie outside the current boundary. Six new source components plus one prior merger explain the change from 46 to 51.</p><p>Five new cases connect outside coverage. One connects through an excluded unpaved track. All 53 reviewed source ways match the pinned reference; no missing in-scope road from the selected classes was found in these windows. Access and one-way permission are not certified. The prior visible core island has a {path["length_m"]:.2f} m undirected path to the main visible network after expansion.</p><p>Gray: selected road classes; orange: excluded classes; red: reviewed component; green: source path; gold: acquisition boundary; dots: tagged barriers. Maps use matched bounds and north-up orientation. Runtime maps plot sector JSON, not new WebGL screenshots. The first iteration was too small for three cases; expanded references resolved their source connections without adding invented roads.</p><p><a href="summary.json">Measured graph summary</a> · <a href="reference-review.json">All path/source evidence</a> · <a href="merged-core-paths.json">Former core connection</a> · <a href="boundary-expansion-candidates.json">Future boundary priorities</a> · <a href="/world.html">Explorer</a></p>'+''.join(articles)+'<p>© OpenStreetMap contributors · ODbL-1.0 · pinned Geofabrik snapshot 2026-11-14. No geometry changed; physical road access and full-world completion remain unverified.</p>')
 print(json.dumps({'source':51,'visible':75,'new_cases':6,'boundary_connections':5,'excluded_track_connection':1,'visible_core_link_m':path['length_m'],'outside_master_m':[r['outside_master_beyond_1mm_m'] for r in expansion]},indent=2))
if __name__=='__main__':main()

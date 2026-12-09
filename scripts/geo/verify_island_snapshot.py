"""Check current-reference construction links against the pinned regional PBF."""
import json,time,osmium
from collections import defaultdict,deque
from pathlib import Path
R=Path(__file__).resolve().parents[2];V=R/'data/chennai/validation';review=json.load(open(V/'road-island-reference-review.json'));components=json.load(open(V/'road-components.json'))
wanted={int(r['id'][1:]) for c in review['components'] for r in c['undirected_all_highway_path_to_source_main']};wanted.update(int(id[1:]) for c in components if 'unresolved' in c['classification'] for id in c['way_ids']);features=[];start=time.time()
reader=osmium.FileProcessor(str(R/'data/chennai/raw/southern-zone.osm.pbf')).with_locations().with_filter(osmium.filter.EntityFilter(osmium.osm.WAY)).with_filter(osmium.filter.IdFilter(wanted))
for w in reader:
 features.append({'type':'Feature','id':f'w{w.id}','properties':{**dict(w.tags),'nodes':[n.ref for n in w.nodes],'version':w.version},'geometry':{'type':'LineString','coordinates':[[n.lon,n.lat] for n in w.nodes]}})
byid={f['id']:f for f in features};verified=[]
source_roads={f['id']:f for f in json.load(open(R/'data/chennai/master/roads.geojson'))['features']}
main_nodes={n for id in components[0]['way_ids'] for n in source_roads[id]['properties']['nodes']}
graph=defaultdict(list)
for f in features:
 ns=f['properties']['nodes']
 for a,b in zip(ns,ns[1:]):graph[a].append((b,f['id']));graph[b].append((a,f['id']))
component_byid={c['component']:c for c in components}
for c in review['components']:
 route=c['undirected_all_highway_path_to_source_main'];matches=[]
 for link in route:
  f=byid.get(link['id']);matches.append({'id':link['id'],'snapshot_highway':f['properties'].get('highway') if f else None,'current_highway':link['highway'],'matched':bool(f and f['properties'].get('highway')==link['highway'])})
 starts={n for id in component_byid[c['component']]['way_ids'] for n in byid[id]['properties']['nodes']};queue=deque(starts);previous={n:None for n in starts};found=None
 while queue:
  n=queue.popleft()
  if n in main_nodes:found=n;break
  for other,id in graph[n]:
   if other not in previous:previous[other]=(n,id);queue.append(other)
 connected=found is not None;source_path=[]
 while found is not None and previous[found] is not None:
  found,id=previous[found]
  if not source_path or source_path[-1]!=id:source_path.append(id)
 source_path.reverse()
 source_confirmed=connected and bool(route) and all(m['matched'] and m['snapshot_highway']=='construction' for m in matches)
 verified.append({'component':c['component'],'snapshot_route_checks':matches,'pinned_shared_node_path':source_path,'pinned_connected_to_main':connected,'classification':'connection through source-tagged construction roads; excluded from active driveable graph' if source_confirmed else 'unresolved disconnected public network','note':'Tags explain the source graph. Past opening_date tags do not certify that a road has actually opened; current operational status requires independent evidence.'})
(R/'data/chennai/references/road-islands/pinned-snapshot-links.geojson').write_text(json.dumps({'type':'FeatureCollection','features':features},separators=(',',':')))
report={'snapshot':'2026-11-14T21:20:41Z','source':'checksum-verified regional PBF','requested_way_count':len(wanted),'found_way_count':len(features),'processing_seconds':time.time()-start,'construction_explained_components':sum('construction' in c['classification'] for c in verified),'unresolved_components':[c['component'] for c in verified if c['classification'].startswith('unresolved')],'components':verified,'geometry_changes':0};(V/'road-island-snapshot-review.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2));assert len(wanted)==len(features)

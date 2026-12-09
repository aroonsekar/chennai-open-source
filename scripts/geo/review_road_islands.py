"""Read-only current-reference checks for seven source road islands.
Never changes the pinned geometry or turns a walking link into a driveable road.
"""
import json, datetime, collections, xml.etree.ElementTree as ET
from pathlib import Path
import requests
from shapely.geometry import shape, box
from shapely.ops import transform, unary_union
from pyproj import Transformer
R=Path(__file__).resolve().parents[2]; V=R/'data/chennai/validation'; OUT=R/'data/chennai/references/road-islands';OUT.mkdir(parents=True,exist_ok=True)
P=Transformer.from_crs(4326,32644,always_xy=True);I=Transformer.from_crs(32644,4326,always_xy=True)
features={f['id']:f for f in json.load(open(R/'data/chennai/master/roads.geojson'))['features']}
components=json.load(open(V/'road-components.json'));main_nodes=set(n for id in components[0]['way_ids'] for n in features[id]['properties']['nodes']);session=requests.Session();session.headers['User-Agent']='PolamRight geographic source review/1.0 (read-only OSM reference, github.com/aroonsekar/polam-right)'
results=[]
for component in components:
 if 'unresolved' not in component['classification']:continue
 cid=component['component'];ids=component['way_ids'];geometry=unary_union([transform(P.transform,shape(features[id]['geometry'])) for id in ids]);bbox=list(transform(I.transform,box(*geometry.buffer(75).bounds)).bounds);path=OUT/f'component-{cid}.osm';url='https://api.openstreetmap.org/api/0.6/map';params={'bbox':','.join(f'{v:.7f}' for v in bbox)}
 if not path.exists():
  response=session.get(url,params=params,timeout=45);response.raise_for_status();path.write_bytes(response.content)
  metadata={'source':response.url,'acquired':datetime.datetime.now(datetime.timezone.utc).isoformat(),'bbox':bbox,'crs':'EPSG:4326','scale':'vector reference; no raster zoom','attribution':'© OpenStreetMap contributors, ODbL','component':cid,'use':'current-reference audit; pinned regional geometry remains unchanged'}
  (OUT/f'component-{cid}.json').write_text(json.dumps(metadata,indent=2))
 root=ET.parse(path).getroot();ways={};nodes={};graph=collections.defaultdict(list)
 for node in root.findall('node'):nodes[int(node.attrib['id'])]={'lon':float(node.attrib['lon']),'lat':float(node.attrib['lat']),'tags':{t.attrib['k']:t.attrib['v'] for t in node.findall('tag')}}
 for way in root.findall('way'):
  tags={t.attrib['k']:t.attrib['v'] for t in way.findall('tag')};ns=[int(n.attrib['ref']) for n in way.findall('nd')];id='w'+way.attrib['id'];ways[id]={'tags':tags,'nodes':ns,'version':way.attrib.get('version')}
  if tags.get('highway'):
   for a,b in zip(ns,ns[1:]):graph[a].append((b,id));graph[b].append((a,id))
 start_nodes={n for id in ids for n in ways.get(id,{}).get('nodes',[])};queue=collections.deque(start_nodes);previous={n:None for n in start_nodes};found=None
 while queue:
  n=queue.popleft()
  if n in main_nodes:found=n;break
  for other,id in graph[n]:
   if other not in previous:previous[other]=(n,id);queue.append(other)
 route=[];route_nodes=[]
 while found is not None:
  route_nodes.append(found);edge=previous[found]
  if edge is None:break
  found,id=edge
  if not route or route[-1]!=id:route.append(id)
 route.reverse();route_nodes.reverse()
 changes=[]
 for id in ids:
  old=features[id]['properties'];current=ways.get(id)
  changes.append({'id':id,'current_version':current['version'] if current else None,'nodes_unchanged':bool(current and current['nodes']==old['nodes']),'highway':current['tags'].get('highway') if current else None,'access':current['tags'].get('access') if current else None})
 route_tags=[{'id':id,**ways[id]['tags']} for id in route]
 barriers=[{'node':n,**nodes[n]['tags']} for n in route_nodes if n in nodes and any(k in nodes[n]['tags'] for k in ['barrier','access','motor_vehicle','vehicle'])]
 result={'component':cid,'source_way_count':len(ids),'reference_bbox':bbox,'current_way_checks':changes,'undirected_all_highway_path_to_source_main':route_tags,'path_node_access_evidence':barriers,'reference_highway_classes':dict(collections.Counter(w['tags']['highway'] for w in ways.values() if 'highway' in w['tags'])),'finding':'Mapped connection exists when including all highway categories; inspect route classes/access before any driving decision.' if route else 'No shared-node link to the source main network found in this 75 m padded reference window. Unresolved; proximity does not authorize a synthetic road.'}
 results.append(result);print('review',cid,'path',[r['highway'] for r in route_tags],'unchanged',all(c['nodes_unchanged'] for c in changes),flush=True)
report={'acquired':datetime.datetime.now(datetime.timezone.utc).isoformat(),'attribution':'© OpenStreetMap contributors, ODbL','method':'Seven small current OSM API windows, all highway categories, undirected shared-node search to pinned-source main nodes. This is a connectivity investigation, not routing authorization; one-way/access/turn restrictions are not applied to this search. No geometry modified.','components':results}
(V/'road-island-reference-review.json').write_text(json.dumps(report,indent=2))

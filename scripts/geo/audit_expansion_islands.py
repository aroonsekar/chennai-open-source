"""Review newly introduced full-source islands without inventing graph edges."""
import sys,json,hashlib,math
from pathlib import Path
from datetime import datetime,timezone
from collections import defaultdict
from shapely.geometry import shape,box,mapping
from shapely.ops import transform,unary_union
from shapely import STRtree
from pyproj import Transformer
from PIL import Image,ImageDraw
from road_graph import RoadGraph
R=Path(__file__).resolve().parents[2];identifier=sys.argv[1];assert __import__('re').fullmatch(r'south-\d{2}',identifier)
A=R/'data/chennai/expansion'/identifier;E=R/'data/chennai/experiments'/identifier;meta=json.load(open(A/'audit/source-merge.json'))
def read(p):return json.load(open(p))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
base=R/'data/chennai/master/roads.geojson';source=E/'source/roads.geojson'
assert sha(base)==meta['layers']['roads']['accepted_sha256'] and sha(source)==meta['layers']['roads']['merged_sha256']
P=Transformer.from_crs(4326,32644,always_xy=True);I=Transformer.from_crs(32644,4326,always_xy=True)
features=read(source)['features'];old=read(base)['features'];old_nodes={n for f in old for n in f['properties']['nodes']};old_ids={f['id'] for f in old};graph=RoadGraph();geometries=[];byid={}
for f in features:
 g=transform(P.transform,shape(f['geometry']));geometries.append(g);byid[f['id']]=f
 xy=list(g.coords);ns=f['properties']['nodes']
 for a,b,p,q in zip(ns,ns[1:],xy,xy[1:]):graph.add(str(a),str(b),f['id'],p,q)
tree=STRtree(geometries);groups=graph.components();rows=[];O=A/'audit/new-islands';O.mkdir(exist_ok=True)
for group in groups[1:]:
 if any(int(n) in old_nodes for n in group['nodes']):continue
 ids=sorted(group['ways']);indices=[i for i,f in enumerate(features) if f['id'] in group['ways']];g=unary_union([geometries[i] for i in indices]);near=[int(i) for i in tree.query(g.buffer(2000)) if features[int(i)]['id'] not in group['ways']]
 nearest=min(near,key=lambda i:g.distance(geometries[i])) if near else None
 cx,cy=g.centroid.coords[0];span=max(600,math.ceil(max(g.bounds[2]-g.bounds[0],g.bounds[3]-g.bounds[1])+200));bounds=[cx-span/2,cy-span/2,cx+span/2,cy+span/2];window=box(*bounds)
 im=Image.new('RGB',(768,768),'#f1ead8');draw=ImageDraw.Draw(im)
 def pixel(p):return ((p[0]-bounds[0])/span*768,(bounds[3]-p[1])/span*768)
 for i in tree.query(window):
  line=geometries[int(i)];sid=features[int(i)]['id'];draw.line([pixel(p) for p in line.coords],fill='#d96739' if sid in ids else '#87928a',width=4 if sid in ids else 2)
 name=group['id'];im.save(O/f'{name}.png')
 row={'id':name,'ways':ids,'nodes':sorted(group['nodes']),'source_edges':group['edges'],'source_length_m':sum(geometries[i].length for i in indices),'source_lonlat':list(I.transform(cx,cy)),'source_tags':{sid:byid[sid]['properties'] for sid in ids},'nearest_other_acquired_way':None if nearest is None else features[nearest]['id'],'nearest_other_acquired_geometry_distance_m':None if nearest is None else g.distance(geometries[nearest]),'reference':{'image':name+'.png','source':'Pinned Geofabrik OSM 2026-11-14T21:20:41Z','crs':'EPSG:32644','bounds_utm':bounds,'north_up':True,'metres_per_pixel':span/768,'attribution':'© OpenStreetMap contributors, ODbL-1.0','source_sha256':sha(source)},'status':'New source-node island; no accepted node removed. Physical connectivity and excluded road-class connections unverified; nearest geometry is not a valid junction.'}
 (O/f'{name}.json').write_text(json.dumps(row,indent=2));rows.append(row)
report={'date':datetime.now(timezone.utc).isoformat(),'full_source_components':len(groups),'new_islands_without_accepted_nodes':len(rows),'rows':rows,'source_roads_sha256':sha(source),'method':'Whole extracted source ways; shared OSM node IDs alone create connections. Reports only non-largest components with no accepted source nodes. Context includes acquired drive classes, not a claim of complete global source or physical connectivity.'}
(O/'report.json').write_text(json.dumps(report,indent=2));print(json.dumps({'components':len(groups),'new_islands':len(rows),'rows':[{k:r[k] for k in ['ways','source_length_m','nearest_other_acquired_way','nearest_other_acquired_geometry_distance_m']} for r in rows]},indent=2))

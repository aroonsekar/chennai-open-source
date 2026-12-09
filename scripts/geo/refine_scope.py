import json,re
from pathlib import Path
from shapely.geometry import shape,box,mapping
from shapely.ops import transform,unary_union
from pyproj import Transformer
p=Path('data/chennai/master');d=json.loads((p/'corridors.geojson').read_text());features=[]
for f in d['features']:
 g=shape(f['geometry']);t=f['properties'];name=t.get('name','')+' '+t.get('ref','')
 if g.intersects(box(77.4,8,80.4,13.2)) and (re.search(r'east coast|SH\s*49',name,re.I) or g.intersects(box(80.05,12.5,80.3,13.05))):features.append(f)
d['features']=features;(p/'corridors.geojson').write_text(json.dumps(d,separators=(',',':')))
pj=Transformer.from_crs(4326,32644,always_xy=True).transform;inv=Transformer.from_crs(32644,4326,always_xy=True).transform;gs=[transform(pj,shape(f['geometry'])) for f in features];boundary=unary_union([transform(pj,box(80.18,12.9,80.32,13.12))]+[g.buffer(2000) for g in gs]);(p/'boundary.geojson').write_text(json.dumps({'type':'FeatureCollection','features':[{'type':'Feature','properties':{'status':'proposed named-road envelope; full ECR route pending','buffer_m':2000},'geometry':mapping(transform(inv,boundary))}]}));r=json.loads((p/'acquisition.json').read_text());r['features']['corridors']=len(features);r['proposed_master_area_km2']=boundary.area/1e6;r['master_bbox']=list(transform(inv,boundary).bounds);r['named_corridor_carriageway_km']=sum(g.length for g in gs)/1000;r['scope_filter']='Tamil coastal bounding region; Rajiv Gandhi-name roads only in Chennai/OMR region';(p/'acquisition.json').write_text(json.dumps(r,indent=2));print(json.dumps({k:r[k] for k in ['proposed_master_area_km2','master_bbox','named_corridor_carriageway_km']},indent=2))

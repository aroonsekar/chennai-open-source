"""Independent reference-to-actual-Three.js-cap comparison for optional pilot."""
import json
from pathlib import Path
from shapely.geometry import shape,box,Polygon
from shapely.ops import transform,unary_union
from pyproj import Transformer
R=Path(__file__).resolve().parents[2];V=R/'data/chennai/validation/inferred-south-01';A=R/'data/chennai/references/south-01-buildings/audit';P=Transformer.from_crs(4326,32644,always_xy=True).transform
read=lambda p:json.loads(p.read_text())
region=transform(P,box(80.18,12.84,80.32,12.9));source={f['id']:transform(P,shape(f['geometry'])).intersection(region) for f in read(A/'screened-candidates.geojson')['features']};data=read(V/'actual-mesh.json');manifest=read(R/'public/world/inferred/south-01/manifest.json');rows=[]
groups={}
for item in data['rows']:
 key=(item['sector'],item['id'])
 if key not in groups:groups[key]={**item,'modes':[{'roofOnly':False,'triangles':[]},{'roofOnly':True,'triangles':[]}]}
 for j,mode in enumerate(item['modes']):groups[key]['modes'][j]['triangles'].extend(mode['triangles'])
for item in groups.values():
 ox,oy=item['origin'];expected=source[item['id']].intersection(box(ox,oy-2000,ox+2000,oy));metrics=[]
 for mode in item['modes']:
  actual=unary_union([Polygon([(ox+x,oy-z) for x,z in tri]) for tri in mode['triangles']]);missing=expected.difference(actual.buffer(.002)).area;extra=actual.difference(expected.buffer(.002)).area;deviation=expected.hausdorff_distance(actual)
  metrics.append({'roof_only':mode['roofOnly'],'missing_beyond_2mm_m2':missing,'extra_beyond_2mm_m2':extra,'boundary_deviation_m':deviation,'passes':missing<1e-6 and extra<1e-6 and deviation<.002})
 rows.append({'sector':item['sector'],'id':item['id'],'modes':metrics})
r={'fragments':len(data['rows']),'source_sector_pairs':len(rows),'unique_ids':len({x['id'] for x in rows}),'sectors':len({x['sector'] for x in rows}),'vertices_checked':data['vertices'],'nonfinite':data['nonfinite'],'failed_modes':sum(not m['passes'] for row in rows for m in row['modes']),'max_boundary_deviation_m':max(m['boundary_deviation_m'] for row in rows for m in row['modes']),'note':'Actual Float32 Three.js roof triangles compared to pinned machine-detected footprint geometry. This checks transport/triangulation, not physical correctness or height. Both extruded and roof-only LOD tested. Disconnected clipping fragments are unioned by source ID and sector before comparison.','rows':rows}
(V/'actual-mesh-metrics.json').write_text(json.dumps(r,indent=2));print(json.dumps({k:v for k,v in r.items() if k!='rows'},indent=2))
assert r['unique_ids']==manifest['unique_candidates'] and r['fragments']==manifest['fragments'];assert r['failed_modes']==0

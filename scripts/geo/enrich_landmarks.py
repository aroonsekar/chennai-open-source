"""Acquire area landmarks omitted by building-only filters, preserving actual footprints."""
import osmium,json
from pathlib import Path
from shapely.geometry import shape,box,mapping
from pyproj import Transformer
from shapely.ops import transform
root=Path('data/chennai/master');region=box(80.18,12.9,80.32,13.12);factory=osmium.geom.GeoJSONFactory();found=[]
filters=osmium.filter.TagFilter(('amenity','place_of_worship'),('amenity','university'),('tourism','museum'),('tourism','attraction'),('tourism','gallery'),('historic','fort'),('leisure','stadium'),('railway','station'),('boundary','national_park'))
for o in osmium.FileProcessor('data/chennai/raw/southern-zone.osm.pbf').with_locations().with_areas().with_filter(filters):
 if not o.is_area():continue
 t=dict(o.tags)
 if not t.get('name'):continue
 inside=False
 for ring in o.outer_rings():
  xs=[n.lon for n in ring];ys=[n.lat for n in ring]
  if xs and max(xs)>=80.18 and min(xs)<=80.32 and max(ys)>=12.9 and min(ys)<=13.12:inside=True;break
 if not inside:continue
 g=shape(json.loads(factory.create_multipolygon(o)))
 if not g.intersects(region):continue
 id=('w' if o.from_way() else 'r')+str(o.orig_id());found.append({'type':'Feature','id':id,'properties':{**t,'osm_id':id,'source':'OpenStreetMap'},'geometry':mapping(g)})
(root/'landmark-footprints.geojson').write_text(json.dumps({'type':'FeatureCollection','features':found},separators=(',',':')))
existing=json.loads((root/'landmarks.geojson').read_text());ids={f['id'] for f in existing['features']}
for f in found:
 if f['id'] not in ids:existing['features'].append({'type':'Feature','id':f['id'],'properties':{**f['properties'],'footprint_id':f['id']},'geometry':mapping(shape(f['geometry']).representative_point())})
(root/'landmarks.geojson').write_text(json.dumps(existing,separators=(',',':')));print('Landmark footprints',len(found),'points',len(existing['features']))

"""Streaming OSM extraction; no invented geographic features."""
import osmium,json,time,hashlib,re
from pathlib import Path
if (Path(__file__).resolve().parents[2]/'data/chennai/master/runtime-catalogue.json').exists():
 raise RuntimeError('Core-only extractor: expanded sources are installed. Use an isolated acquisition pipeline; replay old core extraction at b4944c9.')
from shapely.geometry import shape,mapping,box,LineString,Point
from shapely.ops import transform,unary_union
from pyproj import Transformer
ROOT=Path(__file__).resolve().parents[2]; OUT=ROOT/'data/chennai/master'; OUT.mkdir(parents=True,exist_ok=True)
SOURCE=ROOT/'data/chennai/raw/southern-zone.osm.pbf'
BBOX=[80.18,12.90,80.32,13.12]; region=box(*BBOX); project=Transformer.from_crs(4326,32644,always_xy=True).transform
layers={k:[] for k in ['roads','buildings','water','waterways','coastline','railways','parks','landmarks','boundaries','corridors']}; errors=[]; factory=osmium.geom.GeoJSONFactory(); started=time.time()
DRIVE={'motorway','motorway_link','trunk','trunk_link','primary','primary_link','secondary','secondary_link','tertiary','tertiary_link','residential','unclassified','service','living_street'}
def add(layer,g,t,id,nodes=None):
 if g.is_empty:return
 p={**t,'osm_id':id,'source':'OpenStreetMap','geometry_verified':'source-fidelity only'}
 if nodes:p['nodes']=nodes
 layers[layer].append({'type':'Feature','id':id,'properties':p,'geometry':mapping(g)})
class Extract(osmium.SimpleHandler):
 def node(self,n):
  if not (80.18<=n.location.lon<=80.32 and 12.9<=n.location.lat<=13.12):return
  t=dict(n.tags)
  if t.get('name') and (t.get('historic') or t.get('tourism') or t.get('railway')=='station' or t.get('amenity') in ['place_of_worship','university'] or t.get('place')):add('landmarks',Point(n.location.lon,n.location.lat),t,f'n{n.id}')
 def way(self,w):
  t=dict(w.tags); h=t.get('highway'); name=t.get('name','')+' '+t.get('ref',''); corridor=h in DRIVE and bool(re.search(r'east coast|rajiv gandhi|old mahabalipuram|SH\s*49',name,re.I))
  layer='roads' if h in DRIVE else 'coastline' if t.get('natural')=='coastline' else 'waterways' if t.get('waterway') in ['river','canal','stream','drain'] else 'railways' if t.get('railway') in ['rail','light_rail','subway'] else None
  if not layer and not corridor:return
  try:
   coords=[(n.lon,n.lat) for n in w.nodes]; g=LineString(coords)
   if corridor and g.intersects(box(77.4,8.0,80.4,13.2)) and (re.search(r'east coast|SH\s*49',name,re.I) or g.intersects(box(80.05,12.5,80.3,13.05))):add('corridors',g,t,f'w{w.id}',[n.ref for n in w.nodes])
   if layer and g.intersects(region):add(layer,g,t,f'w{w.id}',[n.ref for n in w.nodes])
  except Exception as e:errors.append([f'w{w.id}',str(e)])
 def area(self,a):
  t=dict(a.tags);layer='buildings' if 'building' in t and t['building']!='no' else 'water' if t.get('natural')=='water' or t.get('waterway')=='riverbank' or t.get('landuse') in ['reservoir','basin'] else 'parks' if t.get('leisure') in ['park','garden','nature_reserve','pitch'] or t.get('landuse') in ['forest','grass','recreation_ground'] or t.get('natural') in ['wood','scrub','beach','wetland'] else 'boundaries' if t.get('boundary')=='administrative' else None
  if not layer:return
  try:
   # Reject out-of-region objects before constructing their complete polygon.
   inside=False
   for ring in a.outer_rings():
    xs=[n.lon for n in ring];ys=[n.lat for n in ring]
    if xs and max(xs)>=BBOX[0] and min(xs)<=BBOX[2] and max(ys)>=BBOX[1] and min(ys)<=BBOX[3]:inside=True;break
   if not inside:return
   g=shape(json.loads(factory.create_multipolygon(a)));id=('w' if a.from_way() else 'r')+str(a.orig_id())
   if g.intersects(region):
    add(layer,g,t,id)
    if t.get('name') and (t.get('historic') or t.get('tourism') or t.get('railway')=='station' or t.get('amenity') in ['place_of_worship','university'] or t.get('leisure')=='stadium'):add('landmarks',g.representative_point(),{**t,'footprint_id':id},id)
  except Exception as e:errors.append([str(a.id),str(e)])
print('Extracting regional snapshot',flush=True)
Extract().apply_file(str(SOURCE),locations=True,idx='flex_mem')
for layer,features in layers.items():
 (OUT/f'{layer}.geojson').write_text(json.dumps({'type':'FeatureCollection','features':features},separators=(',',':')))
 print(layer,len(features),flush=True)
core=transform(project,region);corridors=[transform(project,shape(f['geometry'])) for f in layers['corridors']]; boundary=unary_union([core]+[g.buffer(2000) for g in corridors]); inverse=Transformer.from_crs(32644,4326,always_xy=True).transform
(OUT/'boundary.geojson').write_text(json.dumps({'type':'FeatureCollection','features':[{'type':'Feature','properties':{'status':'proposed; named corridor coverage incomplete','buffer_m':2000},'geometry':mapping(transform(inverse,boundary))}]}))
with osmium.io.Reader(str(SOURCE)) as reader:header=reader.header();stamp=header.get('osmosis_replication_timestamp')
report={'acquired':'2026-11-15','snapshot':stamp,'source':'https://download.geofabrik.de/asia/india/southern-zone-latest.osm.pbf','license':'ODbL-1.0','sha256':hashlib.file_digest(open(SOURCE,'rb'),'sha256').hexdigest(),'source_bytes':SOURCE.stat().st_size,'bbox':BBOX,'crs':'EPSG:4326','projected_crs':'EPSG:32644','core_area_km2':core.area/1e6,'proposed_master_area_km2':boundary.area/1e6,'master_bbox':list(transform(inverse,boundary).bounds),'named_corridor_carriageway_km':sum(g.length for g in corridors)/1000,'actual_end_to_end_route_distance_km':None,'route_distance_status':'pending route assembly; summed carriageways are not route distance','core_road_length_km':sum(transform(project,shape(f['geometry'])).intersection(core).length for f in layers['roads'])/1000,'features':{k:len(v) for k,v in layers.items()},'errors':errors,'processing_seconds':time.time()-started}
(OUT/'acquisition.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2)[:4000],flush=True)

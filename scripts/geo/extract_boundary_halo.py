"""All-layer source acquisition for an exact projected expansion proposal.
No accepted source or runtime files are modified. Whole intersecting features
retain their source geometry; geographic coverage is recorded separately.
"""
import datetime,hashlib,json,time
from pathlib import Path
import osmium
from shapely.geometry import shape,box,Point,LineString,mapping
from shapely.ops import transform
from pyproj import Transformer
from extract_extension import DRIVE,LAYERS
R=Path(__file__).resolve().parents[2];PROPOSAL=R/'data/chennai/validation/runtime-road-graph/boundary-completion-proposal.json';OUT=R/'data/chennai/expansion/boundary-halo-01/source';PBF=R/'data/chennai/raw/southern-zone.osm.pbf';P=Transformer.from_crs(4326,32644,always_xy=True).transform
read=lambda p:json.loads(p.read_text())
def acquire(proposal_path=PROPOSAL,output=OUT,expected_area_km2=10.358575349935215):
 PROPOSAL=Path(proposal_path);OUT=Path(output)
 assert OUT.resolve().is_relative_to((R/'data/chennai/expansion').resolve()),'Source acquisitions must remain isolated'
 start=time.monotonic();proposal=read(PROPOSAL);catalogue=read(R/'data/chennai/master/runtime-catalogue.json');acquisition=read(R/'data/chennai/master/acquisition.json');region=shape(proposal['additional_geometry']);assert region.is_valid and region.area>0
 if expected_area_km2 is not None:assert abs(region.area/1e6-expected_area_km2)<1e-8
 with PBF.open('rb') as source:digest=hashlib.file_digest(source,'sha256').hexdigest()
 assert digest==catalogue['regional_pbf_sha256']
 baseline=hashlib.sha256((R/'public/world/manifest.json').read_bytes()).hexdigest()
 if proposal.get('baseline_manifest_sha256'):assert baseline==proposal['baseline_manifest_sha256']
 if proposal.get('baseline_catalogue_sha256'):assert hashlib.sha256((R/'data/chennai/master/runtime-catalogue.json').read_bytes()).hexdigest()==proposal['baseline_catalogue_sha256']
 # This deliberately broad filter is only an optimisation. Exact feature selection
 # is performed in projected metres, so curved inverse-projection edges cannot
 # lose a source feature at the envelope boundary.
 a,b,c,d=proposal['additional_bbox_wgs84'];BBOX=[a-.0005,b-.0005,c+.0005,d+.0005]
 layers={k:[] for k in LAYERS};errors=[];invalid=[];factory=osmium.geom.GeoJSONFactory();seen=0;last=time.monotonic()
 def overlaps(coords):
  if not coords:return False
  xs,ys=zip(*coords);return max(xs)>=BBOX[0] and min(xs)<=BBOX[2] and max(ys)>=BBOX[1] and min(ys)<=BBOX[3]
 def add(layer,g,tags,osm_id,nodes=None):
  projected=transform(P,g)
  if projected.is_empty or not projected.intersects(region):return
  if not projected.is_valid:invalid.append({'layer':layer,'id':osm_id})
  properties={**tags,'osm_id':osm_id,'source':'OpenStreetMap'}
  if nodes is not None:properties['nodes']=nodes
  layers[layer].append({'type':'Feature','id':osm_id,'properties':properties,'geometry':mapping(g)})
 objects=osmium.FileProcessor(str(PBF)).with_locations().with_areas().with_filter(osmium.filter.KeyFilter('highway','building','building:part','natural','waterway','railway','landuse','leisure','boundary','historic','tourism','amenity','place'))
 for obj in objects:
  seen+=1;tags=dict(obj.tags)
  try:
   if obj.is_node():
    lon,lat=obj.location.lon,obj.location.lat
    if not (BBOX[0]<=lon<=BBOX[2] and BBOX[1]<=lat<=BBOX[3]):continue
    if tags.get('name') and (tags.get('historic') or tags.get('tourism') or tags.get('railway')=='station' or tags.get('place') or tags.get('amenity') in ['place_of_worship','university']):add('landmarks',Point(lon,lat),tags,f'n{obj.id}')
   elif obj.is_way():
    layer='roads' if tags.get('highway') in DRIVE else 'coastline' if tags.get('natural')=='coastline' else 'waterways' if tags.get('waterway') in ['river','canal','stream','drain'] else 'railways' if tags.get('railway') in ['rail','light_rail','subway'] else None
    if layer:
     coords=[(n.lon,n.lat) for n in obj.nodes]
     if len(coords)>=2 and overlaps(coords):add(layer,LineString(coords),tags,f'w{obj.id}',[n.ref for n in obj.nodes])
   elif obj.is_area():
    selected=[]
    if tags.get('building') and tags['building']!='no':selected.append('buildings')
    if tags.get('building:part') and tags['building:part']!='no':selected.append('building-parts')
    if tags.get('natural')=='water' or tags.get('waterway')=='riverbank' or tags.get('landuse') in ['reservoir','basin']:selected.append('water')
    if tags.get('leisure') in ['park','garden','nature_reserve','pitch'] or tags.get('landuse') in ['forest','grass','recreation_ground'] or tags.get('natural') in ['wood','scrub','beach','wetland']:selected.append('parks')
    if tags.get('boundary')=='administrative':selected.append('boundaries')
    if not selected or not any(overlaps([(n.lon,n.lat) for n in ring]) for ring in obj.outer_rings()):continue
    g=shape(json.loads(factory.create_multipolygon(obj)));osm_id=('w' if obj.from_way() else 'r')+str(obj.orig_id())
    for layer in selected:add(layer,g,tags,osm_id)
    if tags.get('name') and (tags.get('historic') or tags.get('tourism') or tags.get('railway')=='station' or tags.get('amenity') in ['place_of_worship','university'] or tags.get('leisure')=='stadium'):add('landmarks',g.representative_point(),{**tags,'footprint_id':osm_id},osm_id)
  except (RuntimeError,ValueError) as error:errors.append({'id':obj.id,'type':obj.type_str(),'error':str(error)})
  if time.monotonic()-last>45:print('SOURCE SCAN',seen,{k:len(v) for k,v in layers.items()},flush=True);last=time.monotonic()
 OUT.mkdir(parents=True,exist_ok=True);files={}
 for layer,features in layers.items():
  features.sort(key=lambda f:f['id']);assert len(features)==len({f['id'] for f in features})
  path=OUT/(layer+'.geojson');path.write_text(json.dumps({'type':'FeatureCollection','features':features},separators=(',',':')));files[layer]={'features':len(features),'bytes':path.stat().st_size,'sha256':hashlib.sha256(path.read_bytes()).hexdigest()}
 report={'id':proposal['id'],'status':'isolated source acquisition only; no runtime coverage added','acquired_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'snapshot':catalogue['snapshot'],'source_url':acquisition['source'],'source_sha256':digest,'attribution':'© OpenStreetMap contributors','license':'ODbL-1.0','crs':'EPSG:4326','projected_crs':'EPSG:32644','bbox':proposal['additional_bbox_wgs84'],'prefilter_bbox':BBOX,'selection':'Whole source features intersecting the exact EPSG:32644 additional polygon. Prefilter is padded; feature overhang is not rendered coverage.','additional_area_km2':region.area/1e6,'cells':proposal['cells'],'proposal_sha256':hashlib.sha256(PROPOSAL.read_bytes()).hexdigest(),'files':files,'errors':errors,'invalid_geometries':invalid,'processing_seconds':time.monotonic()-start,'baseline_manifest_sha256':baseline}
 (OUT/'selection-projected.geojson').write_text(json.dumps({'type':'Feature','properties':{'crs':'EPSG:32644','status':'acquisition selection, not accepted runtime'},'geometry':proposal['additional_geometry']}));(OUT/'acquisition.json').write_text(json.dumps(report,indent=2));assert hashlib.sha256((R/'public/world/manifest.json').read_bytes()).hexdigest()==baseline
 print(json.dumps(report,indent=2),flush=True);assert not errors,'Acquisition errors require review'
def main():acquire()
if __name__=='__main__':main()

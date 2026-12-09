"""Reference all highway categories/barriers around six islands from pinned PBF."""
import json,hashlib,time,math,os
from pathlib import Path
from datetime import datetime,timezone
import osmium
from shapely.geometry import shape,box,LineString,Point,mapping
from shapely.ops import transform,unary_union
from pyproj import Transformer
R=Path(__file__).resolve().parents[2];V=R/'data/chennai/validation/runtime-road-graph';OUT=R/'data/chennai/references/runtime-road-graph';OUT.mkdir(parents=True,exist_ok=True);PBF=R/'data/chennai/raw/southern-zone.osm.pbf';P=Transformer.from_crs(4326,32644,always_xy=True).transform;I=Transformer.from_crs(32644,4326,always_xy=True).transform
read=lambda p:json.loads(p.read_text())
def main():
 if (R/'data/chennai/validation/boundary-halo-01-integration.json').exists():raise RuntimeError('Historical south-01 audit: replay d1843f6 in isolation; use audit_boundary_halo_graph.py for the installed boundary extension.')
 start=time.monotonic();catalogue=read(R/'data/chennai/master/runtime-catalogue.json')
 with PBF.open('rb') as f:digest=hashlib.file_digest(f,'sha256').hexdigest()
 assert digest==catalogue['regional_pbf_sha256']
 overrides=read(Path(os.environ['GRAPH_REFERENCE_OVERRIDES']))['bounds_by_component'] if os.environ.get('GRAPH_REFERENCE_OVERRIDES') else ({cid:meta['map_bounds'] for cid,meta in read(OUT/'acquisition.json')['windows'].items()} if (OUT/'acquisition.json').exists() else {})
 roads={f['id']:f for f in read(R/'data/chennai/master/roads.geojson')['features']};components=read(V/'new-components.json');windows={};metadata={};records={};nodes={}
 for c in components:
  g=unary_union([transform(P,shape(roads[w]['geometry'])) for w in c['way_ids']]);a,b,x,y=g.bounds;side=max(500,math.ceil((max(x-a,y-b)+300)/100)*100);cx,cy=(a+x)/2,(b+y)/2;bounds=overrides.get(c['id'],[cx-side/2,cy-side/2,cx+side/2,cy+side/2]);side=bounds[2]-bounds[0];assert abs(side-(bounds[3]-bounds[1]))<.001 and side<=5000;ll=transform(I,box(*bounds));bbox=list(ll.bounds);windows[c['id']]=box(*bbox);records[c['id']]=[];nodes[c['id']]=[]
  metadata[c['id']]={'id':c['id'],'source':'Geofabrik southern-zone OSM PBF; all highway categories and tagged access/barrier nodes','snapshot':catalogue['snapshot'],'source_sha256':digest,'acquired':datetime.now(timezone.utc).isoformat(),'bbox':bbox,'source_crs':'EPSG:4326','map_crs':'EPSG:32644','map_bounds':bounds,'map_pixels':768,'map_metres_per_pixel':side/768,'north_up':True,'attribution':'© OpenStreetMap contributors, ODbL-1.0','scope':'Reference window, not authoritative physical route permission. Whole intersecting ways retained, including beyond-window nodes.'}
 regions=list(windows.items());union_bounds=unary_union(list(windows.values())).bounds
 def possible(bounds):return not(bounds[2]<union_bounds[0] or bounds[0]>union_bounds[2] or bounds[3]<union_bounds[1] or bounds[1]>union_bounds[3])
 errors=[]
 for obj in osmium.FileProcessor(str(PBF)).with_locations().with_filter(osmium.filter.KeyFilter('highway','barrier','access','motor_vehicle','vehicle','locked')):
  if obj.is_node():
   x,y=obj.location.lon,obj.location.lat
   if not possible([x,y,x,y]):continue
   point=Point(x,y)
   for cid,window in regions:
    if window.covers(point):nodes[cid].append({'id':int(obj.id),'lon':x,'lat':y,'tags':dict(obj.tags),'version':int(obj.version)})
  elif obj.is_way() and obj.tags.get('highway'):
   try:
    xy=[(n.lon,n.lat) for n in obj.nodes]
    if len(xy)<2:continue
    xs,ys=zip(*xy);bounds=[min(xs),min(ys),max(xs),max(ys)]
    if not possible(bounds):continue
    g=LineString(xy)
    for cid,window in regions:
     if g.intersects(window):records[cid].append({'type':'Feature','id':'w'+str(obj.id),'properties':{**dict(obj.tags),'nodes':[n.ref for n in obj.nodes],'version':int(obj.version)},'geometry':mapping(g)})
   except (RuntimeError,ValueError) as error:errors.append({'way':obj.id,'error':str(error)})
 for cid in windows:
  folder=OUT/cid;folder.mkdir(exist_ok=True);path=folder/'highways.geojson';path.write_text(json.dumps({'type':'FeatureCollection','features':records[cid]},separators=(',',':')));(folder/'tagged-nodes.json').write_text(json.dumps(nodes[cid],indent=2));metadata[cid].update(highway_ways=len(records[cid]),tagged_nodes=len(nodes[cid]),highways_sha256=hashlib.sha256(path.read_bytes()).hexdigest());(folder/'metadata.json').write_text(json.dumps(metadata[cid],indent=2))
 report={'source_snapshot':catalogue['snapshot'],'source_sha256':digest,'windows':metadata,'errors':errors,'processing_seconds':time.monotonic()-start};(OUT/'acquisition.json').write_text(json.dumps(report,indent=2));print(json.dumps({'windows':{cid:{k:m[k] for k in ['highway_ways','tagged_nodes']} for cid,m in metadata.items()},'errors':errors,'processing_seconds':report['processing_seconds']},indent=2));assert not errors
if __name__=='__main__':main()

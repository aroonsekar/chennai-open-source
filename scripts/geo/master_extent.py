"""Full coastal study envelope from actual coastline, not an invented road alignment."""
import osmium,json,time
from pathlib import Path
from shapely.geometry import LineString,box,mapping,shape
from shapely.ops import transform,unary_union
from pyproj import Transformer
root=Path('data/chennai/master');region=box(77.4,8.0,80.4,13.13);pj=Transformer.from_crs(4326,32644,always_xy=True).transform;inv=Transformer.from_crs(32644,4326,always_xy=True).transform
features=[];roads=[];start=time.time()
filt=osmium.filter.TagFilter(('natural','coastline'),*[('highway',h) for h in ['motorway','trunk','primary','secondary','motorway_link','trunk_link','primary_link','secondary_link']])
for o in osmium.FileProcessor('data/chennai/raw/southern-zone.osm.pbf').with_locations().with_filter(filt):
 if not o.is_way():continue
 coords=[(n.lon,n.lat) for n in o.nodes];xs=[p[0] for p in coords];ys=[p[1] for p in coords]
 if not xs or max(xs)<77.4 or min(xs)>80.4 or max(ys)<8 or min(ys)>13.13:continue
 g=LineString(coords)
 if not g.intersects(region):continue
 t=dict(o.tags);f={'type':'Feature','id':f'w{o.id}','properties':{**t,'osm_id':f'w{o.id}'},'geometry':mapping(g)}
 if t.get('natural')=='coastline':features.append(f)
 else:f['properties']['nodes']=[n.ref for n in o.nodes];roads.append(f)
for name,fs in [('master-coastline',features),('master-major-roads',roads)]: (root/f'{name}.geojson').write_text(json.dumps({'type':'FeatureCollection','features':fs},separators=(',',':')))
coast=unary_union([transform(pj,shape(f['geometry']).intersection(region)) for f in features]);core=transform(pj,box(80.18,12.9,80.32,13.12));southern=transform(pj,box(77.4,8,80.4,12.9));envelope=unary_union([core,coast.buffer(15000).intersection(southern)])
(root/'boundary.geojson').write_text(json.dumps({'type':'FeatureCollection','features':[{'type':'Feature','properties':{'status':'full master study envelope; detailed core only','description':'Chennai core plus 15 km around real coastline south to Cape Comorin; not claimed road corridor footprint','buffer_m':15000},'geometry':mapping(transform(inv,envelope))}]}))
r={'source':'same Geofabrik snapshot as acquisition.json','core_area_km2':core.area/1e6,'master_study_area_km2':envelope.area/1e6,'master_study_bbox':list(transform(inv,envelope).bounds),'coastline_length_km':coast.length/1000,'master_coastline_features':len(features),'major_road_features':len(roads),'processing_seconds':time.time()-start,'note':'Coastal study envelope includes offshore area. This is a master processing scope, not an administrative boundary, navigable road route or completed reconstruction. Exact ECR/OMR route assembly remains separate.'};(root/'extent.json').write_text(json.dumps(r,indent=2));print(json.dumps(r,indent=2))

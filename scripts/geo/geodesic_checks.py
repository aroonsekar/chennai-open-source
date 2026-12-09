"""Separate projection distortion and external reference disagreement from mesh quantisation."""
import json
from pathlib import Path
from pyproj import Geod,Transformer
from shapely.geometry import shape
from shapely.ops import transform
R=Path('data/chennai');g=Geod(ellps='WGS84');p=Transformer.from_crs(4326,32644,always_xy=True);routes=[]
for f in json.load(open(R/'master/measured-routes.geojson'))['features']:
 c=f['geometry']['coordinates'];metres=g.line_length([v[0] for v in c],[v[1] for v in c]);projected=f['properties']['measured_connected_segment_km']*1000;routes.append({'name':f['properties']['name'],'geodesic_length_m':metres,'projected_length_m':projected,'difference_m':projected-metres,'relative_difference_percent':(projected/metres-1)*100,'canonical_route_status':'unverified candidate; geodesic calculation does not certify road membership'})
f=next(f for f in json.load(open(R/'master/building-parts.geojson'))['features'] if f['id']=='w211436935');c=shape(f['geometry']).centroid;official=[80+16/60+51/3600,13+2/60+22/3600];_,_,distance=g.inv(c.x,c.y,*official)
report={'route_crosschecks':routes,'lighthouse_reference_check':{'osm_part_id':f['id'],'osm_footprint_centroid':[c.x,c.y],'dgll_ledger_coordinate':official,'displacement_m':distance,'source':'https://www.dgll.nic.in/sites/default/files/2022-12/ch2.pdf','decision':'Retain mapped footprint, do not move to the ledger point. Published coordinate disagrees with the mapped tower; external positional verification remains unresolved. Ledger dimensions/color and OSM height agree, which is separate evidence.'}}
(R/'validation/geodesic-checks.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))

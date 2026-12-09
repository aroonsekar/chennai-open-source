"""Acquire all driveable road classes in the full coastal study envelope plus routing halo."""
import osmium,json,time
from pathlib import Path
from collections import defaultdict,Counter
from shapely.geometry import LineString,shape,mapping
from shapely.ops import transform
from shapely.prepared import prep
from pyproj import Transformer
R=Path('data/chennai/master');O=R/'coastal-roads';O.mkdir(exist_ok=True);P=Transformer.from_crs(4326,32644,always_xy=True);I=Transformer.from_crs(32644,4326,always_xy=True);boundary=shape(json.load(open(R/'boundary.geojson'))['features'][0]['geometry']);halo=transform(I.transform,transform(P.transform,boundary).buffer(5000));prepared=prep(halo);bounds=halo.bounds;classes=['motorway','motorway_link','trunk','trunk_link','primary','primary_link','secondary','secondary_link','tertiary','tertiary_link','residential','unclassified','service','living_street'];bins=defaultdict(list);start=time.time();counts=Counter()
for way in osmium.FileProcessor('data/chennai/raw/southern-zone.osm.pbf').with_locations().with_filter(osmium.filter.TagFilter(*[('highway',h) for h in classes])):
 if not way.is_way():continue
 coords=[(n.lon,n.lat) for n in way.nodes]
 if len(coords)<2:continue
 xs,ys=zip(*coords)
 if max(xs)<bounds[0] or min(xs)>bounds[2] or max(ys)<bounds[1] or min(ys)>bounds[3]:continue
 g=LineString(coords)
 if not prepared.intersects(g):continue
 t=dict(way.tags);id=f'w{way.id}';feature={'type':'Feature','id':id,'properties':{**t,'osm_id':id,'nodes':[n.ref for n in way.nodes],'source':'OpenStreetMap / same Geofabrik snapshot'},'geometry':mapping(g)};band=int(sum(ys)/len(ys));bins[band].append(feature);counts[t['highway']]+=1
files=[]
for band,features in sorted(bins.items()):
 file=O/f'latitude-{band}.geojson';file.write_text(json.dumps({'type':'FeatureCollection','features':features},separators=(',',':')));files.append({'path':file.name,'ways':len(features),'bytes':file.stat().st_size})
report={'source':'checksum-verified regional PBF; same snapshot as acquisition.json','attribution':'© OpenStreetMap contributors, ODbL','scope':'Full coastal study envelope plus 5 km routing halo; retain complete intersecting way geometry. Includes access-restricted roads in data; route selection must filter restrictions.','ways':sum(counts.values()),'classes':dict(counts),'files':files,'processing_seconds':time.time()-start};(O/'index.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2),flush=True)

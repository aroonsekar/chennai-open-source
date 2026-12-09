"""Measure Fort Museum source morphology without inventing facade certainty."""
import hashlib,json,math,xml.etree.ElementTree as ET
from datetime import datetime,timezone
from pathlib import Path
from PIL import Image,ImageDraw,ExifTags
from pyproj import Transformer,Geod
from shapely.geometry import shape,Polygon,box,Point
from shapely.ops import transform
from pipeline_scope import ROOT

P=Transformer.from_crs(4326,32644,always_xy=True)
I=Transformer.from_crs(32644,4326,always_xy=True)
A=ROOT/'data/chennai/references/fort-orientation'
V=ROOT/'data/chennai/validation/fort-orientation';V.mkdir(exist_ok=True)
read=lambda p:json.loads(p.read_text())
source_path=ROOT/'data/chennai/master/buildings.geojson'
features=read(source_path)['features'];source=next(f for f in features if f['id']=='w1089790865')
p=transform(P.transform,shape(source['geometry'])).geoms[0]
xml=ET.parse(ROOT/'data/chennai/references/metadata/fort-museum-current.osm').getroot()
nodes={n.get('id'):P.transform(float(n.get('lon')),float(n.get('lat'))) for n in xml.findall('node')}
way=xml.find("way[@id='1089790865']");current=Polygon([nodes[n.get('ref')] for n in way.findall('nd')])
assert p.normalize().equals_exact(current.normalize(),1e-8)
assert set(p.exterior.coords)==set(current.exterior.coords)
coords=list(p.exterior.coords);a,b=coords[3:5];dx,dy=b[0]-a[0],b[1]-a[1];length=math.hypot(dx,dy);normal=[dy/length,-dx/length]
projection=Polygon(coords[2:6]);assert projection.difference(p).area<1e-8
bearing=math.degrees(math.atan2(normal[0],normal[1]))%360
ll_a,ll_b=I.transform(*a),I.transform(*b);azimuth,_,_=Geod(ellps='WGS84').inv(*ll_a,*ll_b)
exif=Image.open(ROOT/'data/chennai/references/photos/fort-museum-2025.jpg').getexif().get_ifd(34853)
dms=lambda a:float(a[0])+float(a[1])/60+float(a[2])/3600
camera=[dms(exif[4]),dms(exif[2])];camera_xy=P.transform(*camera)
centroid=p.centroid;span=200;bounds=[centroid.x-span/2,centroid.y-span/2,centroid.x+span/2,centroid.y+span/2];region=box(*bounds)
size=900;im=Image.new('RGB',(size,size),'#f2eddf');draw=ImageDraw.Draw(im)
xy=lambda q:((q[0]-bounds[0])/span*size,(bounds[3]-q[1])/span*size)
for f in features:
 g=shape(f['geometry'])
 if not g.intersects(box(*[80.286,13.079,80.289,13.082])):continue
 g=transform(P.transform,g).intersection(region)
 for q in [g] if g.geom_type=='Polygon' else getattr(g,'geoms',[]):
  if q.geom_type=='Polygon' and not q.is_empty:draw.polygon([xy(c) for c in q.exterior.coords],fill='#d3c6b1',outline='#ab9b85')
for f in read(ROOT/'data/chennai/master/roads.geojson')['features']:
 g=shape(f['geometry'])
 if not g.intersects(box(80.286,13.079,80.289,13.082)):continue
 g=transform(P.transform,g).intersection(region)
 for line in [g] if g.geom_type=='LineString' else getattr(g,'geoms',[]):
  if line.geom_type=='LineString' and not line.is_empty:draw.line([xy(c) for c in line.coords],fill='#8a9188',width=2)
draw.polygon([xy(c) for c in p.exterior.coords],fill='#557e77',outline='#214a43')
draw.polygon([xy(c) for c in projection.exterior.coords],fill='#d89b67',outline='#9f633a')
mid=((a[0]+b[0])/2,(a[1]+b[1])/2);end=(mid[0]+normal[0]*24,mid[1]+normal[1]*24);draw.line([xy(mid),xy(end)],fill='#9f633a',width=4)
draw.text(xy((end[0]+2,end[1])),f'{bearing:.2f} deg grid (inferred)',fill='#774727')
draw.rectangle((12,12,885,82),fill='#fff9ec');draw.text((25,24),'FORT MUSEUM / SOURCE FOOTPRINT AND ORIENTATION REVIEW',fill='#214a43');draw.text((25,45),'Orange: mapped projection; arrow: facade hypothesis, NOT verified orientation',fill='#774727');draw.text((25,64),'EPSG:32644 / north up / 200 x 200 metres / source OSM geometry',fill='#214a43')
draw.line([(850,150),(850,105)],fill='#214a43',width=3);draw.polygon([(850,100),(845,110),(855,110)],fill='#214a43');draw.text((844,87),'N',fill='#214a43')
draw.line([(30,850),(255,850)],fill='#214a43',width=4);draw.text((30,860),'50 m | OSM contributors / ODbL',fill='#214a43')
im.save(V/'source-reference.png')
metadata={'sector':'utm44-211-723','source_id':source['id'],'source_snapshot':'2026-11-14T21:20:41Z','source':'Pinned Geofabrik/OpenStreetMap buildings and roads','source_buildings_sha256':hashlib.sha256(source_path.read_bytes()).hexdigest(),'reference_created_utc':datetime.now(timezone.utc).isoformat(),'crs':'EPSG:32644','bounds_utm':bounds,'bbox_wgs84':list(transform(I.transform,region).bounds),'pixels':[size,size],'metres_per_pixel':span/size,'orientation':'north-up','attribution':'© OpenStreetMap contributors, ODbL-1.0','role':'Source-morphology diagnostic. Not a map-to-3D comparison or a georeferenced architectural photograph.'}
(V/'reference.json').write_text(json.dumps(metadata,indent=2))
report={'status':'orientation hypothesis supported by source morphology; independent orientation verification remains unresolved','source_id':source['id'],'current_api_reference_acquired_utc':read(ROOT/'data/chennai/references/metadata/fort-museum-reference.json')['acquired'],'source_footprint_area_m2':p.area,'pinned_to_current_api_boundary_deviation_m':p.hausdorff_distance(current),'source_levels':source['properties']['building:levels'],'mapped_projection_area_m2':projection.area,'mapped_projection_front_length_m':length,'candidate_outward_grid_bearing_deg':bearing,'candidate_outward_geodesic_bearing_deg':(azimuth+90)%360,'independently_verified_orientation_deg':None,'orientation_error_deg':None,'photo_2025_camera_gps':{'lonlat':camera,'distance_to_footprint_centroid_m':Point(camera_xy).distance(centroid),'processing_method':exif[27].decode(errors='replace').strip('\x00'),'direction_present':16 in exif or 17 in exif,'limitations':'CELLID location, no direction or accuracy estimate; not an independent facade-orientation reference.'},'visual_observations':['Three levels, cream facade, blue windows/awnings, central red tiled veranda roof and ground columns visible in retained 2024/2025 photos.','The mapped projection lies on the eastern long side and is consistent with a central veranda, supporting an east-facing hypothesis.','No photo has been falsely aligned to map scale; no new landmark geometry is accepted.'],'reference_findings':{'reference-1.jpg':'Interior, useful for identifying the Exchange building but not exterior orientation.','reference-2.jpg':'2024 facade by Pinakpani; unscaled, no independent directional evidence.','reference-3.jpg':'Same author/session as reference-2; not independent corroboration.','reference-4.jpg':'Same author/session as reference-2; not independent corroboration.','reference-5.jpg':'ASI protection notice; does not provide building orientation.'},'official_reference_attempts':[{'url':'https://asichennai.gov.in/','result':'HTTP 503'},{'url':'https://asi.nic.in/pages/Museums/Chennai','result':'HTTP 500'},{'url':'https://asichennai.gov.in/downloads/list-of-colonial-buildings.pdf','result':'HTTP 503'},{'url':'https://web.archive.org/web/20200920115911/http://asichennai.gov.in/downloads/list-of-colonial-buildings.pdf','embedded_url':'https://web.archive.org/web/20200920115911if_/http://asichennai.gov.in/downloads/list-of-colonial-buildings.pdf','result':'Archived one-page PDF inspected; listing gives monument names/locations, not a scaled site plan or Museum facade orientation.','sha256':'af1a088c954b86fba289e72afd33f3f50f4879c73b432ee49ae08e6373c986fb','redistributed':False}],'next':'Keep Museum facade orientation unresolved; use a dated directional/site-plan reference before accepting detail. Fort St George St Marys Church has a separate detailed OSM footprint and can be investigated independently.'}
(V/'metrics.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))

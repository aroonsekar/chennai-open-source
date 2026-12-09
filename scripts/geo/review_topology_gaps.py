"""Reconcile three saved source topology questions; never alter source geometry.
The API node/ways responses are global parent lists, not bbox-limited searches.
"""
import json,math,html,datetime,xml.etree.ElementTree as ET,hashlib,shutil
from pathlib import Path
from shapely.geometry import Point,LineString,Polygon,box
from shapely import transform
from pyproj import Transformer
from PIL import Image,ImageDraw,ImageFont
R=Path(__file__).resolve().parents[2];REF=R/'data/chennai/references/topology-review';V=R/'data/chennai/validation/topology-review';V.mkdir(exist_ok=True);O=R/'public/world/topology-review';O.mkdir(exist_ok=True)
P=Transformer.from_crs(4326,32644,always_xy=True);I=Transformer.from_crs(32644,4326,always_xy=True)
source={f['id']:f for f in json.load(open(R/'data/chennai/master/roads.geojson'))['features']};components=json.load(open(R/'data/chennai/validation/road-components.json'));main_ids=set(components[0]['way_ids'])
def tags(e):return {t.get('k'):t.get('v') for t in e.findall('tag')}
def ids(e):return [int(n.get('ref')) for n in e.findall('nd')]
def root(name):return ET.parse(REF/(name+'.osm')).getroot()
def before(elements,cutoff):
 versions=[e for e in elements if e.get('timestamp')<cutoff]
 if not versions:raise ValueError('No source version before cutoff')
 selected=max(versions,key=lambda e:int(e.get('version')))
 if selected.get('visible')=='false':raise ValueError('Deleted object at historical cutoff')
 return selected
cutoff='2024-05-21T11:02:52Z';old=before(root('island-way-history').findall('way'),cutoff);old_nodes=[];old_coordinates=[]
for n in ids(old):
 e=before(root(f'island-node-{n}-history').findall('node'),cutoff);old_nodes.append({'id':n,'version':int(e.get('version')),'timestamp':e.get('timestamp')});old_coordinates.append((float(e.get('lon')),float(e.get('lat'))))
old_connector=before(root('island-connector-history').findall('way'),cutoff);old_shared=sorted(set(ids(old))&set(ids(old_connector)));assert old_shared==[1281883006]
current_island=source['w112869300'];current_connector=source['w218191035'];assert 'w218191035' in main_ids
new_shared=sorted(set(current_island['properties']['nodes'])&set(current_connector['properties']['nodes']));assert not new_shared
old_geometry=LineString([P.transform(*ll) for ll in old_coordinates]);current_geometry=transform(LineString(current_island['geometry']['coordinates']),P.transform,interleaved=False);connector_geometry=transform(LineString(current_connector['geometry']['coordinates']),P.transform,interleaved=False)
change=root('island-edit-changeset').find('changeset');history={'cutoff_exclusive_utc':cutoff,'method':'Latest way and each referenced node version strictly before the detaching edit, not current node coordinates substituted into old topology. Surrounding review map is current source, not a complete historical city map.','old_way_version':int(old.get('version')),'old_connector_version':int(old_connector.get('version')),'historical_nodes':old_nodes,'old_coordinates_wgs84':old_coordinates,'old_shared_nodes':old_shared,'current_shared_nodes':new_shared,'former_endpoint':1281883006,'replacement_endpoint':11922005619,'old_length_m':old_geometry.length,'current_length_m':current_geometry.length,'current_distance_to_connector_m':current_geometry.distance(connector_geometry),'changeset':change.get('id'),'changeset_tags':tags(change),'finding':'The 2024 source edit detached a former shared endpoint. The edit cites imagery/task review, but gives no specific closure rationale. This explains the source graph island; current real-world access remains unresolved. Do not restore the historical edge automatically.'}
old_point=old_geometry.coords[-1];new_node_index=current_connector['properties']['nodes'].index(1281883006);new_point=P.transform(*current_connector['geometry']['coordinates'][new_node_index]);history['former_shared_node_displacement_m']=Point(old_point).distance(Point(new_point));history['current_endpoint_parent_way_ids']={label:['w'+w.get('id') for w in root(file).findall('way')] for label,file in [('north','island-north-parents'),('south','island-south-parents')]}
# Render one consistent north-up 140 m source-reference window per case.
font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',12)
rows=[]
for name,id,end,window,parent_file,title in [
 ('island','w112869300',11922005619,R/'data/chennai/references/road-islands/component-14.osm','island-south-parents','Residential island · P.P. Garden'),
 ('central-tunnel','w1188874040',11039309361,REF/'central-tunnel-window.osm','central-tunnel-end-parents','Central service tunnel'),
 ('private-tunnel','w1189337853',11043690823,REF/'private-tunnel-window.osm','private-tunnel-end-parents','Private campus service tunnel')]:
 f=source[id];r=ET.parse(window).getroot();nodes={int(n.get('id')):(float(n.get('lon')),float(n.get('lat'))) for n in r.findall('node')};ways={int(w.get('id')):w for w in r.findall('way')};w=ways[int(id[1:])];ns=ids(w);ll=[nodes[n] for n in ns]
 assert ns==f['properties']['nodes'];assert ll==[tuple(c) for c in f['geometry']['coordinates']]
 parentways=root(parent_file).findall('way');parents=[{'id':'w'+p.get('id'),'version':int(p.get('version')),'tags':tags(p)} for p in parentways];assert len(parents)==1 and parents[0]['id']==id
 line=LineString([P.transform(*c) for c in ll]);pt=Point(P.transform(*nodes[end]));cx,cy=line.centroid.coords[0];bounds=[cx-70,cy-70,cx+70,cy+70];view=box(*bounds);scale=768/140
 def pixel(x,y):return ((x-bounds[0])*scale,(bounds[3]-y)*scale)
 im=Image.new('RGB',(768,768),'#f3eedf');draw=ImageDraw.Draw(im);context=[];road_features=[]
 for key,item in ways.items():
  refs=ids(item);t=tags(item)
  if len(refs)<2 or not all(n in nodes for n in refs):continue
  coords=[P.transform(*nodes[n]) for n in refs];g=LineString(coords)
  if len(refs)>3 and refs[0]==refs[-1]:
   poly=Polygon(coords)
   if poly.is_valid and (t.get('building') or t.get('leisure') or t.get('landuse') or t.get('area')=='yes'):
    d=poly.distance(pt)
    if d<15 and (t.get('building') or t.get('leisure') or t.get('landuse') or t.get('highway')):context.append({'id':'w'+str(key),'distance_to_end_m':d,'contains_end':poly.covers(pt),'tags':t})
    if poly.intersects(view):
     color='#d7c3ae' if t.get('building') else '#c7d4af' if t.get('leisure') in ['garden','park'] else '#e4ddc8'
     if t.get('building') or t.get('leisure') in ['garden','park'] or t.get('highway')=='pedestrian':draw.polygon([pixel(*c) for c in coords],fill=color)
  if t.get('highway') and g.intersects(view):road_features.append((g,t,key))
 for g,t,key in road_features:
  walking=t['highway'] in ['footway','path','steps','pedestrian','cycleway'];color='#b6afa0' if walking else '#84958d';width=2 if walking else 5
  draw.line([pixel(*c) for c in g.coords],fill=color,width=width)
 if name=='island':
  # Dotted historical island geometry is reference evidence, not a current road.
  for d in range(0,math.ceil(old_geometry.length),2):
   a=old_geometry.interpolate(d);b=old_geometry.interpolate(min(d+1,old_geometry.length));draw.line([pixel(a.x,a.y),pixel(b.x,b.y)],fill='#9956a0',width=4)
 draw.line([pixel(*c) for c in line.coords],fill='#b95038',width=7)
 if name=='island':
  hx,hy=pixel(*old_point);draw.ellipse((hx-5,hy-5,hx+5,hy+5),fill='#9956a0');draw.text((hx-105,hy+8),'pre-edit junction',fill='#723d78',font=font)

 px,py=pixel(pt.x,pt.y);draw.ellipse((px-7,py-7,px+7,py+7),fill='#f9d07f',outline='#723c2e',width=2)
 for label,point in [('end',pt)]:draw.text((pixel(point.x,point.y)[0]+10,pixel(point.x,point.y)[1]-8),label,fill='#413b33',font=font)
 draw.rectangle((14,14,754,43),fill='#fff8e9');draw.text((22,20),title+' · north ↑',font=font,fill='#31594d');draw.line((30,735,30+20*scale,735),fill='#31594d',width=3);draw.text((30,744),'20 m',font=font,fill='#31594d');im.save(V/(name+'.png'))
 if name=='island':finding=history['finding']
 else:finding='Current global node-parent response contains only the tunnel itself. The same complete endpoint exists in the pinned source: not an extraction-boundary truncation. A legitimate underground terminal versus an unmapped continuation cannot be decided from this topology. Keep the source and its access restriction; do not invent an exterior ramp.'
 row={'id':id,'name':name,'title':title,'endpoint_node':end,'endpoint_lonlat':nodes[end],'source_nodes_and_coordinates_match_current':True,'current_endpoint_parents':parents,'source_length_m':line.length,'source_reference_context':sorted(context,key=lambda c:c['distance_to_end_m']),'render_bounds_utm':bounds,'crs':'EPSG:32644','orientation':'north-up','image_size':[768,768],'metres_per_pixel':140/768,'sector':f'utm44-{int(cx//2000)}-{int(cy//2000)}','source_geometry_modified':False,'source_reference_url':json.load(open(window.with_suffix('.json')))['source'],'endpoint_parent_url':json.load(open(REF/(parent_file+'.json')))['source'],'finding':finding};rows.append(row);shutil.copyfile(V/(name+'.png'),O/(name+'.png'))
report={'date':datetime.datetime.now(datetime.timezone.utc).isoformat(),'attribution':'© OpenStreetMap contributors, ODbL','status':'Source audit complete; physical access/continuations unresolved. No geography changed.','island_history':history,'cases':rows,'limits':'Source-reference maps only, not reconstructed-world comparisons or a current operational-access survey. Historical island overlay uses historical node versions; surrounding map is current OSM. Road widths in these diagrams are categorical strokes, not measured metres.'};(V/'report.json').write_text(json.dumps(report,indent=2));shutil.copyfile(V/'report.json',O/'report.json')
for row in rows:
 metadata={'source':row['source_reference_url'],'endpoint_parent_source':row['endpoint_parent_url'],'snapshot_source':'Pinned Geofabrik 2026-11-14T21:20:41Z','created':report['date'],'attribution':report['attribution'],**{k:row[k] for k in ['id','sector','render_bounds_utm','crs','orientation','image_size','metres_per_pixel']}};(V/(row['name']+'-reference.json')).write_text(json.dumps(metadata,indent=2));shutil.copyfile(V/(row['name']+'-reference.json'),O/(row['name']+'-reference.json'))
(O/'index.html').write_text('<!doctype html><meta charset="utf-8"><link rel="icon" href="data:,"><meta name="viewport" content="width=device-width"><title>Chennai topology source review</title><style>body{font:16px system-ui;background:#f3eedf;color:#31594d;margin:24px auto;padding:0 20px;max-width:1050px}img{width:100%;max-width:768px}article{margin:32px 0}a{color:inherit}</style><h1>Three unresolved connections · source review</h1><p>These are source-reference diagrams, not 3D accuracy comparisons. Every view is north-up, 140 m square. Red: investigated way; yellow: endpoint; green/grey: current mapped network; purple dashes: pre-edit island geometry only. No historic connection has been restored in the world.</p>'+''.join('<article><h2>'+html.escape(r['title'])+'</h2><img src="'+r['name']+'.png" alt="Source topology reference"><p>'+html.escape(r['finding'])+'</p><a href="'+r['name']+'-reference.json">Geographic bounds and source metadata</a></article>' for r in rows)+'<p><a href="report.json">Measured topology and history report</a> · <a href="/world.html">Explore Chennai</a></p><p>© OpenStreetMap contributors · ODbL. Source topology alone does not prove current physical or permitted vehicle access.</p>')
print(json.dumps({'old_shared_node':old_shared,'current_gap_m':history['current_distance_to_connector_m'],'cases':[(r['id'],r['source_length_m'],r['sector']) for r in rows]},indent=2))

for metadata_file in REF.glob('*.json'):
 metadata=json.load(open(metadata_file));name=metadata_file.stem;case=next(r for r in rows if r['name']==('island' if name.startswith('island') else 'central-tunnel' if name.startswith('central') else 'private-tunnel'))
 bounds=case['render_bounds_utm'];corners=[I.transform(x,y) for x in [bounds[0],bounds[2]] for y in [bounds[1],bounds[3]]]
 metadata.update({'review_bbox_wgs84':[min(c[0] for c in corners),min(c[1] for c in corners),max(c[0] for c in corners),max(c[1] for c in corners)],'sector':case['sector'],'scale':'Vector source; corresponding review render 140 m / 768 pixels','crs':'EPSG:4326 for OSM coordinates; node references for topology-only responses','sha256':hashlib.sha256(metadata_file.with_suffix('.osm').read_bytes()).hexdigest()})
 if 'bbox=' in metadata['source']:metadata['query_bbox_wgs84']=[float(v) for v in metadata['source'].split('bbox=')[1].split(',')]
 metadata_file.write_text(json.dumps(metadata,indent=2))

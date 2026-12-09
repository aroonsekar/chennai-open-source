"""Project, clean, measure, partition. All mesh surfaces derive from real OSM features."""
import json,math,time,hashlib,re,sys
from pathlib import Path
from collections import defaultdict,Counter
from shapely.geometry import shape,mapping,box,LineString,Point,Polygon
from shapely.ops import transform,unary_union,polygonize
from shapely import make_valid, union_all
from pyproj import Transformer
from PIL import Image,ImageDraw
from parameters import building_height,building_clearance,length
from elevation import nominal_height
from pipeline_scope import settings
from sector_edges import cell_coverage
from coastline import sea_from_coastline
ROOT=Path(__file__).resolve().parents[2];CONFIG=settings();MASTER=CONFIG['source'];OUT=CONFIG['output'];OUT.mkdir(parents=True,exist_ok=True);VAL=CONFIG['validation'];VAL.mkdir(parents=True,exist_ok=True)
P=Transformer.from_crs(4326,32644,always_xy=True);I=Transformer.from_crs(32644,4326,always_xy=True);project=P.transform; SIZE=2000;started=time.time();layers={};repairs=[]
for layer in ['roads','buildings','water','waterways','coastline','railways','parks','landmarks']:
 layers[layer]=[]
 for f in json.loads((MASTER/f'{layer}.geojson').read_text())['features']:
  g=transform(project,shape(f['geometry']))
  if not g.is_valid:repairs.append(f['id']);g=make_valid(g)
  layers[layer].append((g,f['properties']))
core=CONFIG['scope']; bounds=core.bounds
# Reconstruct sea only using source coastline, closed by acquisition envelope.
sea=sea_from_coastline([g for g,p in layers['coastline']],core)
# No guessed straight shoreline if polygonisation failed.
for i,g in enumerate(sea):layers['water'].append((g,{'osm_id':f'sea-{i}','name':'Bay of Bengal','derived':'polygonized source coastline and acquisition boundary'}))
widths={'motorway':16,'trunk':14,'primary':12,'secondary':10,'tertiary':8,'residential':6,'unclassified':6,'service':4,'living_street':5}
def number(v,default):
 try:return float(re.findall(r'[-+]?\d*\.?\d+',str(v))[0])
 except:return default
def road_width(p):
 if p.get('width'):return max(2,min(40,length(p['width'],6))),'tag'
 if p.get('lanes'):return max(3,min(40,number(p['lanes'],2)*3.2)),'lanes-inferred'
 return widths.get(p.get('highway','').replace('_link',''),6),'class-inferred'
def polygons(g):
 if g.geom_type=='Polygon':return [g]
 if hasattr(g,'geoms'):return [p for c in g.geoms for p in polygons(c)]
 return []
def rings(g,ox,oy):return [[[round(x-ox,3),round(oy-y,3)] for x,y in r.coords] for r in [g.exterior,*g.interiors]]
# Graph respects OSM shared node IDs; geometric crossings alone do not invent junctions.
parent={};degree=Counter();edge_count=0
node_xy={}
def find(a):
 parent.setdefault(a,a)
 while parent[a]!=a:parent[a]=parent[parent[a]];a=parent[a]
 return a
def union(a,b):parent[find(a)]=find(b)
for g,p in layers['roads']:
 nodes=p.get('nodes',[])
 for n,c in zip(nodes,g.coords):node_xy[n]=c
 for a,b in zip(nodes,nodes[1:]):union(a,b);degree[a]+=1;degree[b]+=1;edge_count+=1
comps=Counter(find(n) for n in parent)
road_surfaces=[]
road_elevations={}
for g,p in layers['roads']:
 w,why=road_width(p);level=number(p.get('layer',0),0);height=nominal_height(p)
 road_elevations[p['osm_id']]=height
 road_surfaces.append((g.buffer(w/2,cap_style=1,join_style=1,quad_segs=3),{**p,'width_m':w,'width_source':why,'elevation_m':height}))
# Index geometries to partition features efficiently.
from shapely.strtree import STRtree
indexed={k:(STRtree([g for g,p in v]),v) for k,v in {**layers,'road_surfaces':road_surfaces}.items()}
def query(k,tile):
 tree,items=indexed[k]
 return [items[int(i)] for i in tree.query(tile,predicate='intersects')]
manifest={'version':1,'crs':'EPSG:32644','scale_m_per_unit':1,'sector_size_m':SIZE,'source_attribution':'© OpenStreetMap contributors · ODbL','sectors':[],'landmarks':[],'core_bbox':CONFIG['bbox'],'master_status':'regional source acquired; named corridor boundary proposed; detailed generation limited to core','default':[80.275,13.074]}
if CONFIG['candidate']:
 manifest['master_status']='ISOLATED CANDIDATE: nominal vertical layers; not accepted or promoted'
 manifest['candidate_id']=CONFIG['id']
# Exact projection control points support an independent browser projection check.
manifest['projection_controls']=[{'lon':lon,'lat':lat,'xy':P.transform(lon,lat)} for lon,lat in [(80.275,13.082),(80.282,13.052),(80.27,13.034),(80.225,13.008)]]
for g,p in layers['landmarks']:
 manifest['landmarks'].append({'id':p['osm_id'],'name':p.get('name:en',p.get('name','Unnamed')),'xy':[g.x,g.y],'lonlat':I.transform(g.x,g.y),'footprint_id':p.get('footprint_id'),'tags':p,'model_status':'source location; architectural model pending'})
reports=[]
only=set(sys.argv[2:]) if len(sys.argv)>1 and sys.argv[1]=='--only' else None
previous={s['id']:s for s in json.loads((OUT/'manifest.json').read_text())['sectors']} if only else {}
for ix in range(math.floor(bounds[0]/SIZE),math.floor(bounds[2]/SIZE)+1):
 for iy in range(math.floor(bounds[1]/SIZE),math.floor(bounds[3]/SIZE)+1):
  ox=ix*SIZE;oy=(iy+1)*SIZE;tile=box(ox,oy-SIZE,ox+SIZE,oy);clipped=cell_coverage(core,[ox,oy-SIZE,ox+SIZE,oy])
  if clipped.is_empty:continue
  id=f'utm44-{ix}-{iy}'
  if CONFIG['selected'] is not None and id not in CONFIG['selected']:continue
  if only is not None and id not in only:
   manifest['sectors'].append(previous[id]);reports.append(json.loads((VAL/id/'metrics.json').read_text()));continue
  data={'id':id,'origin':[ox,oy],'bounds':[ox,oy-SIZE,ox+SIZE,oy],'surfaces':[],'buildings':[],'lines':[],'trees':[],'coverage':[rings(g,ox,oy) for g in polygons(clipped)]};r={'id':id,'status':'generated; browser validation pending','source_buildings':0,'represented_buildings':0,'footprint_area_source_m2':0,'footprint_area_generated_m2':0,'max_footprint_hausdorff_m':0,'height_tag':0,'height_inferred':0,'road_length_m':0,'missing_road_length_m':0,'width_sources':Counter(),'building_road_overlap_count':0,'building_water_overlap_count':0,'water_polygons':0}
  for k,color in [('water','#83b9bd'),('parks','#a7bd83')]:
   for g,p in query(k,clipped):
    for poly in polygons(g.intersection(clipped)):
     if poly.area<.05:continue
     data['surfaces'].append({'kind':k,'rings':rings(poly,ox,oy),'id':p['osm_id'],'color':'#e5d2a5' if p.get('natural')=='beach' else color,'height':-.1 if k=='water' else .02})
     if k=='water':r['water_polygons']+=1
  road_groups=defaultdict(list)
  for g,p in query('road_surfaces',clipped):road_groups[p['elevation_m']].append(g.intersection(clipped));r['width_sources'][p['width_source']]+=1
  road_union=unary_union(road_groups.get(0,[]));water_union=unary_union([g.intersection(clipped) for g,p in query('water',clipped)])
  merged_roads={h:unary_union(gs) for h,gs in road_groups.items()}
  road_coverage={h:g.buffer(.01) for h,g in merged_roads.items()}
  for h,merged in merged_roads.items():
   for poly in polygons(merged):
    data['surfaces'].append({'kind':'roads','rings':rings(poly,ox,oy),'height':h+.12,'color':'#858b85' if h>=0 else '#b4b6a5'})
  for g,p in query('roads',clipped):
   c=g.intersection(clipped);r['road_length_m']+=c.length
   relevant=road_coverage.get(road_elevations[p['osm_id']],Polygon());r['missing_road_length_m']+=c.difference(relevant).length
  for g,p in query('buildings',clipped):
   c=g.intersection(clipped);polys=polygons(c)
   if not polys:continue
   r['source_buildings']+=1
   height,height_source=building_height(p)
   tagged=height_source!='type-inferred'
   r['height_tag' if tagged else 'height_inferred']+=1
   if any(c.intersection(rg).area>1 for rg,rp in query('road_surfaces',c) if rp['elevation_m']==0):r['building_road_overlap_count']+=1
   if c.intersection(water_union).area>1:r['building_water_overlap_count']+=1
   rebuilt=[]
   for poly in polys:
    rr=rings(poly,ox,oy);data['buildings'].append({'id':p['osm_id'],'rings':rr,'height':height,'height_source':height_source,**building_clearance(p,height),'type':p.get('building'),'name':p.get('name'),'color_index':int(hashlib.md5(p['osm_id'].encode()).hexdigest()[:4],16)%6})
    rebuilt.append(Polygon([(ox+x,oy-z) for x,z in rr[0]], [[(ox+x,oy-z) for x,z in ring] for ring in rr[1:]]))
   rebuilt_geometry=unary_union(rebuilt);r['represented_buildings']+=1;r['footprint_area_source_m2']+=c.area;r['footprint_area_generated_m2']+=rebuilt_geometry.area;r['max_footprint_hausdorff_m']=max(r['max_footprint_hausdorff_m'],c.hausdorff_distance(rebuilt_geometry))
  for k in ['roads','railways','waterways','coastline']:
   for g,p in query(k,clipped):
    c=g.intersection(clipped);parts=[c] if c.geom_type=='LineString' else list(getattr(c,'geoms',[]))
    for line in parts:
     if line.geom_type!='LineString':continue
     data['lines'].append({'kind':k,'id':p['osm_id'],'name':p.get('name'),'points':[[round(a-ox,3),round(oy-b,3)] for a,b in line.coords],'tags':{key:p[key] for key in ['highway','oneway','lanes','width','bridge','tunnel','layer','surface','access'] if key in p}})
  # Vegetation is explicitly decorative, deterministically sampled ONLY in mapped green areas.
  for g,p in query('parks',clipped):
   if p.get('natural')=='beach' or p.get('leisure')=='pitch':continue
   for xx in range(math.ceil(g.bounds[0]/55)*55,int(g.bounds[2]),55):
    for yy in range(math.ceil(g.bounds[1]/55)*55,int(g.bounds[3]),55):
     pt=Point(xx,yy)
     if clipped.contains(pt) and g.contains(pt) and not road_union.buffer(5).contains(pt) and not water_union.contains(pt) and not any(bg.contains(pt) for bg,bp in query('buildings',pt)):
      data['trees'].append([xx-ox,oy-yy])
  raw=json.dumps(data,separators=(',',':'));(OUT/f'{id}.json').write_text(raw)
  descriptor={'id':id,'origin':[ox,oy],'bounds':data['bounds'],'bbox':[*I.transform(ox,oy-SIZE),*I.transform(ox+SIZE,oy)],'bytes':len(raw),'buildings':len(data['buildings']),'status':'generated','area_km2':clipped.area/1e6};manifest['sectors'].append(descriptor);reports.append(r)
  # Reference image uses projected source polygons, not the mesh data.
  folder=VAL/id;folder.mkdir(exist_ok=True);im=Image.new('RGB',(768,768),'#e8e1cb');draw=ImageDraw.Draw(im)
  def draw_poly(g,col):
   for poly in polygons(g.intersection(clipped)):
    draw.polygon([((a-ox)/SIZE*768,(oy-b)/SIZE*768) for a,b in poly.exterior.coords],fill=col)
    for hole in poly.interiors:draw.polygon([((a-ox)/SIZE*768,(oy-b)/SIZE*768) for a,b in hole.coords],fill='#e8e1cb')
  for k,col in [('water','#83b9bd'),('parks','#a7bd83'),('road_surfaces','#858b85'),('buildings','#c99e83')]:
   for g,p in query(k,clipped):draw_poly(g,col)
  im.save(folder/'reference.png');(folder/'metrics.json').write_text(json.dumps(r,indent=2));(folder/'reference.json').write_text(json.dumps({'source':'OpenStreetMap via Geofabrik','acquired':CONFIG.get('acquired') or '2026-11-15','sector':id,'crs':'EPSG:32644','bounds':data['bounds'],'orientation':'north-up','metres_per_pixel':SIZE/768,'attribution':'© OpenStreetMap contributors, ODbL'},indent=2))
  print(id,len(data['buildings']),len(raw),flush=True)
if CONFIG['candidate']:
 initial=max(manifest['sectors'],key=lambda s:s['buildings']);point=box(*initial['bounds']).intersection(core).representative_point();manifest['default']=list(I.transform(point.x,point.y))
(OUT/'manifest.json').write_text(json.dumps(manifest,separators=(',',':')))
summary={'core_area_km2':core.area/1e6,'generated_scope_area_km2':sum(s['area_km2'] for s in manifest['sectors']),'sectors':len(reports),'road_source_length_m':sum(r['road_length_m'] for r in reports),'road_missing_length_m':sum(r['missing_road_length_m'] for r in reports),'max_building_coordinate_deviation_m':max(r['max_footprint_hausdorff_m'] for r in reports),'source_road_graph':{'nodes':len(parent),'edges':edge_count,'components':len(comps),'largest_component_nodes':max(comps.values()),'degree_one_nodes':sum(v==1 for v in degree.values()),'note':'includes boundary-clipped/local access islands; components are not automatically errors'},'geometry_repairs':repairs,'coast_sea_polygons':len(sea),'generated_bytes':sum(s['bytes'] for s in manifest['sectors']),'processing_seconds':time.time()-started,'per_sector':reports}
(VAL/'summary.json').write_text(json.dumps(summary,indent=2));print(json.dumps({k:v for k,v in summary.items() if k!='per_sector'},indent=2),flush=True)

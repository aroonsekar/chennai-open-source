"""Road-only metadata sidecars. Does not mutate accepted road geometry or source tags."""
from pathlib import Path
import json,math,sys,hashlib,collections,time
import osmium
from pyproj import Transformer
from shapely.geometry import LineString,Point
from shapely.strtree import STRtree
ROOT=Path(__file__).resolve().parents[2]; OUT=ROOT/'public/world/road-details'; OUT.mkdir(parents=True,exist_ok=True)
(ROOT/'data/chennai/roads').mkdir(parents=True,exist_ok=True)
project=Transformer.from_crs(4326,32644,always_xy=True).transform
roads=json.loads((ROOT/'data/chennai/master/roads.geojson').read_text())['features']
source={f['id']:f for f in roads};adj=collections.defaultdict(set);nodewidth=collections.defaultdict(float);coords={}
W={'motorway':16,'trunk':14,'primary':12,'secondary':10,'tertiary':8,'residential':6,'unclassified':6,'service':4,'living_street':5}
sys.path.insert(0,str(ROOT/'scripts/geo'))
from parameters import length,number
def width(t):
 if t.get('width'):return max(2,min(40,length(t['width'],6)))
 if t.get('lanes'):return max(3,min(40,number(t['lanes'],2)*3.2))
 return W.get(t.get('highway','').replace('_link',''),6)
for f in roads:
 t=f['properties'];ns=t.get('nodes',[]);xy=[project(*p)for p in f['geometry']['coordinates']];f['_line']=LineString(xy)
 for n,p in zip(ns,xy):coords[n]=p;nodewidth[n]=max(nodewidth[n],width(t)/2)
 for a,b in zip(ns,ns[1:]):adj[a].add(b);adj[b].add(a)
junctions=[(coords[n],max(3,nodewidth[n]+2),n)for n,links in adj.items()if len(links)>2 and n in coords]
jgeom=[Point(x[0])for x in junctions];jt=STRtree(jgeom)
features=[]
class Nodes(osmium.SimpleHandler):
 def node(self,n):
  if not (80.13<n.location.lon<80.33 and 12.63<n.location.lat<13.13):return
  t=dict(n.tags)
  if t.get('highway')in ['traffic_signals','crossing']:
   features.append({'id':'n'+str(n.id),'kind':t['highway'],'xy':project(n.location.lon,n.location.lat),'tags':t})
Nodes().apply_file(str(ROOT/'data/chennai/raw/southern-zone.osm.pbf'),locations=False)
ft=STRtree([Point(f['xy'])for f in features]);manifest=json.loads((ROOT/'public/world/manifest.json').read_text());counts=collections.Counter();catalogue=[]
for si,s in enumerate(manifest['sectors']):
 d=json.loads((ROOT/'public/world'/f"{s['id']}.json").read_text());ox,oy=d['origin'];rows=[]
 for index,l in enumerate(d['lines']):
  if l['kind']!='roads' or len(l['points'])<2:continue
  f=source.get(l['id']);t=f['properties']if f else l['tags'];line=LineString([(ox+p[0],oy-p[1])for p in l['points']]);start=f['_line'].project(Point(line.coords[0]))if f else 0
  js=[[round(junctions[int(i)][0][0]-ox,3),round(oy-junctions[int(i)][0][1],3),round(junctions[int(i)][1],2)]for i in jt.query(line.buffer(width(t)+4))]
  fs=[]
  for i in ft.query(line.buffer(width(t)/2+2)):
   feat=features[int(i)];p=Point(feat['xy']);distance=line.distance(p)
   if distance>width(t)/2+2:continue
   fs.append({**feat,'xy':[round(feat['xy'][0]-ox,3),round(oy-feat['xy'][1],3)],'station':round(line.project(p),3),'distance':round(distance,3)})
  row={'line':index,'width':width(t),'widthSource':'tag'if t.get('width')else 'lanes'in t and 'lanes' or 'class-inference','phase':round(start,3),'junctions':js,'features':fs,'markings':t.get('lane_markings','unknown'),'sidewalk':t.get('sidewalk','unknown')}
  rows.append(row);counts['road_fragments']+=1;counts['source_'+row['widthSource']]+=1
 payload={'version':1,'id':s['id'],'roads':rows};raw=json.dumps(payload,separators=(',',':')).encode();(OUT/f"{s['id']}.json").write_bytes(raw);catalogue.append({'id':s['id'],'bytes':len(raw),'roads':len(rows)})
 if si%40==0:print(si,s['id'],flush=True)
report={'source':'Existing Geofabrik southern-zone OSM snapshot; source road tags from retained master GeoJSON','attribution':'© OpenStreetMap contributors, ODbL-1.0','generated':'2026-11-16','sectors':catalogue,'counts':dict(counts),'mapped_node_counts':dict(collections.Counter(f['kind']for f in features)),'junctions':len(junctions),'source_geometry_changed':False,'note':'Metadata for runtime decoration. Crossing/signal nodes are sourced; lane/edge paint, street wear and median treatment are stylized inference. Width tag/lanes/class provenance retained. Rendering applies footprint and grade checks.'}
(OUT/'manifest.json').write_text(json.dumps(report,separators=(',',':')));(ROOT/'data/chennai/roads/catalogue-report.json').write_text(json.dumps(report,indent=2));(ROOT/'data/chennai/roads/mapped-nodes.json').write_text(json.dumps(features,indent=2));print(json.dumps({k:v for k,v in report.items()if k!='sectors'},indent=2))

"""EXPERIMENT: nearest-line elevation on union meshes fails triangle-slope validation.
Outputs are isolated from the playable world. See experimental-elevation-mesh-failure.json.
Do not promote without fixing triangulation and rerunning actual mesh checks.
"""
import json,time,math
from pathlib import Path
from collections import defaultdict
import numpy as np
from shapely.geometry import shape,box,Polygon
from shapely.ops import transform,unary_union
from shapely import points,line_locate_point
from shapely.strtree import STRtree
from pyproj import Transformer
from elevation import solve_profiles,nominal_height
from parameters import length,number
R=Path(__file__).resolve().parents[2];O=R/'public/world';E=R/'data/chennai/experiments/road-elevations';E.mkdir(parents=True,exist_ok=True);V=R/'data/chennai/validation';P=Transformer.from_crs(4326,32644,always_xy=True);core=transform(P.transform,box(80.18,12.9,80.32,13.12));start=time.time();roads=[];groups=defaultdict(list);widths={'motorway':16,'trunk':14,'primary':12,'secondary':10,'tertiary':8,'residential':6,'unclassified':6,'service':4,'living_street':5}
for f in json.load(open(R/'data/chennai/master/roads.geojson'))['features']:
 g=transform(P.transform,shape(f['geometry']));p=f['properties'];roads.append((list(g.coords),p));w=max(2,min(40,length(p['width'],6))) if p.get('width') else max(3,min(40,number(p['lanes'],2)*3.2)) if p.get('lanes') else widths.get(p.get('highway','').replace('_link',''),6);groups[nominal_height(p)].append((g,p,g.buffer(w/2,cap_style=1,join_style=1,quad_segs=3)))
profiles,report=solve_profiles(roads)
assert not report['fixed_height_conflicts'] and report['edges_over_6_percent']==0,report
(V/'road-elevation-profiles.json').write_text(json.dumps({'report':report,'profiles':profiles},separators=(',',':')))
indexed={}
for height,items in groups.items():
 gs=np.array([g for g,p,b in items],dtype=object);cum=[];hs=[]
 for g,p,b in items:
  xy=list(g.coords);cum.append(np.array([0,*np.cumsum([math.dist(a,b) for a,b in zip(xy,xy[1:])])]))
  hs.append(np.array(profiles[p['osm_id']]))
 indexed[height]=(STRtree([b for g,p,b in items]),STRtree(gs),items,gs,cum,hs)
def polys(g):
 if g.geom_type=='Polygon':return [g]
 return [p for c in getattr(g,'geoms',[]) for p in polys(c)]
def local_rings(poly,ox,oy):return [[[round(x-ox,3),round(oy-y,3)] for x,y in ring.coords] for ring in [poly.exterior,*poly.interiors]]
manifest=json.load(open(O/'manifest.json'));changed=0;max_xy=0;seam_values=defaultdict(list);source_coverage_fail=[]
for s in manifest['sectors']:
 file=O/(s['id']+'.json');d=json.load(open(file));ox,oy=d['origin'];tile=box(*d['bounds']).intersection(core);new=[]
 old=unary_union([Polygon([(ox+x,oy-z) for x,z in r['rings'][0]], [[(ox+x,oy-z) for x,z in q] for q in r['rings'][1:]]) for r in d['surfaces'] if r['kind']=='roads']);rebuilt=[]
 for nominal,(buffer_tree,line_tree,items,gs,cum,hs) in indexed.items():
  selected=buffer_tree.query(tile,predicate='intersects')
  if not len(selected):continue
  merged=unary_union([items[int(i)][2].intersection(tile) for i in selected])
  for poly in polys(merged):
   rr=local_rings(poly,ox,oy);xy=np.array([[ox+x,oy-z] for ring in rr for x,z in ring]);pts=points(xy);nearest=line_tree.nearest(pts);ds=line_locate_point(gs[nearest],pts);heights=np.zeros(len(xy))
   for i in np.unique(nearest):
    mask=nearest==i;heights[mask]=np.interp(ds[mask],cum[i],hs[i])
   elevations=[];offset=0
   for ring in rr:
    vals=[round(float(h)+.12,4) for h in heights[offset:offset+len(ring)]];elevations.append(vals)
    for (x,z),h in zip(ring,vals):
     if x in (0,2000) or z in (0,2000):seam_values[(round(ox+x,3),round(oy-z,3),nominal)].append((s['id'],h))
    offset+=len(ring)
   new.append({'kind':'roads','rings':rr,'height':nominal+.12,'elevations':elevations,'height_source':'source-topology visual inference','color':'#858b85' if nominal>=0 else '#b4b6a5'})
   rebuilt.append(Polygon([(ox+x,oy-z) for x,z in rr[0]], [[(ox+x,oy-z) for x,z in q] for q in rr[1:]]))
 actual=unary_union(rebuilt);deviation=old.hausdorff_distance(actual) if not old.is_empty else 0;max_xy=max(max_xy,deviation)
 if deviation>.002:source_coverage_fail.append({'sector':s['id'],'xy_hausdorff_m':deviation})
 d['surfaces']=[r for r in d['surfaces'] if r['kind']!='roads']+new;raw=json.dumps(d,separators=(',',':'));(E/file.name).write_text(raw);s['bytes']=len(raw.encode());changed+=1
 if changed%20==0:print('elevation sectors',changed,flush=True)
(E/'manifest.json').write_text(json.dumps(manifest,separators=(',',':')))
shared=[v for v in seam_values.values() if len(set(s for s,h in v))>1];report.update({'surface_mesh_accepted':False,'rejection_report':'experimental-elevation-mesh-failure.json','sectors':changed,'max_surface_xy_change_m':max_xy,'xy_failures':source_coverage_fail,'shared_seam_vertices':len(shared),'max_shared_vertex_height_difference_m':max((max(h for s,h in v)-min(h for s,h in v) for v in shared),default=0),'processing_seconds':time.time()-start,'mesh_note':'Surface boundary vertex heights sample the nearest same-layer source centreline profile. Triangles interpolate those vertices; absolute terrain, clearance surveys, supports and exact crossfall remain unverified.'});(V/'road-elevation.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2));assert not source_coverage_fail;assert report['max_shared_vertex_height_difference_m']<.001

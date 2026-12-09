"""Preserve tagged structures even when no other driveable road crosses them.
Absolute metres remain inferred from the flat datum and OSM layer convention.
"""
from elevation import nominal_height

def minimum_structure_height(tags):
 nominal=nominal_height(tags)
 # OSM layer is ordering, not a metre measurement. Nominal 5/-4 m values
 # remain preferred targets; these smaller bounds prevent structures from
 # collapsing into the flat datum without fixing an unsupported elevation.
 return nominal/5*1.5 if nominal>0 else nominal/4*2.5

def structure_bounds(roads,nodevar,bounds):
 tagged=[]
 for road in roads:
  height=minimum_structure_height(road['tags'])
  if not height:continue
  tagged.append({'id':road['tags']['osm_id'],'inferred_bound_m':height})
  for node in road['tags']['nodes']:
   v=nodevar[node];low,high=bounds[v]
   bounds[v]=(max(low,height),high) if height>0 else (low,min(high,height))
 bad=[{'variable':i,'lower':low,'upper':high} for i,(low,high) in enumerate(bounds) if low>high]
 if bad:raise ValueError('Incompatible source structure bounds: '+str(bad[:10]))
 return tagged

def audit_structures(roads):
 rows=[]
 for road in roads:
  target=minimum_structure_height(road['tags'])
  if not target:continue
  low,high=min(road['heights']),max(road['heights'])
  rows.append({'id':road['tags']['osm_id'],'minimum_bound_m':target,'preferred_nominal_m':nominal_height(road['tags']),'min_m':low,'max_m':high,'passes':low>=target-.001 if target>0 else high<=target+.001})
 return {'tagged_ways':len(rows),'bridges':sum(r['minimum_bound_m']>0 for r in rows),'tunnels':sum(r['minimum_bound_m']<0 for r in rows),'failed':[r for r in rows if not r['passes']],'rows':rows,'note':'Every tagged span is tested, including bridges over water/rail and tunnels without driveable-road crossings. Minimum bounds (bridge +1.5 m/layer; tunnel -2.5 m/layer) and preferred 5/-4 m targets are inferred, not measured heights. Road/road crossing clearance remains 3 m.'}

def water_bounds(roads,nodevar,bounds,water):
 from shapely.strtree import STRtree
 from shapely.geometry import LineString
 tree=STRtree(water);affected=[]
 for road in roads:
  if nominal_height(road['tags'])<0:continue
  nodes=set()
  for i,(a,b) in enumerate(zip(road['xy'],road['xy'][1:])):
   # Respect mapped water including width-edge overlaps, without moving its banks.
   if len(tree.query(LineString([a,b]).buffer(road['width']/2),predicate='intersects')):nodes.update(road['tags']['nodes'][i:i+2])
  if nodes:
   affected.append({'id':road['tags']['osm_id'],'nodes':len(nodes)})
   for node in nodes:
    v=nodevar[node];low,high=bounds[v]
    if high<0:raise ValueError('Water bound conflicts with tagged tunnel: '+road['tags']['osm_id'])
    bounds[v]=(max(low,0),high)
 return affected


def retain_outside_heights(roads, previous_roads, nodevar, bounds, mutable_scope):
 """Hold accepted source-node heights outside an explicitly mutable mesh scope.
 This is continuity/stability, not new elevation evidence. A contradictory group
 must fail; callers must inspect/expand their scope instead of weakening limits.
 """
 from shapely.geometry import Point
 previous={}
 for road in previous_roads:
  for node,xy,height in zip(road['tags']['nodes'],road['xy'],road['heights']):
   if node in previous and abs(previous[node][1]-height)>1e-6:
    raise ValueError('Accepted node has inconsistent incident heights: '+str(node))
   previous[node]=(xy,height)
 fixed={};nodes=set()
 for road in roads:
  for node,xy in zip(road['tags']['nodes'],road['xy']):
   if node not in previous or mutable_scope.contains(Point(xy)):continue
   old_xy,height=previous[node]
   if list(xy)!=list(old_xy):raise ValueError('Retained source node moved: '+str(node))
   v=nodevar[node];low,high=bounds[v]
   if height<low-1e-7 or height>high+1e-7:
    raise ValueError('Accepted height conflicts with new inferred constraints: '+str(node))
   if v in fixed and abs(fixed[v]-height)>1e-6:
    raise ValueError('New flat-join group contradicts accepted heights; expand mutable scope')
   fixed[v]=height;nodes.add(node)
 for v,height in fixed.items():bounds[v]=(height,height)
 return {'retained_nodes':len(nodes),'retained_height_groups':len(fixed),
         'note':'Accepted source-node heights outside selected candidate cell envelopes remain fixed. Contradictory source/flat-join constraints fail rather than silently overriding accepted heights.'}

"""Isolated LP feasibility study, never published as measured elevation.
Minimise deviation from nominal layer heights, constrain source-edge grades,
and penalise unresolved clearance constraints. Some missing tags may make the
assumed crossing order wrong; the solver is a diagnostic, not source authority.
"""
import json,pickle,bisect,time,hashlib
from pathlib import Path
from collections import defaultdict
import numpy as np
from scipy.optimize import linprog
from scipy.sparse import coo_matrix
from shapely.geometry import Point
from elevation import nominal_height
from pipeline_scope import profile_settings
from profile_archive import accepted_profiles
from profile_constraints import structure_bounds,audit_structures,water_bounds,retain_outside_heights
from shapely.geometry import shape
from shapely.ops import transform
from pyproj import Transformer
R=Path(__file__).resolve().parents[2];CONFIG=profile_settings();E=CONFIG['experiment'];started=time.time()
cache=pickle.loads((E/'profile-cache.pkl').read_bytes());roads=cache['roads'];byid={r['tags']['osm_id']:r for r in roads};parent={}
def root(n):
 if n not in parent:parent[n]=n
 if parent[n]!=n:parent[n]=root(parent[n])
 return parent[n]
for r in roads:
 for n in r['tags']['nodes']:root(n)
 for a,b,d0,d1 in zip(r['tags']['nodes'],r['tags']['nodes'][1:],r['effective'],r['effective'][1:]):
  if d1-d0<1e-7:parent[root(a)]=root(b)
roots=sorted({root(n) for n in parent});index={n:i for i,n in enumerate(roots)};nodevar={n:index[root(n)] for n in parent};N=len(roots);cost=[0.]*N;bounds=[(-25,35)]*N;ii=[];jj=[];vv=[];rhs=[]
tagged_bounds=structure_bounds(roads,nodevar,bounds)
project=Transformer.from_crs(4326,32644,always_xy=True).transform
water=[transform(project,shape(f['geometry'])) for f in json.load(open(CONFIG['source']/'water.geojson'))['features']]
water_ways=water_bounds(roads,nodevar,bounds,water)
retention=None
if CONFIG['candidate']:
 from shapely.geometry import box
 from shapely.ops import unary_union
 previous,previous_path=accepted_profiles(R)
 assert previous['report']['solver_success'] and not previous['report']['unresolved_crossings']
 mutable=unary_union([box(*s['bounds']) for s in json.load(open(CONFIG['output']/'manifest.json'))['sectors']])
 retention=retain_outside_heights(roads,previous['roads'],nodevar,bounds,mutable)
 retention['baseline_profile_sha256']=hashlib.sha256(previous_path.read_bytes()).hexdigest()

def constraint(terms,limit):
 row=len(rhs);rhs.append(limit)
 for col,val in terms.items():
  if val:ii.append(row);jj.append(col);vv.append(val)
def variable(weight,bound):
 cost.append(weight);bounds.append(bound);return len(cost)-1
# Penalise target deviations once per source node and nominal source class.
targets=defaultdict(float);seen=set();edges={}
for r in roads:
 target=nominal_height(r['tags'])
 for node in r['tags']['nodes']:
  if (node,target) not in seen:targets[(nodevar[node],target)]+=3 if target else 1;seen.add((node,target))
 for a,b,d0,d1 in zip(r['tags']['nodes'],r['tags']['nodes'][1:],r['effective'],r['effective'][1:]):
  a,b=nodevar[a],nodevar[b]
  if a==b:continue
  key=tuple(sorted((a,b)));edges[key]=min(edges.get(key,float('inf')),max(0,d1-d0)*.06)
for (a,b),rise in edges.items():constraint({a:1,b:-1},rise);constraint({a:-1,b:1},rise)
for (v,target),weight in targets.items():
 error=variable(weight,(0,None));constraint({v:1,error:-1},target);constraint({v:-1,error:-1},-target)
def terms(r,xy):
 s=r['centerline'].project(Point(xy));i=min(len(r['xy'])-2,max(0,bisect.bisect_right(r['distance'],s)-1));a,b=r['tags']['nodes'][i:i+2];a,b=nodevar[a],nodevar[b]
 effective=s-sum(max(0,min(s,end)-start) for start,end in r['flat_intervals'] if start<s);d=r['effective'][i+1]-r['effective'][i];t=max(0,min(1,(effective-r['effective'][i])/d)) if d>1e-7 else 1
 out=defaultdict(float);out[a]+=1-t;out[b]+=t;return dict(out)
rows=json.loads((CONFIG['validation']/'ribbon-clearance.json').read_text())['rows'];slacks=[];crossings=[]
for row in rows:
 a,b=[byid[id] for id in row['ways']];sign=1 if nominal_height(a['tags'])>nominal_height(b['tags']) else -1;co=defaultdict(float)
 for k,v in terms(a,row['xy']).items():co[k]-=sign*v
 for k,v in terms(b,row['xy']).items():co[k]+=sign*v
 crossing=dict(co);slack=variable(10000,(0,None));co[slack]=-1;constraint(dict(co),-3);slacks.append(slack);crossings.append(crossing)
A=coo_matrix((vv,(ii,jj)),shape=(len(rhs),len(cost))).tocsr();print('LP',N,'height groups',len(cost),'variables',len(rhs),'constraints',flush=True)
result=linprog(cost,A_ub=A,b_ub=rhs,bounds=bounds,method='highs',options={'time_limit':120})
report={'status':'diagnostic only; not promoted','solver_success':bool(result.success),'solver_message':result.message,'height_groups':N,'variables':len(cost),'constraints':len(rhs),'elapsed_seconds':time.time()-started,'tagged_structure_bounds':len(tagged_bounds),'water_supported_ways':len(water_ways),'retained_core':retention,'note':'Tagged bridges retain at least +1.5 m per layer and tunnels at most -2.5 m per layer relative to the flat datum. Preferred 5/-4 m targets are not hard surveyed elevations. A 3 m diagnostic clearance and 6% graph-grade bound are inferred. Missing tags may make a crossing order assumption wrong.'}
if result.x is not None:
 heights=result.x[:N];violations=[]
 for row,co,slack in zip(rows,crossings,slacks):
  sep=-sum(result.x[k]*v for k,v in co.items())
  if sep<2.999:violations.append({**row,'solved_separation_m':sep,'constraint_slack_m':float(result.x[slack])})
 report.update({'unresolved_crossings':len(violations),'max_constraint_slack_m':max((float(result.x[s]) for s in slacks),default=0),'height_min_m':float(min(heights)),'height_max_m':float(max(heights)),'violations':violations})
 for r in roads:r['heights']=[float(heights[nodevar[n]]) for n in r['tags']['nodes']]
 structure_audit=audit_structures(roads);report['tagged_structure_failures']=len(structure_audit['failed'])
 (CONFIG['validation']/'ribbon-tagged-structures.json').write_text(json.dumps(structure_audit,indent=2))
 (E/'constrained-profile-cache.pkl').write_bytes(pickle.dumps({**cache,'roads':roads,'report':report}))
(CONFIG['validation']/'ribbon-constrained-solver.json').write_text(json.dumps(report,indent=2));print(json.dumps({k:v for k,v in report.items() if k!='violations'},indent=2))

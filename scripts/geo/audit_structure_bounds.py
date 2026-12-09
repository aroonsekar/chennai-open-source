"""Find source-network witnesses for conflicting inferred vertical bounds."""
import pickle,json,heapq,math
from pathlib import Path
from collections import defaultdict
from elevation import nominal_height
R=Path(__file__).resolve().parents[2];rs=pickle.loads((R/'data/chennai/experiments/ribbon-elevations/profile-cache.pkl').read_bytes())['roads'];graph=defaultdict(list);values={};origin={};prev={};targets={};queue=[]
for r in rs:
 h=nominal_height(r['tags']);ns=r['tags']['nodes']
 if h>0:
  for n in ns:
   if h>values.get(n,-25):values[n]=h;origin[n]=r['tags']['osm_id'];heapq.heappush(queue,(-h,n))
 if h<0:
  for n in ns:targets[n]=(min(targets.get(n,(0,None))[0],h),r['tags']['osm_id'])
 for a,b,d0,d1,e0,e1 in zip(ns,ns[1:],r['distance'],r['distance'][1:],r['effective'],r['effective'][1:]):
  real=max(0,d1-d0);eff=max(0,e1-e0);graph[a].append((b,real,eff));graph[b].append((a,real,eff))
while queue:
 minus,n=heapq.heappop(queue);h=-minus
 if h!=values[n]:continue
 for other,real,eff in graph[n]:
  new=h-.06*eff
  if new>values.get(other,-25)+1e-9:values[other]=new;origin[other]=origin[n];prev[other]=(n,real,eff);heapq.heappush(queue,(-new,other))
conflicts=[]
for n,(upper,way) in targets.items():
 if values.get(n,-25)<=upper+.0001:continue
 path=[];cursor=n;real=0;eff=0;seen=set()
 while cursor in prev and cursor not in seen:
  seen.add(cursor);old,d,e=prev[cursor];path.append(cursor);real+=d;eff+=e;cursor=old
 conflicts.append({'tunnel':way,'node':n,'bridge':origin[n],'required_upper_m':upper,'implied_lower_m':values[n],'violation_m':values[n]-upper,'real_witness_path_m':real,'effective_witness_path_m':eff,'nodes':path+[cursor]})
byway={}
for c in conflicts:
 if c['tunnel'] not in byway or c['violation_m']>byway[c['tunnel']]['violation_m']:byway[c['tunnel']]=c
report={'status':'inferred-bound feasibility diagnostic, not a source-data defect claim','conflicting_nodes':len(conflicts),'conflicting_tunnel_ways':len(byway),'worst_per_tunnel':list(byway.values())};(R/'data/chennai/validation/ribbon-structure-bound-conflicts.json').write_text(json.dumps(report,indent=2));print(json.dumps({**report,'worst_per_tunnel':[{k:v for k,v in c.items() if k!='nodes'} for c in byway.values()]},indent=2))

"""Audit inferred vertical separation at actual, non-junction source crossings.
This is not a survey or a navigational clearance certificate.
"""
import sys,json,pickle,math
from pathlib import Path
import numpy as np
from shapely.strtree import STRtree
from shapely.geometry import Point
sys.path.insert(0,str(Path(__file__).resolve().parent))
from ribbon_profiles import knots
from elevation import nominal_height
from pipeline_scope import profile_settings
R=Path(__file__).resolve().parents[2];CONFIG=profile_settings();E=CONFIG['experiment']
roads=pickle.loads((E/'profile-cache.pkl').read_bytes())['roads'];lines=[r['centerline'] for r in roads];tree=STRtree(lines);rows=[];seen=set()
def points(g):
 if g.geom_type=='Point':return [g]
 return [p for item in getattr(g,'geoms',[]) for p in points(item)]
def h(r,p):
 ks=knots(r);ds=[0,*np.cumsum([math.hypot(b[0]-a[0],b[1]-a[1]) for a,b in zip(ks,ks[1:])])]
 return float(np.interp(r['centerline'].project(p),ds,[v[2] for v in ks]))
for i,a in enumerate(roads):
 ah=nominal_height(a['tags'])
 if not ah:continue
 for j in tree.query(lines[i],predicate='intersects'):
  j=int(j);key=tuple(sorted([i,j]));b=roads[j];bh=nominal_height(b['tags'])
  if i==j or key in seen or abs(ah-bh)<.01:continue
  seen.add(key);shared=set(a['tags']['nodes'])&set(b['tags']['nodes']);shared_points=[Point(p) for n,p in zip(a['tags']['nodes'],a['xy']) if n in shared]
  for p in points(lines[i].intersection(lines[j])):
   if any(p.distance(q)<.002 for q in shared_points):continue
   ha,hb=h(a,p),h(b,p);separation=(ha-hb)*(1 if ah>bh else -1)
   rows.append({'ways':[a['tags']['osm_id'],b['tags']['osm_id']],'xy':[p.x,p.y],'nominal_m':[ah,bh],'inferred_m':[ha,hb],'signed_separation_m':separation,'below_3m_review_threshold':separation<3})
report={'status':'experimental vertical conflict audit; no surveyed clearance claim','source_crossings':len(rows),'below_3m_review_threshold':sum(r['below_3m_review_threshold'] for r in rows),'min_signed_separation_m':min((r['signed_separation_m'] for r in rows),default=None),'rows':rows,'note':'Tests line crossings with distinct nominal road layers, excluding actual shared-node junctions. Three metres is a diagnostic threshold, not proof of safe road clearance. Source tags and inferred widths/heights can be incomplete.'}
(CONFIG['validation']/'ribbon-clearance.json').write_text(json.dumps(report,indent=2));print(json.dumps({k:v for k,v in report.items() if k!='rows'},indent=2))

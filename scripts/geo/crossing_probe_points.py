"""Expected source-centreline heights for independent actual-mesh ray checks."""
import json,pickle,math
from pathlib import Path
import numpy as np
from shapely.geometry import Point
from ribbon_profiles import knots
R=Path(__file__).resolve().parents[2];V=R/'data/chennai/validation';E=R/'data/chennai/experiments/ribbon-elevations';roads=pickle.loads((E/'constrained-profile-cache.pkl').read_bytes())['roads'];byid={r['tags']['osm_id']:r for r in roads};rows=[]
for row in json.load(open(V/'ribbon-clearance.json'))['rows']:
 p=Point(row['xy']);heights=[]
 for id in row['ways']:
  r=byid[id];ks=knots(r);ds=[0,*np.cumsum([math.hypot(b[0]-a[0],b[1]-a[1]) for a,b in zip(ks,ks[1:])])];heights.append(float(np.interp(r['centerline'].project(p),ds,[k[2] for k in ks]))+.12)
 rows.append({'id':f'utm44-{math.floor(p.x/2000)}-{math.floor(p.y/2000)}','xy':row['xy'],'ways':row['ways'],'heights':heights})
(V/'ribbon-crossing-probes.json').write_text(json.dumps({'rows':rows,'note':'Expected heights from inferred profiles; actual Three.js triangles are independently ray-tested at the same source crossing coordinates.'},indent=2));print('Crossing probes',len(rows))

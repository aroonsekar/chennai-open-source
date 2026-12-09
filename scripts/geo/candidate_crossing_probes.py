"""Independent exact crossing stations for an isolated candidate's actual mesh."""
import json,pickle,math
import numpy as np
from shapely.geometry import Point,box
from shapely.ops import unary_union
from pipeline_scope import profile_settings
from ribbon_profiles import knots
c=profile_settings();assert c['candidate'];D=c['experiment']/'terrain-pilot';manifest=json.loads((D/'manifest.json').read_text());ids={s['id'] for s in manifest['sectors']};scope=c['scope'].intersection(unary_union([box(*s['bounds']) for s in manifest['sectors']]));cache=pickle.loads((c['experiment']/'constrained-profile-cache.pkl').read_bytes());byid={r['tags']['osm_id']:r for r in cache['roads']};rows=[]
for row in json.loads((c['validation']/'ribbon-clearance.json').read_text())['rows']:
 p=Point(row['xy']);sid=f'utm44-{math.floor(p.x/2000)}-{math.floor(p.y/2000)}'
 if sid not in ids or not scope.covers(p):continue
 heights=[]
 for way in row['ways']:
  r=byid[way];ks=knots(r);ds=[0,*np.cumsum([math.dist(a[:2],b[:2]) for a,b in zip(ks,ks[1:])])];heights.append(float(np.interp(r['centerline'].project(p),ds,[k[2] for k in ks]))+.12)
 rows.append({'id':sid,'xy':row['xy'],'ways':row['ways'],'heights':heights})
(c['validation']/'ribbon-crossing-probes.json').write_text(json.dumps({'rows':rows,'method':'Exact non-junction source crossings inside selected candidate coverage. Expected heights independently evaluated from solved profiles; no whole-deck or surveyed-clearance claim.'},indent=2));print('Candidate exact crossings',len(rows))

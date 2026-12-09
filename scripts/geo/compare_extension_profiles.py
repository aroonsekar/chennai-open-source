"""Measure continuous inferred-profile changes against accepted core profiles.
Original source XY is immutable; compare heights at every old/new profile break.
"""
import hashlib
import json
import pickle
from pathlib import Path
import numpy as np
from shapely.geometry import box
from shapely.ops import unary_union
from pipeline_scope import ROOT,profile_settings
from profile_archive import accepted_profiles

config=profile_settings()
assert config['candidate'], 'This audit requires an isolated expansion configuration'
base,base_path=accepted_profiles(ROOT)
new_path=config['experiment']/'constrained-profile-cache.pkl'
new=pickle.loads(new_path.read_bytes())
old={r['tags']['osm_id']:r for r in base['roads']}
manifest=json.loads((ROOT/'public/world/manifest.json').read_text())
selected={s['id'] for s in json.loads((config['output']/'manifest.json').read_text())['sectors']}
changes=[];affected=set();changed_nodes={};shape_changes=[]

def height(road,s):
    effective=s-sum(max(0,min(s,end)-start) for start,end in road['flat_intervals'] if start<s)
    return float(np.interp(effective,road['effective'],road['heights']))

for road in new['roads']:
    sid=road['tags']['osm_id']
    if sid not in old:continue
    previous=old[sid]
    assert road['xy']==previous['xy'] and road['tags']['nodes']==previous['tags']['nodes'],sid
    stations=sorted(set([float(s) for r in [previous,road] for s in r['distance']]+[s for r in [previous,road] for ab in r['flat_intervals'] for s in ab]))
    delta=max(abs(height(previous,s)-height(road,s)) for s in stations)
    if previous['flat_intervals']!=road['flat_intervals']:shape_changes.append(sid)
    for n,a,b in zip(road['tags']['nodes'],previous['heights'],road['heights']):
        if abs(a-b)>1e-6:changed_nodes[n]=max(changed_nodes.get(n,0),abs(a-b))
    if delta<=1e-6:continue
    cells=[s['id'] for s in manifest['sectors'] if road['buffer'].intersects(box(*s['bounds']))]
    affected.update(cells)
    changes.append({'id':sid,'name':road['tags'].get('name'),'max_continuous_height_change_m':delta,
                    'flat_join_intervals_changed':sid in shape_changes,'core_cells_touched_by_way_buffer':cells})
report={'status':'measured inferred profile differences; no promotion',
        'baseline_profile_sha256':hashlib.sha256(base_path.read_bytes()).hexdigest(),
        'candidate_profile_sha256':hashlib.sha256(new_path.read_bytes()).hexdigest(),
        'baseline_solver_success':base['report']['solver_success'],'candidate_solver_success':new['report']['solver_success'],
        'common_ways':sum(r['tags']['osm_id'] in old for r in new['roads']),
        'new_ways':sum(r['tags']['osm_id'] not in old for r in new['roads']),
        'changed_shared_nodes':len(changed_nodes),'max_shared_node_height_change_m':max(changed_nodes.values(),default=0),
        'changed_existing_profiles':len(changes),'changed_flat_join_interval_ways':len(shape_changes),
        'max_continuous_height_change_m':max((r['max_continuous_height_change_m'] for r in changes),default=0),
        'affected_core_cells':sorted(affected),'affected_core_cells_outside_candidates':sorted(affected-selected),
        'rows':changes,'note':'Compare at every source-node and flat-join boundary station, covering all piecewise-linear extrema. Full changed-way buffers conservatively identify affected core cells. This is not source/survey height accuracy.'}
(config['validation']/'core-profile-delta.json').write_text(json.dumps(report,indent=2))
print(json.dumps({k:v for k,v in report.items() if k!='rows'},indent=2))

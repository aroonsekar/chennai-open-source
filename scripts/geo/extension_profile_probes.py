"""Source-profile sample points for actual rendered southern road triangles."""
import bisect,json,math,pickle
from pathlib import Path
import numpy as np
from shapely.geometry import box,Point,shape,GeometryCollection
from shapely.ops import unary_union
from pipeline_scope import ROOT,profile_settings
from profile_constraints import minimum_structure_height
from vertical_seams import road_edges,compare
from sector_edges import common_edge,height_mask,world_coverage,cell_coverage

config=profile_settings();D=config['experiment']/'terrain-pilot'
manifest=json.loads((D/'manifest.json').read_text())
selected={s['id']:s for s in manifest['sectors']}
scope=config['scope'].intersection(unary_union([box(*s['bounds']) for s in manifest['sectors']]))
roads=pickle.loads((config['experiment']/'constrained-profile-cache.pkl').read_bytes())['roads']
rows=[];ways=set();tagged=set()
for road in roads:
    if not any(abs(h)>.0001 for h in road['heights']):continue
    if not road['centerline'].intersects(scope):continue
    length=road['centerline'].length
    stations=sorted(set([0.,length,*[float(s) for s in road['distance']],*[s for ab in road['flat_intervals'] for s in ab],*np.arange(2.5,length,5).tolist()]))
    for s in stations:
        p=road['centerline'].interpolate(s)
        if not scope.buffer(-.01).covers(p):continue
        id=f'utm44-{math.floor(p.x/2000)}-{math.floor(p.y/2000)}'
        if id not in selected:continue
        effective=s-sum(max(0,min(s,end)-start) for start,end in road['flat_intervals'] if start<s)
        height=float(np.interp(effective,road['effective'],road['heights']))+.12
        bound=minimum_structure_height(road['tags'])
        rows.append({'id':id,'way':road['tags']['osm_id'],'xy':[p.x,p.y],'height':height,'structure_bound_m':bound,'station_m':s})
        ways.add(road['tags']['osm_id'])
        if bound:tagged.add(road['tags']['osm_id'])
seams=[]
accepted=json.loads((ROOT/'public/world/manifest.json').read_text())
accepted_scope=shape(json.loads((ROOT/'data/chennai/master/runtime-scope.json').read_text())['geometry'])
accepted_cells={tuple(map(int,s['id'].split('-')[1:])):s for s in accepted['sectors']}
for sid,s in selected.items():
    ix,iy=map(int,sid.split('-')[1:]);data=json.loads((D/f'{sid}.json').read_text());edges=road_edges(data)
    for cell,side,opposite,axis in [((ix-1,iy),'west','east',1),((ix+1,iy),'east','west',1),((ix,iy-1),'south','north',0),((ix,iy+1),'north','south',0)]:
        neighbor=accepted_cells.get(cell)
        if neighbor is None or neighbor['id'] in selected:continue
        old=json.loads((ROOT/'public/world'/f"{neighbor['id']}.json").read_text())
        assert world_coverage(data).hausdorff_distance(cell_coverage(config['scope'],data['bounds']))<.001
        assert world_coverage(old).hausdorff_distance(cell_coverage(accepted_scope,old['bounds']))<.001
        common=common_edge(data,old,side)
        if common.length<.001:continue
        mask=height_mask(common,side)
        result=compare(edges[side].intersection(mask),road_edges(old)[opposite].intersection(mask))
        seams.append({'candidate':sid,'retained':old['id'],'side':side,'common_coverage_edge_m':common.length,**result})
assert all(r['passes'] for r in seams)
V=config['validation'];(V/'extension-profile-probes.json').write_text(json.dumps({'samples':len(rows),'affected_source_ways':len(ways),'tagged_source_ways':len(tagged),'rows':rows,'method':'Source nodes, flat-join boundaries and 5m centreline samples; 1cm inside coverage. Expected heights follow solved effective-distance profiles, not mesh vertices. No whole-deck/rail clearance claim.'},indent=2))
(V/'extension-retained-vertical-seams.json').write_text(json.dumps({'boundaries':len(seams),'failed':sum(not r['passes'] for r in seams),'rows':seams,'method':'Actual candidate/accepted road triangle edges in coordinate/elevation planes; 2mm tolerance.'},indent=2))
print('Profile probes',len(rows),'ways',len(ways),'tagged',len(tagged),'retained vertical seams',len(seams))

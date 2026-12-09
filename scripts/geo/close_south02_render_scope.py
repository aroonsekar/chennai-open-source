"""Include retained cells touched by newly acquired road width surfaces.
Expands the rebuild set only; never changes the acquired geographic scope or source.
"""
import json,hashlib
from pathlib import Path
from shapely.geometry import shape,box,mapping
from shapely.ops import transform,unary_union
from pipeline_scope import ROOT,PROJECT
from ribbon_profiles import width
read=lambda p:json.loads(p.read_text())
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def main(identifier='south-02'):
 assert __import__('re').fullmatch(r'south-[0-9]{2}',identifier)
 A=ROOT/'data/chennai/expansion'/identifier;E=ROOT/'data/chennai/experiments'/identifier;proposal=read(A/'proposal.json');merge=read(A/'audit/source-merge.json');config=read(E/'config.json');manifest=read(ROOT/'public/world/manifest.json');assert sha(ROOT/'public/world/manifest.json')==merge['baseline_manifest_sha256'];oldscope=shape(read(ROOT/'data/chennai/master/runtime-scope.json')['geometry']);scope=shape(read(E/'scope-projected.json'));initial=proposal['cells'];envelope=unary_union([box(*s['bounds']) for s in proposal['cell_details']]);outside=oldscope.difference(envelope);added=set(merge['layers']['roads']['added_ids']);path=E/'source/roads.geojson';assert sha(path)==merge['layers']['roads']['merged_sha256'];records=[];affected=set()
 for f in read(path)['features']:
  if f['id'] not in added:continue
  g=transform(PROJECT.transform,shape(f['geometry']));surface=g.buffer(width(f['properties'])/2,cap_style=1,join_style=1,quad_segs=3);spill=surface.intersection(outside)
  if spill.area<=1e-6:continue
  cells=[s['id'] for s in manifest['sectors'] if spill.intersection(box(*s['bounds'])).area>1e-6];affected.update(cells);records.append({'id':f['id'],'source_tags':f['properties'],'width_m':width(f['properties']),'width_status':'source tag or existing class/lane inference; unchanged by this correction','centreline_in_accepted_scope_m':g.intersection(oldscope).length,'buffer_in_retained_scope_outside_initial_cells_m2':spill.area,'bounds_utm':list(spill.bounds),'affected_cells':cells,'geometry':mapping(spill)})
 selected=sorted(set(initial)|affected);config['selected']=selected;(E/'config.json').write_text(json.dumps(config,indent=2));report={'status':'rebuild set extended from measured source-width support; geographic acquisition unchanged','baseline_manifest_sha256':merge['baseline_manifest_sha256'],'merged_roads_sha256':sha(path),'initial_cells':initial,'added_retained_cells':sorted(affected-set(initial)),'selected_cells':selected,'source_width_spill':records,'additional_acquired_area_km2':0,'proposed_total_scope_area_km2':scope.area/1e6,'reason':'New way centreline lies outside retained coverage but its existing inferred width crosses a cell edge. Rebuild the touched retained cell instead of trimming or moving source geometry.','acceptance':'Regenerate exact selected cells; rerun source, internal/retained XY, actual profile/terrain seams and browser gates. This record alone does not accept any candidate mesh.'};(A/'audit/render-closure.json').write_text(json.dumps(report,indent=2));print(json.dumps({k:v for k,v in report.items() if k not in ['initial_cells','selected_cells','source_width_spill']},indent=2));print('Selected',len(selected),'spill ways',len(records))
if __name__=='__main__':main()

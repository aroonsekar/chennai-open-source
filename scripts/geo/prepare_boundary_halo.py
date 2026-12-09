"""Stage an exact projected extension; accepted data is read-only.
Shared OSM identities must retain geometry, topology and all source attributes.
"""
import hashlib,json,time
from pathlib import Path
from shapely.geometry import shape,box,mapping
from shapely.ops import unary_union
from pipeline_scope import ROOT

read=lambda p:json.loads(p.read_text())
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()

def prepare(region_id='boundary-halo-01',proposal_path=None):
 assert __import__('re').fullmatch(r'[a-z0-9-]+',region_id)
 start=time.monotonic();master=ROOT/'data/chennai/master';base=ROOT/'data/chennai/expansion'/region_id;experiment=ROOT/'data/chennai/experiments'/region_id;source=experiment/'source';audit=base/'audit'
 acquisition=read(base/'source/acquisition.json');proposal_path=Path(proposal_path) if proposal_path else ROOT/'data/chennai/validation/runtime-road-graph/boundary-completion-proposal.json';proposal=read(proposal_path);catalogue=read(master/'runtime-catalogue.json');manifest_path=ROOT/'public/world/manifest.json';manifest=read(manifest_path)
 assert proposal['id']==acquisition['id']==region_id
 assert not acquisition['errors'] and not acquisition['invalid_geometries']
 assert sha(proposal_path)==acquisition['proposal_sha256']
 assert sha(manifest_path)==acquisition['baseline_manifest_sha256']
 assert acquisition['source_sha256']==catalogue['regional_pbf_sha256'] and acquisition['snapshot']==catalogue['snapshot']
 old_scope=shape(read(master/'runtime-scope.json')['geometry']);scope=shape(proposal['geometry']);extra=shape(proposal['additional_geometry'])
 cells={s['id']:s for s in manifest['sectors']};selected=proposal['cells'];envelope_cells=[]
 for sid in selected:
  x,y=map(int,sid.split('-')[1:]);bounds=[x*2000,y*2000,(x+1)*2000,(y+1)*2000]
  if sid in cells:assert cells[sid]['bounds']==bounds
  envelope_cells.append(box(*bounds))
 envelope=unary_union(envelope_cells);coverage=scope.intersection(envelope)
 assert old_scope.difference(scope).area<1e-6 and scope.difference(old_scope).symmetric_difference(extra).area<1e-6
 assert extra.difference(envelope).area<1e-6
 source.mkdir(parents=True,exist_ok=True);audit.mkdir(parents=True,exist_ok=True);layers={}
 for layer,record in acquisition['files'].items():
  original_path=master/(layer+'.geojson');additional_path=base/'source'/(layer+'.geojson')
  assert sha(original_path)==catalogue['layers'][layer]['merged_sha256']
  assert sha(additional_path)==record['sha256']
  original=read(original_path)['features'];merged={f['id']:f for f in original};assert len(original)==len(merged)
  shared=[];added=[];annotations=[]
  for feature in read(additional_path)['features']:
   sid=feature['id'];previous=merged.get(sid)
   if previous is not None:
    assert previous['geometry']==feature['geometry'],(layer,sid,'geometry differs')
    before=dict(previous['properties']);after=dict(feature['properties'])
    # extract.py added this exact local annotation; it is not an OSM tag.
    if before.get('geometry_verified')=='source-fidelity only' and 'geometry_verified' not in after:
     annotations.append({'id':sid,'retained_annotation':before.pop('geometry_verified')})
    assert before==after,(layer,sid,'source attributes differ')
    shared.append(sid)
   else:merged[sid]=feature;added.append(sid)
  path=source/(layer+'.geojson');path.write_text(json.dumps({'type':'FeatureCollection','features':list(merged.values())},separators=(',',':')))
  layers[layer]={'accepted_records':len(original),'merged_unique_records':len(merged),'added_ids':added,'shared_ids':shared,'retained_local_annotations':annotations,'accepted_sha256':sha(original_path),'merged_sha256':sha(path),'bytes':path.stat().st_size}
 (experiment/'scope-projected.json').write_text(json.dumps(mapping(scope)))
 config={'id':region_id,'crs':'EPSG:32644','source':str(source.relative_to(ROOT)),'output':str((experiment/'world').relative_to(ROOT)),'validation':str((experiment/'validation').relative_to(ROOT)),'scope':str((experiment/'scope-projected.json').relative_to(ROOT)),'bbox':proposal['proposed_bbox_wgs84'],'acquired':acquisition['acquired_utc'],'snapshot':acquisition['snapshot'],'source_sha256':acquisition['source_sha256'],'selected':selected}
 (experiment/'config.json').write_text(json.dumps(config,indent=2))
 report={'status':'isolated merged source only; no accepted runtime coverage added','config':config,'layers':layers,'accepted_scope_area_km2':old_scope.area/1e6,'additional_area_km2':extra.area/1e6,'proposed_scope_area_km2':scope.area/1e6,'selected_cell_coverage_km2':coverage.area/1e6,'baseline_manifest_sha256':sha(manifest_path),'baseline_profile_sha256':sha(master/'road-profiles.json.gz'),'processing_seconds':time.monotonic()-start}
 (audit/'source-merge.json').write_text(json.dumps(report,indent=2))
 print(json.dumps({**{k:v for k,v in report.items() if k not in ['layers','config']},'layers':{k:{**v,'added_ids':len(v['added_ids']),'shared_ids':len(v['shared_ids'])} for k,v in layers.items()}},indent=2))
 assert sha(manifest_path)==acquisition['baseline_manifest_sha256']
def main():prepare()
if __name__=='__main__':main()

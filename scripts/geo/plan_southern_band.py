"""Measure a named, isolated southern acquisition before extracting source data."""
import json,hashlib,math,re,argparse
from collections import Counter
from datetime import datetime,timezone
from shapely.geometry import shape,box,mapping
from shapely.ops import transform
from pyproj import Transformer
from pipeline_scope import ROOT,PROJECT,settings
read=lambda p:json.loads(p.read_text())
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def plan(identifier,bbox):
 assert re.fullmatch(r"south-[0-9]{2}",identifier),"Use a stable south-NN acquisition identifier"
 assert len(bbox)==4 and 77<bbox[0]<bbox[2]<82 and 8<bbox[1]<bbox[3]<14
 destination=ROOT/"data/chennai/expansion"/identifier/"proposal.json"
 if destination.exists():raise FileExistsError(f"Preserve the existing proposal: {destination}")
 c=settings();assert not c['candidate'];M=c['source'];O=ROOT/'data/chennai/expansion'/identifier;O.mkdir(parents=True,exist_ok=True);inverse=Transformer.from_crs(32644,4326,always_xy=True).transform;master=transform(PROJECT.transform,shape(read(M/'boundary.geojson')['features'][0]['geometry']));band=transform(PROJECT.transform,box(*bbox)).intersection(master);extra=band.difference(c['scope']);proposed=c['scope'].union(extra);assert extra.is_valid and extra.area>0 and extra.difference(master).area<1e-6;manifest=read(c['output']/'manifest.json');current={s['id'] for s in manifest['sectors']};master_ids={f['id'] if 'id' in f else f['properties']['id'] for f in read(M/'sector-index.geojson')['features']};a,b,x,y=extra.bounds;cells=[];details=[]
 for ix in range(math.floor(a/2000),math.ceil(x/2000)):
  for iy in range(math.floor(b/2000),math.ceil(y/2000)):
   cell=box(ix*2000,iy*2000,(ix+1)*2000,(iy+1)*2000);area=cell.intersection(extra).area
   if area<.001:continue
   sid=f'utm44-{ix}-{iy}';assert sid in master_ids;cells.append(sid);details.append({'id':sid,'bounds':list(cell.bounds),'additional_area_km2':area/1e6,'previously_loaded':sid in current,'proposed_area_km2':cell.intersection(proposed).area/1e6})
 roads=[];classes=Counter();length=0;index=read(M/'coastal-roads/index.json')
 for part in index['files']:
  for f in read(M/'coastal-roads'/part['path'])['features']:
   line=shape(f['geometry']);a,b,x,y=line.bounds
   if x<bbox[0]-.001 or a>bbox[2]+.001 or y<bbox[1]-.001 or b>bbox[3]+.001:continue
   g=transform(PROJECT.transform,line);visible=g.intersection(extra)
   if visible.length>.001:roads.append(f['id']);length+=visible.length;classes[f['properties'].get('highway','unknown')]+=1
 routes=[]
 for f in read(M/'measured-routes.geojson')['features']:
  routes.append({'name':f['properties']['name'],'length_inside_additional_scope_m':transform(PROJECT.transform,shape(f['geometry'])).intersection(extra).length,'status':'Portion of the preserved source-tag-preferred route candidate, not canonical route certification or traffic permission.'})
 out={'id':identifier,'status':'isolated acquisition proposal; no new runtime coverage','created_utc':datetime.now(timezone.utc).isoformat(),'baseline_manifest_sha256':sha(c['output']/'manifest.json'),'baseline_catalogue_sha256':sha(M/'runtime-catalogue.json'),'source_crs':'EPSG:4326','projected_crs':'EPSG:32644','selection_bbox_wgs84':bbox,'cells':cells,'cell_details':details,'new_loading_cells':sum(sid not in current for sid in cells),'replacement_loading_cells':sum(sid in current for sid in cells),'existing_runtime_cells':len(current),'proposed_runtime_cells':len(current|set(cells)),'existing_scope_area_km2':c['scope'].area/1e6,'additional_area_km2':extra.area/1e6,'proposed_scope_area_km2':proposed.area/1e6,'additional_bbox_wgs84':list(transform(inverse,extra).bounds),'proposed_bbox_wgs84':list(transform(inverse,proposed).bounds),'geometry':mapping(proposed),'additional_geometry':mapping(extra),'geometry_method':f'Separately project the {bbox[0]}–{bbox[2]} E / {bbox[1]}–{bbox[3]} N acquisition band, intersect the existing master study envelope and subtract accepted coverage. Exact projected union preserves previous scope. The band is a processing batch, not the final OMR/ECR boundary or a coastline.','preliminary_road_counts':{'source':'Complete preserved coastal drive-class extract from the same pinned PBF; acquisition will independently check coverage','unique_ways':len(set(roads)),'inside_length_m':length,'classes':dict(classes),'way_ids':sorted(set(roads))},'route_candidate_portions':routes,'processing_cost_evidence':{'regional_source_already_local_bytes':559734057,'previous_all_layer_scan_seconds':399.186726,'expected_scan':'Another sequential all-layer PBF scan; timing is not proportional to selected area.','expected_generation':'Unmeasured until feature counts are acquired; previous 35-cell nominal generation was 38.671 seconds and final ribbon generation was 54.28 seconds.','runtime':'Resident-cell presets remain bounded; candidate payload, mesh, frame-time and heap costs must be measured before promotion.'},'acceptance_steps':['Acquire all ten layers from pinned source, preserving IDs/nodes/tags and provenance.','Verify source overlap, complete source road lengths, exact scope and matched references.','Generate isolated cells; preserve accepted profiles outside changed cells and validate all shared-covered seams.','Run actual mesh/slope/terrain/coverage and matched browser comparisons; inspect failures.','Test production integration only after sealed candidate/rollback and retained-cell hashes exist.']}
 (O/'proposal.json').write_text(json.dumps(out,indent=2));(O/'additional-scope-projected.geojson').write_text(json.dumps({'type':'Feature','properties':{'crs':'EPSG:32644','status':out['status']},'geometry':mapping(extra)}));print(json.dumps({k:out[k] for k in ['cells','new_loading_cells','replacement_loading_cells','additional_area_km2','proposed_scope_area_km2','proposed_runtime_cells','route_candidate_portions']},indent=2));print('Preliminary road ways/length',len(set(roads)),length)
if __name__=='__main__':
 parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('identifier');parser.add_argument('bbox',nargs=4,type=float,metavar='W_S_E_N');args=parser.parse_args();plan(args.identifier,args.bbox)

"""Do not mistake a second distributor of OSM for independent confirmation."""
import json,hashlib,re
from collections import Counter
from pathlib import Path
from shapely.geometry import shape,box
from shapely.ops import transform
from shapely.strtree import STRtree
from pipeline_scope import ROOT,PROJECT
from footprint_screening import provenance
read=lambda p:json.loads(p.read_text())
def main():
 ref=ROOT/'data/chennai/references/south-01-buildings';V=ROOT/'data/chennai/validation/southern-conflicts';O=ROOT/'public/world/footprint-conflicts/south-01';acq=read(ref/'acquisition.json');source=ref/'overture.geojson';assert hashlib.sha256(source.read_bytes()).hexdigest()==acq['sha256'];review=read(V/'priority-review.json');assert hashlib.sha256((ROOT/'public/world/manifest.json').read_bytes()).hexdigest()==review['runtime_manifest_sha256'];fs=read(source)['features'];geos=[transform(PROJECT.transform,shape(f['geometry'])) for f in fs];tree=STRtree(geos);coverage=transform(PROJECT.transform,box(*acq['bbox']));buildings={f['id']:f for f in read(ROOT/'data/chennai/master/buildings.geojson')['features']};cases=[]
 for case in review['cases']:
  bid=case['id'];target=transform(PROJECT.transform,shape(buildings[bid]['geometry']));window=box(*case['metadata']['map_bounds']);rows=[]
  for j in tree.query(window,predicate='intersects'):
   j=int(j);f=fs[j];g=geos[j];kind,confidence=provenance(f['properties']);area=g.intersection(target).area;sources=f['properties']['sources'];matches=[]
   for s in sources:
    match=re.fullmatch(r'([wr]\d+)@(\d+)',s.get('record_id','')) if s.get('dataset')=='OpenStreetMap' else None
    if match:
     wid=match.group(1);present=wid in buildings;m={'source_id':wid,'reference_version':int(match.group(2)),'present_in_installed_source':present}
     if present:
      current=transform(PROJECT.transform,shape(buildings[wid]['geometry']));m.update(current_geometry_deviation_m=g.hausdorff_distance(current),current_source_area_m2=current.area)
     matches.append(m)
   rows.append({'id':f['id'],'lineage':kind,'confidence':confidence,'target_overlap_m2':area,'target_overlap_fraction':area/target.area,'window_overlap_m2':g.intersection(window).area,'sources':sources,'osm_identity_checks':matches})
  targetrows=[r for r in rows if r['target_overlap_m2']>1e-6];machine=[r for r in targetrows if r['lineage']=='machine-detected'];uncovered=target.difference(coverage).area
  finding='Outside acquired reference bounds; absence is not evidence of an absent building.' if uncovered>target.area*.999 else 'Intersecting records reuse OSM. Nearby machine detections do not independently validate the conflicting footprint or clearance.' if not machine else 'Intersecting machine detections are unverified, dated reference evidence; physical validation remains pending.'
  result={'id':bid,'finding':finding,'target_area_m2':target.area,'target_reference_coverage_fraction':target.intersection(coverage).area/target.area,'window_reference_coverage_fraction':window.intersection(coverage).area/window.area,'target_positive_area_records':len(targetrows),'target_lineage_counts':dict(Counter(r['lineage'] for r in targetrows)),'window_lineage_counts':dict(Counter(r['lineage'] for r in rows)),'records':sorted(rows,key=lambda r:(-r['target_overlap_m2'],r['id']))};cases.append(result);print(bid,result['target_lineage_counts'],round(result['target_reference_coverage_fraction'],3),flush=True)
 result={'source':acq,'source_path':str(source.relative_to(ROOT)),'runtime_manifest_sha256':review['runtime_manifest_sha256'],'case_count':len(cases),'fully_covered_targets':sum(c['target_reference_coverage_fraction']>1-1e-8 for c in cases),'outside_reference_targets':sum(c['target_reference_coverage_fraction']<1e-8 for c in cases),'targets_with_intersecting_machine_detections':sum(c['target_lineage_counts'].get('machine-detected',0)>0 for c in cases),'physical_conflicts_resolved':0,'method':'Projected positive-area overlap (>1e-6 m²), same target windows as source/WebGL review. Full provider lineage retained; OSM reuse compared to installed master geometry. Reference coverage checked before interpreting absence.','limits':['Overture distributes/conflates multiple upstream sources; reused OSM is not independent validation.','No intersecting ML records in this acquired merged extract does not prove raw upstream detections are absent.','Acquisition timestamp/release are not imagery capture dates. Per-source update/version dates retained; physical currency remains unverified.','No accepted coordinates, IDs, source topology or meshes changed.'],'cases':cases}
 for p in [V/'reference-lineage.json',O/'reference-lineage.json']:p.write_text(json.dumps(result,indent=2))
 print({k:v for k,v in result.items() if k not in ['source','cases','limits','method']})
if __name__=='__main__':main()

"""Optional inference preview. OSM source/runtime payloads are never modified."""
import json,hashlib
from pathlib import Path
from collections import Counter
from shapely.geometry import shape,box,Polygon
from shapely.ops import transform,unary_union
from shapely.strtree import STRtree
from pyproj import Transformer
R=Path(__file__).resolve().parents[2];A=R/'data/chennai/references/south-01-buildings/audit';O=R/'public/world/inferred/south-01';V=R/'data/chennai/validation/inferred-south-01';O.mkdir(parents=True,exist_ok=True);V.mkdir(parents=True,exist_ok=True)
def read(p):return json.loads(p.read_text())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def polys(g):
 if g.geom_type=='Polygon':yield g
 elif hasattr(g,'geoms'):
  for p in g.geoms:yield from polys(p)
def main():
 m=read(R/'public/world/manifest.json');baseline=sha(R/'public/world/manifest.json');audit=read(A/'metrics.json');assert sha(A/'screened-candidates.geojson')==audit['screened_candidates_sha256']
 fs=read(A/'screened-candidates.geojson')['features'];P=Transformer.from_crs(4326,32644,always_xy=True).transform;region=transform(P,box(*audit['bbox']));gs=[transform(P,shape(f['geometry'])).intersection(region) for f in fs];tree=STRtree(gs)
 # The initial reference screen permits sub-0.5m² overlap noise. The pilot
 # tightens this to no measurable overlap (>1e-6m²) before mesh quantisation.
 rejected={i:'mapped overlap below audit threshold' for i,f in enumerate(fs) if any(v>1e-6 for v in f['properties']['polam_screening']['overlap_area_m2'].values())}
 for i,g in enumerate(gs):
  for j in tree.query(g,predicate='intersects'):
   if j>i and g.intersection(gs[int(j)]).area>1e-6:rejected[i]=rejected[int(j)]='overlap with another screened footprint'
 for i,g in enumerate(gs):
  if g.is_empty or g.area<=1e-8:rejected[i]='no polygon area inside exact projected acquisition scope'
 accepted=set(range(len(fs)))-set(rejected);rows=[];represented=set();max_dev=0;missing=0;sectors={};fragments=0
 for s in m['sectors']:
  cell=box(*s['bounds']);ox,oy=s['origin'];items=[]
  for i in tree.query(cell,predicate='intersects'):
   i=int(i)
   if i not in accepted:continue
   source=gs[i].intersection(cell)
   for g in polys(source):
    if g.area<=1e-8:continue
    rings=[[[round(x-ox,3),round(oy-y,3)] for x,y in ring.coords] for ring in [g.exterior,*g.interiors]]
    actual=Polygon([(ox+x,oy-z) for x,z in rings[0]], [[(ox+x,oy-z) for x,z in ring] for ring in rings[1:]])
    if not actual.is_valid:raise ValueError(f'Quantised candidate invalid: {fs[i]["id"]}')
    delta=g.hausdorff_distance(actual);max_dev=max(max_dev,delta);missing+=g.difference(actual.buffer(.002)).area
    assert delta<.001
    props=fs[i]['properties'];items.append({'id':fs[i]['id'],'rings':rings,'height':6,'height_source':'illustrative constant; not surveyed or source height','confidence':props['polam_screening']['confidence'],'sources':props['sources']});represented.add(i)
  if not items:continue
  path=O/(s['id']+'.json');path.write_text(json.dumps({'id':s['id'],'origin':s['origin'],'bounds':s['bounds'],'provenance':'machine-detected candidate; not independently verified','buildings':items},separators=(',',':')));sectors[s['id']]={'bytes':path.stat().st_size,'sha256':sha(path),'fragments':len(items)};fragments+=len(items)
 assert represented==accepted,(len(represented),len(accepted));assert missing<1e-6
 index={'version':1,'crs':'EPSG:32644','scale_m_per_unit':1,'sector_size_m':2000,'sectors':sectors,'source_audit_sha256':sha(A/'screened-candidates.geojson'),'unique_candidates':len(accepted),'fragments':fragments,'height_m':6,'height_status':'illustrative constant; not source height','status':'optional inferred-footprint preview, not accepted OSM or independently verified buildings','attribution':'Overture Maps Foundation; Google Open Buildings (CC BY 4.0); Overture buildings theme ODbL-1.0','attribution_url':'https://docs.overturemaps.org/attribution/','reference_release':'2026-10-21.0','default_enabled':False}
 (O/'manifest.json').write_text(json.dumps(index,separators=(',',':')))
 report={'source_candidates':len(fs),'pilot_candidates':len(accepted),'rejected_after_stricter_overlap_screen':[{ 'id':fs[i]['id'],'reason':why} for i,why in rejected.items()],'sectors':len(sectors),'fragments':fragments,'max_projected_boundary_deviation_m':max_dev,'missing_area_beyond_2mm_m2':missing,'payload_bytes':sum(s['bytes'] for s in sectors.values()),'accepted_world_manifest_sha256':baseline,'source_dataset_sha256':index['source_audit_sha256'],'note':'Transport geometry compared to ML source only; physical correctness/recall and six-metre illustrative heights are not certified.'}
 assert sha(R/'public/world/manifest.json')==baseline
 (V/'generation.json').write_text(json.dumps(report,indent=2));print(json.dumps({k:v for k,v in report.items() if k!='rejected_after_stricter_overlap_screen'},indent=2))
if __name__=='__main__':main()

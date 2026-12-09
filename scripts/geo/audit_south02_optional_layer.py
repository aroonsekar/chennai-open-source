"""Check retained optional footprint payloads against newly acquired mapped data.
No source or optional payload is edited; all candidate detections stay unverified.
"""
import json
from shapely.geometry import Polygon,shape
from shapely.ops import transform
from shapely.strtree import STRtree
from pipeline_scope import ROOT,PROJECT
from ribbon_profiles import width

def main(identifier='south-02'):
 assert __import__('re').fullmatch(r'south-[0-9]{2}',identifier)
 A=ROOT/'data/chennai/expansion'/identifier;merge=json.loads((A/'audit/source-merge.json').read_text());O=ROOT/'public/world/inferred/south-01';index=json.loads((O/'manifest.json').read_text());new={}
 for layer in ['roads','buildings','water','parks']:
  ids=set(merge['layers'][layer]['added_ids']);items=[]
  for f in json.loads((ROOT/'data/chennai/experiments'/identifier/'source'/f'{layer}.geojson').read_text())['features']:
   if f['id'] not in ids:continue
   g=transform(PROJECT.transform,shape(f['geometry']))
   if layer=='roads':g=g.buffer(width(f['properties'])/2,cap_style=1,join_style=1,quad_segs=3)
   items.append((f['id'],g))
  new[layer]=(items,STRtree([g for _,g in items]))
 overlaps=[];fragments=0
 for sid in index['sectors']:
  data=json.loads((O/f'{sid}.json').read_text());ox,oy=data['origin']
  for item in data['buildings']:
   rings=item['rings'];g=Polygon([(ox+x,oy-z) for x,z in rings[0]], [[(ox+x,oy-z) for x,z in ring] for ring in rings[1:]]);fragments+=1
   for layer,(items,tree) in new.items():
    for i in tree.query(g,predicate='intersects'):
     source_id,source=items[int(i)];area=g.intersection(source).area
     if area>1e-6:overlaps.append({'sector':sid,'candidate':item['id'],'layer':layer,'source_id':source_id,'overlap_m2':area})
 report={'fragments_checked':fragments,'new_source_counts':{k:len(v[0]) for k,v in new.items()},'new_overlaps_above_1e_6_m2':overlaps,'scope':'Only new mapped-source overlap regression for the unchanged optional machine-detected preview. Heights remain illustrative and physical footprint verification remains pending.'}
 (ROOT/'data/chennai/expansion'/identifier/'profiles/optional-overlap-regression.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2));assert not overlaps
if __name__=='__main__':main()

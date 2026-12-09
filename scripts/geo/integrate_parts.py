"""Apply mapped building parts as a visual layer, retaining untouched base source footprints."""
import json,hashlib
from pathlib import Path
from collections import Counter
from shapely.geometry import shape,box,Polygon
from shapely.ops import transform,unary_union
from shapely import make_valid
from shapely.strtree import STRtree
from pyproj import Transformer
from building_geometry import replace_with_parts
from parameters import building_height,length,number
R=Path(__file__).resolve().parents[2];O=R/'public/world';M=R/'data/chennai/master';V=R/'data/chennai/validation';P=Transformer.from_crs(4326,32644,always_xy=True);core=transform(P.transform,box(80.18,12.9,80.32,13.12));manifest=json.loads((O/'manifest.json').read_text());parts=[]
for f in json.loads((M/'building-parts.geojson').read_text())['features']:
 g=make_valid(transform(P.transform,shape(f['geometry']))).intersection(core)
 if not g.is_empty:parts.append((g,f['properties']))
def polys(g):
 if g.geom_type=='Polygon':return [g]
 return [p for c in getattr(g,'geoms',[]) for p in polys(c)]
def rings(p,ox,oy):return [[[round(x-ox,3),round(oy-y,3)] for x,y in r.coords] for r in [p.exterior,*p.interiors]]
def from_rings(rr,ox,oy):return Polygon([(ox+x,oy-z) for x,z in rr[0]], [[(ox+x,oy-z) for x,z in r] for r in rr[1:]])
pt=STRtree([g for g,p in parts]);reports=[];maxdev=0;represented=set();affected=[];sources=Counter()
for s in manifest['sectors']:
 file=O/(s['id']+'.json');data=json.loads(file.read_text());data.pop('buildingParts',None);data.pop('buildingCuts',None);ox,oy=data['origin'];tile=box(*data['bounds']).intersection(core);selected=[parts[int(i)] for i in pt.query(tile,predicate='intersects')]
 if not selected:continue
 affected.append(s['id']);base=[from_rings(b['rings'],ox,oy) for b in data['buildings']];tree=STRtree(base);cuts={};out=[]
 for g,p in selected:
  c=g.intersection(tile);ps=polys(c)
  if not ps:continue
  parent_indices=[]
  for j in tree.query(c,predicate='intersects'):
   j=int(j)
   if c.intersection(base[j]).area/c.area>.95:parent_indices.append(j)
  h,why=building_height(p)
  if why=='type-inferred' and parent_indices:h=max(data['buildings'][j]['height'] for j in parent_indices);why='parent-height-inferred'
  bottom=length(p.get('min_height'),0) or number(p.get('building:min_level',p.get('min_level')),0)*3.2
  if bottom>=h:raise ValueError('Invalid part height '+p['osm_id'])
  for j in parent_indices:cuts.setdefault(str(j),[]).append(c)
  for poly in ps:
   rr=rings(poly,ox,oy);rebuilt=from_rings(rr,ox,oy);maxdev=max(maxdev,poly.hausdorff_distance(rebuilt));out.append({'id':p['osm_id'],'rings':rr,'height':h,'min_height':bottom,'height_source':why,'type':p.get('building:part'),'name':p.get('name:en',p.get('name')),'color_index':int(hashlib.md5(p['osm_id'].encode()).hexdigest()[:4],16)%6});represented.add(p['osm_id']);sources[why]+=1
  reports.append({'sector':s['id'],'id':p['osm_id'],'height_m':h,'height_source':why,'min_height_m':bottom,'parent_ids':[data['buildings'][j]['id'] for j in parent_indices],'source_area_m2':c.area,'represented_area_m2':sum(from_rings(rings(p,ox,oy),ox,oy).area for p in ps)})
 data['buildingCuts']={j:[rings(p,ox,oy) for p in polys(replace_with_parts(base[int(j)],gs)) if from_rings(rings(p,ox,oy),ox,oy).area>.000001] for j,gs in cuts.items()};data['buildingParts']=out
 # The raw base layer remains available for source-ID coverage and footprint debugging.
 raw=json.dumps(data,separators=(',',':'));file.write_text(raw);s['bytes']=len(raw.encode());s['building_parts']=len(out)
(O/'manifest.json').write_text(json.dumps(manifest,separators=(',',':')))
report={'source_parts':len(parts),'represented_unique_parts':len(represented),'missing_ids':sorted(set(p['osm_id'] for g,p in parts)-represented),'affected_sectors':affected,'max_part_hausdorff_m':maxdev,'height_provenance_sector_parts':dict(sources),'note':'Base footprints are retained unchanged. For ordinary 3D rendering, footprints of associated parts replace overlapping outline volumes; leftover outline areas retain base height. Flat comparisons show the union of base and part footprints. Heights without tags/levels inherit parent height where available. No facade position or survey-height claim.','parts':reports};(V/'building-parts.json').write_text(json.dumps(report,indent=2));print(json.dumps({k:v for k,v in report.items() if k!='parts'},indent=2))
assert len(represented)==len(parts) and maxdev<.001

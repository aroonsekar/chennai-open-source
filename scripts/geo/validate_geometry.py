"""Independent source-to-output road geometry audit; not a renderer self-score."""
import json
from pathlib import Path
from collections import defaultdict
from shapely.geometry import shape,box,LineString
from shapely.ops import transform,unary_union
from pyproj import Transformer
from pipeline_scope import settings
config=settings();p=Transformer.from_crs(4326,32644,always_xy=True).transform;root=config['output'];manifest=json.load(open(root/'manifest.json'));core=config['scope'].intersection(unary_union([box(*s['bounds']) for s in manifest['sectors']]));generated=defaultdict(list)
for s in manifest['sectors']:
 d=json.load(open(root/(s['id']+'.json')));ox,oy=d['origin']
 for line in d['lines']:
  if line['kind']=='roads':generated[line['id']].append(LineString([(ox+x,oy-z) for x,z in line['points']]))
missing=[];max_dev=0;source_length=0;missing_length=0;expected=set();deviations=[]
for f in json.load(open(config['source']/'roads.geojson'))['features']:
 g=transform(p,shape(f['geometry'])).intersection(core)
 if g.length<.001:continue
 expected.add(f['id']);source_length+=g.length
 if f['id'] not in generated:missing.append(f['id']);missing_length+=g.length;continue
 rebuilt=unary_union(generated[f['id']]);dev=g.hausdorff_distance(rebuilt);max_dev=max(max_dev,dev);missing_length+=g.difference(rebuilt.buffer(.002)).length
 if dev>.002:deviations.append({'id':f['id'],'hausdorff_m':dev})
r={'expected_way_ids':len(expected),'represented_way_ids':len(generated),'missing_way_ids':missing,'unexpected_way_ids':sorted(set(generated)-expected),'source_road_length_m':source_length,'missing_length_beyond_2mm_m':missing_length,'represented_length_percent':100*(1-missing_length/source_length),'max_centreline_hausdorff_m':max_dev,'above_tolerance':deviations,'scope':'Source fidelity only. OSM physical completeness/road widths and vertical bridge design are separate concerns.'};(config['validation']/'road-geometry.json').write_text(json.dumps(r,indent=2));print(json.dumps(r,indent=2)[:2500])

assert not missing and not r["unexpected_way_ids"] and not deviations and missing_length < .01, "Candidate road geometry requires investigation"

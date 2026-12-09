"""Apply source minimum heights and open-roof semantics without moving footprints."""
import json,hashlib
from pathlib import Path
from parameters import building_clearance
R=Path(__file__).resolve().parents[2];O=R/'public/world';V=R/'data/chennai/validation';source={f['id']:f['properties'] for f in json.load(open(R/'data/chennai/master/buildings.geojson'))['features']};manifest=json.load(open(O/'manifest.json'));rows=[];sectors=[]
for s in manifest['sectors']:
 p=O/(s['id']+'.json');d=json.load(open(p));changed=False
 for b in d['buildings']:
  tags=source[b['id']];values=building_clearance(tags,b['height'])
  if not values:continue
  before=json.dumps(b['rings']);b.update(values);assert before==json.dumps(b['rings'])
  rows.append({'id':b['id'],'sector':s['id'],'height':b['height'],'height_source':b['height_source'],**values});changed=True
 if changed:
  raw=json.dumps(d,separators=(',',':'));p.write_text(raw);s['bytes']=len(raw.encode());sectors.append(s['id'])
(O/'manifest.json').write_text(json.dumps(manifest,separators=(',',':')))
report={'unique_footprints':len(set(r['id'] for r in rows)),'explicit_clearance_ids':sorted(set(r['id'] for r in rows if r['min_height_source']=='min_height tag')),'inferred_roof_ids':sorted(set(r['id'] for r in rows if r['min_height_source']=='roof-plate-inferred')),'affected_sectors':sectors,'footprint_changes':0,'note':'Mapped roofs are open-sided plates, not solid buildings. Untagged roof thickness 0.3 m and untagged height remain artistic inferences; support positions and surveyed clearances are not claimed. Explicit source bottom/top heights take precedence.','rows':rows}
(V/'building-clearance.json').write_text(json.dumps(report,indent=2));print(json.dumps({k:v for k,v in report.items() if k not in ['rows','inferred_roof_ids']},indent=2))

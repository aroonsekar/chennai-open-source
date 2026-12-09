"""Public OSM way history evidence. Never update the frozen runtime from live data."""
import json,hashlib,urllib.request,concurrent.futures
from pathlib import Path
from datetime import datetime,timezone
R=Path(__file__).resolve().parents[2];V=R/'data/chennai/validation/southern-conflicts';O=R/'data/chennai/references/southern-conflicts/history'
read=lambda p:json.loads(p.read_text())
def main():
 O.mkdir(parents=True,exist_ok=True)
 rows=[r for r in read(V/'building-road-conflicts.json') if r['priority_review']];wet=read(V/'building-water-conflicts.json')
 ids={r['building_id'] for r in rows+wet}|{m['road_id'] for r in rows for m in r['matches']}|{r['water_id'] for r in wet}
 def fetch(w):
  dest=O/(w+'.json')
  if dest.exists():return {'id':w,'versions':len(read(dest)['versions']),'cached':True}
  url=f'https://api.openstreetmap.org/api/0.6/way/{w[1:]}/history.json'
  with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'PolamRight-geographic-source-audit/0.1'}),timeout=45) as response:raw=response.read()
  data=json.loads(raw)
  # Contributor identities are unnecessary; retain version, changeset, tags and node IDs.
  versions=[{k:e[k] for k in ['id','version','timestamp','changeset','visible','nodes','tags'] if k in e} for e in data['elements']]
  record={'url':url,'acquired_utc':datetime.now(timezone.utc).isoformat(),'response_sha256':hashlib.sha256(raw).hexdigest(),'attribution':'© OpenStreetMap contributors; ODbL-1.0','scope':'Live public way history, may postdate pinned runtime. Node references alone do not reconstruct historical coordinate positions. Contributor identities omitted. No runtime mutation.','versions':versions}
  dest.write_text(json.dumps(record,indent=2));return {'id':w,'versions':len(versions),'cached':False}
 results=[];errors=[]
 with concurrent.futures.ThreadPoolExecutor(max_workers=3) as executor:
  futures={executor.submit(fetch,w):w for w in sorted(ids)}
  for future in concurrent.futures.as_completed(futures):
   try:results.append(future.result());print(results[-1],flush=True)
   except Exception as e:errors.append({'id':futures[future],'error':str(e)})
 report={'requested_ways':len(ids),'acquired_ways':len(results),'errors':errors,'ways':sorted(results,key=lambda x:x['id'])};(O/'acquisition.json').write_text(json.dumps(report,indent=2));assert not errors,errors
if __name__=='__main__':main()

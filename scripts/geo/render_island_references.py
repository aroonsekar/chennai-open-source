"""North-up, metre-scaled current-source maps for the connectivity review."""
import json,xml.etree.ElementTree as ET
from pathlib import Path
from PIL import Image,ImageDraw
from pyproj import Transformer
R=Path(__file__).resolve().parents[2];D=R/'data/chennai/references/road-islands';V=R/'data/chennai/validation';P=Transformer.from_crs(4326,32644,always_xy=True)
components={c['component']:set(c['way_ids']) for c in json.load(open(V/'road-components.json'))};review=json.load(open(V/'road-island-reference-review.json'))
for c in review['components']:
 id=c['component'];meta=json.load(open(D/f'component-{id}.json'));xmin,ymin=P.transform(*meta['bbox'][:2]);xmax,ymax=P.transform(*meta['bbox'][2:]);span=max(xmax-xmin,ymax-ymin);cx=(xmin+xmax)/2;cy=(ymin+ymax)/2;bounds=[cx-span/2,cy-span/2,cx+span/2,cy+span/2];size=768
 def px(p):return ((p[0]-bounds[0])/span*size,(bounds[3]-p[1])/span*size)
 root=ET.parse(D/f'component-{id}.osm').getroot();nodes={int(n.attrib['id']):P.transform(float(n.attrib['lon']),float(n.attrib['lat'])) for n in root.findall('node')};im=Image.new('RGB',(size,size+54),'#f1ecdd');draw=ImageDraw.Draw(im);ways=[]
 for w in root.findall('way'):
  tags={t.attrib['k']:t.attrib['v'] for t in w.findall('tag')};ns=[int(n.attrib['ref']) for n in w.findall('nd')]
  if not all(n in nodes for n in ns):continue
  points=[px(nodes[n]) for n in ns];wayid='w'+w.attrib['id'];ways.append((wayid,tags,points))
  if tags.get('building') and ns[0]==ns[-1]:draw.polygon(points,fill='#d9cbb9')
 for wayid,tags,points in ways:
  if 'highway' not in tags:continue
  color='#b4b9ad' if tags['highway'] in ['path','footway','steps','cycleway'] else '#6e7d77';width=3
  if tags['highway']=='construction':color='#c49432';width=5
  if wayid in components[id]:color='#b04d44';width=6
  draw.line(points,fill=color,width=width)
  if wayid in components[id]:
   for point in [points[0],points[-1]]:draw.ellipse([point[0]-4,point[1]-4,point[0]+4,point[1]+4],fill='#b04d44')
 draw.rectangle([0,size,size,size+54],fill='#fff8e8');draw.text((12,size+8),f'Component {id} | north up | {span/size:.3f} m/pixel | EPSG:32644',fill='#31594d');draw.text((12,size+26),'Red: isolated source roads | Ochre: construction | Grey: other highways',fill='#31594d');draw.text((size-180,8),'N ^   OSM / ODbL',fill='#31594d')
 im.save(D/f'component-{id}.png');meta['reference_render']={'bounds_utm':bounds,'metres_per_pixel':span/size,'orientation':'north-up','map_pixels':[768,768],'legend_pixels':54,'note':'Connectivity reference only. It includes non-driveable construction/pedestrian source ways; not a comparison against accepted driving-road geometry.'};(D/f'component-{id}.json').write_text(json.dumps(meta,indent=2))
print('Rendered seven source connectivity references')
# A separate source-review gallery; these are not paired 3D comparisons.
import shutil
out=R/'public/world/road-review';out.mkdir(exist_ok=True)
proof=json.load(open(V/'road-island-snapshot-review.json'));rows=[]
for c in proof['components']:
 id=c['component'];shutil.copy(D/f'component-{id}.png',out/f'component-{id}.png');shutil.copy(D/f'component-{id}.json',out/f'component-{id}.json')
 links=' '.join(f'<a href="https://www.openstreetmap.org/way/{id[1:]}">{id}</a>' for id in c['pinned_shared_node_path'])
 rows.append(f'<article><h2>Component {id}</h2><p>{c["classification"]}</p><a href="component-{id}.png"><img src="component-{id}.png" loading="lazy"></a><p>{links}</p><a href="component-{id}.json">Source/bounds/scale metadata</a></article>')
(out/'index.html').write_text('<!doctype html><meta charset="utf-8"><link rel="icon" href="data:,"><meta name="viewport" content="width=device-width"><title>Chennai road-source review</title><style>body{font:16px system-ui;background:#f2eddf;color:#31594d;margin:32px;max-width:900px}article{background:#fff8e8;padding:20px;margin:24px 0;border-radius:16px}img{width:100%;max-width:600px}a{color:#33755e}</style><h1>Road connectivity source review</h1><p><a href="/world/topology-review/">Later history review: component 14 and two tunnel endpoints</a></p><p>Six of seven investigated islands connect through source-tagged construction roads. These are excluded from the active driveable graph. The seventh remains unresolved; no geometry was altered.</p><p>Shared-node paths were checked against the pinned 2026-11-14 regional snapshot and current OSM reference. Old opening-date tags do not prove a road has reopened. This is a source explanation, not a statement of current operational access.</p><p>North-up reference maps use recorded bounds/scale. They include construction and walking links, and are separate from the matched 3D source-fidelity comparisons. © OpenStreetMap contributors · <a href="https://www.openstreetmap.org/copyright">ODbL</a>.</p>'+''.join(rows))
(out/'snapshot-review.json').write_text(json.dumps(proof,indent=2))

"""Partition the complete study envelope; planned cells do not imply acquired/rendered detail."""
import json,math
from pathlib import Path
from shapely.geometry import shape,box,mapping
from shapely.ops import transform
from pyproj import Transformer,Proj
R=Path('data/chennai');M=R/'master';P=Transformer.from_crs(4326,32644,always_xy=True);I=Transformer.from_crs(32644,4326,always_xy=True);g=transform(P.transform,shape(json.load(open(M/'boundary.geojson'))['features'][0]['geometry']));built={s['id']:s for s in json.load(open('public/world/manifest.json'))['sectors']};features=[];counts={};areas={};proj=Proj(32644);scale=[]
for ix in range(math.floor(g.bounds[0]/2000),math.floor(g.bounds[2]/2000)+1):
 for iy in range(math.floor(g.bounds[1]/2000),math.floor(g.bounds[3]/2000)+1):
  cell=box(ix*2000,iy*2000,(ix+1)*2000,(iy+1)*2000)
  if not cell.intersects(g):continue
  clip=cell.intersection(g)
  if clip.area<1:continue
  id=f'utm44-{ix}-{iy}';ll=transform(I.transform,cell);lat=ll.centroid.y;lon=ll.centroid.x;band='generated-chennai' if id in built else 'northern-corridors' if lat>=12 else 'cuddalore-delta' if lat>=10 else 'southern-coast';status='generated source geometry; raster/architecture status in comparison atlas' if id in built else 'planned; source PBF retained; detailed extraction pending';features.append({'type':'Feature','id':id,'properties':{'sector_id':id,'status':status,'phase':band,'projected_bounds':list(cell.bounds),'bbox':list(ll.bounds),'origin':[ix*2000,(iy+1)*2000],'scope_area_km2':clip.area/1e6,'generated_scope_area_km2':built.get(id,{}).get('area_km2',0),'pending_scope_area_km2':max(0,clip.area/1e6-built.get(id,{}).get('area_km2',0)),'crs':'EPSG:32644'},'geometry':mapping(ll)});counts[band]=counts.get(band,0)+1;areas[band]=areas.get(band,0)+clip.area/1e6;scale.append(proj.get_factors(lon,lat).meridional_scale)
(M/'sector-index.geojson').write_text(json.dumps({'type':'FeatureCollection','features':features},separators=(',',':')))
report={'sectors':len(features),'generated_sectors':len(built),'planned_sectors':len(features)-len(built),'partial_generated_edge_cells':sum(f['properties']['pending_scope_area_km2']>.000001 for f in features if f['id'] in built),'generated_area_km2':sum(s['area_km2'] for s in built.values()),'phase_counts':counts,'phase_scope_area_km2':areas,'projected_area_km2':g.area/1e6,'utm_scale_range_at_cell_centres':[min(scale),max(scale)],'note':'Grid polygons are loading envelopes, not invented city/land boundaries. Sparse/coastal cells still require source filtering. Projection scale range is disclosed; long-route distances should be cross-checked geodesically. No rural processing-cost claim extrapolated from dense Chennai.'};(M/'sector-index.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))

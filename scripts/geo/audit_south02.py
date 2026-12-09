"""Independent source coverage and references before south-02 mesh generation."""
import json,hashlib,time
from collections import Counter
from datetime import datetime,timezone
from shapely.geometry import shape,box,mapping
from shapely.ops import transform,polygonize,unary_union
from shapely import union_all
from shapely.strtree import STRtree
from PIL import Image,ImageDraw
from pyproj import Transformer
from pipeline_scope import ROOT,PROJECT,settings
from road_graph import RoadGraph,add_way,lines
from sector_edges import cell_coverage
from coastline import sea_from_coastline
read=lambda p:json.loads(p.read_text())
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def polygons(g):
 if g.is_empty:return []
 if g.geom_type=='Polygon':return [g]
 return [p for child in getattr(g,'geoms',[]) for p in polygons(child)]
def main(identifier='south-02'):
 assert __import__('re').fullmatch(r'south-[0-9]{2}',identifier)
 start=time.monotonic();A=ROOT/'data/chennai/expansion'/identifier;E=ROOT/'data/chennai/experiments'/identifier;O=A/'audit';O.mkdir(exist_ok=True);REF=A/'references';REF.mkdir(exist_ok=True);proposal=read(A/'proposal.json');acq=read(A/'source/acquisition.json');merge=read(O/'source-merge.json');c=settings(E/'config.json');scope=c['scope'];extra=shape(proposal['additional_geometry']);baseline=sha(ROOT/'public/world/manifest.json');assert baseline==acq['baseline_manifest_sha256']==proposal['baseline_manifest_sha256'];assert not acq['errors'] and not acq['invalid_geometries'];assert sha(A/'proposal.json')==acq['proposal_sha256'];inverse=Transformer.from_crs(32644,4326,always_xy=True).transform
 # Recompute from independent acquisition, not the preliminary route inventory.
 roadfeatures=read(A/'source/roads.geojson')['features'];full,clipped=RoadGraph(),RoadGraph();length=0;roadids=[];classes=Counter()
 for f in roadfeatures:
  g=transform(PROJECT.transform,shape(f['geometry']));add_way(full,clipped,f['id'],f['properties']['nodes'],list(g.coords),extra);visible=g.intersection(extra)
  if visible.length>.001:roadids.append(f['id']);length+=visible.length;classes[f['properties']['highway']]+=1
 expected=proposal['preliminary_road_counts'];missing=sorted(set(expected['way_ids'])-set(roadids));unexpected=sorted(set(roadids)-set(expected['way_ids']));delta=length-expected['inside_length_m'];assert not missing and not unexpected and abs(delta)<.001,(missing,unexpected,delta)
 def graph(g):
  components=g.components();return {'components':len(components),'nodes':len(g.parent),'edges':len(g.edges),'largest_component_nodes':len(components[0]['nodes']) if components else 0,'interpretation':'Shared source node IDs only; undirected topology, not driving permission. Clipped edge nodes never invent source junctions.'}
 cells=list(proposal['cell_details']);known={s['id'] for s in cells}
 for sid in sorted(c['selected']-known):
  ix,iy=map(int,sid.split('-')[1:]);bounds=[ix*2000,iy*2000,(ix+1)*2000,(iy+1)*2000];cell=box(*bounds);cells.append({'id':sid,'bounds':bounds,'additional_area_km2':cell.intersection(extra).area/1e6,'previously_loaded':True,'proposed_area_km2':cell.intersection(scope).area/1e6,'reason':'Retained cell touched by measured new source-width support; acquisition unchanged'})
 selected_region=unary_union([box(*s['bounds']) for s in cells]);llbounds=transform(inverse,selected_region).buffer(.001);features={};geos={};trees={}
 for layer,rec in merge['layers'].items():
  path=c['source']/f'{layer}.geojson';assert sha(path)==rec['merged_sha256'];features[layer]=[];geos[layer]=[]
  for f in read(path)['features']:
   raw=shape(f['geometry'])
   if layer!='coastline' and not raw.intersects(llbounds):continue
   g=transform(PROJECT.transform,raw);assert g.is_valid,(layer,f['id']);features[layer].append(f);geos[layer].append(g)
  trees[layer]=STRtree(geos[layer])
 sea=sea_from_coastline(geos['coastline'],scope)
 def raster(bounds,coverage):
  im=Image.new('RGB',(768,768),'#f5f1e7');left,bottom,right,top=bounds;sx=768/(right-left);sy=768/(top-bottom);xy=lambda p:((p[0]-left)*sx,(top-p[1])*sy)
  def paint(g,color):
   mask=Image.new('L',im.size,0);d=ImageDraw.Draw(mask)
   for p in polygons(g.intersection(coverage)):
    d.polygon([xy(v) for v in p.exterior.coords],fill=255)
    for r in p.interiors:d.polygon([xy(v) for v in r.coords],fill=0)
   im.paste(color,(0,0),mask)
  def stroke(g,color,width=1):
   d=ImageDraw.Draw(im)
   for line in lines(g.intersection(coverage)):
    if len(line.coords)>1:d.line([xy(p) for p in line.coords],fill=color,width=width)
  paint(coverage,'#e8e1cb')
  for g in sea:paint(g,'#83b9bd')
  for layer,color in [('water','#83b9bd'),('parks','#a7bd83'),('buildings','#c99e83')]:
   for j in trees[layer].query(coverage,predicate='intersects'):paint(geos[layer][int(j)],color)
  for layer,color in [('roads','#666e68'),('railways','#53647c'),('waterways','#508aa1'),('coastline','#367c99')]:
   for j in trees[layer].query(coverage,predicate='intersects'):stroke(geos[layer][int(j)],color)
  d=ImageDraw.Draw(im)
  for j in trees['landmarks'].query(coverage,predicate='intersects'):
   p=geos['landmarks'][int(j)];x,y=xy((p.x,p.y));d.ellipse((x-2,y-2,x+2,y+2),fill='#b35946')
  return im
 records=[]
 for s in cells:
  sid=s['id'];bounds=s['bounds'];coverage=cell_coverage(scope,bounds);folder=REF/sid;folder.mkdir(exist_ok=True);ids={layer:[features[layer][int(j)]['id'] for j in tree.query(coverage,predicate='intersects')] for layer,tree in trees.items()};raster(bounds,coverage).save(folder/'reference.png')
  metadata={**s,'source':acq['source_url'],'source_snapshot':acq['snapshot'],'source_sha256':acq['source_sha256'],'acquired_utc':acq['acquired_utc'],'reference_created_utc':datetime.now(timezone.utc).isoformat(),'crs':'EPSG:32644','source_crs':'EPSG:4326','bbox':list(transform(inverse,box(*bounds)).bounds),'map_bounds':bounds,'north_up':True,'pixels':[768,768],'metres_per_pixel':2000/768,'attribution':acq['attribution'],'license':acq['license'],'layer_source_ids':ids,'layer_counts':{k:len(v) for k,v in ids.items()},'style':'Source footprints/water/parks, 1px road centrelines, rail/waterway/coast lines and mapped landmark points. This acquisition reference is not a 3D screenshot or inferred-width mesh comparison.','status':'source reference only; generated geometry/architecture not accepted'};(folder/'metadata.json').write_text(json.dumps(metadata,indent=2));records.append(metadata)
 a,b,x,y=selected_region.bounds;span=max(x-a,y-b)+1000;cx,cy=(a+x)/2,(b+y)/2;overview=[cx-span/2,cy-span/2,cx+span/2,cy+span/2];raster(overview,scope.intersection(selected_region)).save(REF/'overview.png');(REF/'overview.json').write_text(json.dumps({'map_bounds':overview,'crs':'EPSG:32644','north_up':True,'pixels':[768,768],'metres_per_pixel':span/768,'source_snapshot':acq['snapshot'],'attribution':acq['attribution'],'license':acq['license'],'source_acquired_utc':acq['acquired_utc']},indent=2))
 report={'status':'source acquisition and matched reference pass; no candidate geometry or runtime integration','source_acquisition_sha256':sha(A/'source/acquisition.json'),'baseline_manifest_sha256':baseline,'source_layer_counts':{k:r['features'] for k,r in acq['files'].items()},'additional_area_km2':extra.area/1e6,'selected_cell_coverage_km2':scope.intersection(selected_region).area/1e6,'unique_positive_length_road_ways':len(roadids),'source_road_length_m':length,'road_classes':dict(classes),'road_inventory_comparison':{'missing_ids':missing,'unexpected_ids':unexpected,'length_difference_m':delta},'full_acquired_road_graph':graph(full),'clipped_additional_road_graph':graph(clipped),'reference_cells':len(records),'source_features_repaired':0,'sea_area_in_additional_scope_km2':sum(g.intersection(extra).area for g in sea)/1e6,'source_processing_seconds':acq['processing_seconds'],'audit_seconds':time.monotonic()-start,'reference_cells_metadata':records,'limits':['All geometry retained from OSM; missing real-world mapped features and inferred heights/widths remain unverified.','No canonical route or access permission claim.','Acquisition/source references precede generation; they are not browser/mesh validation.']};(O/'source-coverage.json').write_text(json.dumps(report,indent=2));assert sha(ROOT/'public/world/manifest.json')==baseline;print(json.dumps({k:v for k,v in report.items() if k not in ['reference_cells_metadata']},indent=2))
if __name__=='__main__':main()

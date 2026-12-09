"""Measure the user's narrowed 17-location scope; planning envelopes are not administrative boundaries."""
import json,hashlib
from pathlib import Path
from shapely.geometry import shape,box,mapping
from shapely.ops import transform,unary_union
from pipeline_scope import ROOT,PROJECT,settings
read=lambda p:json.loads(p.read_text())
O=ROOT/'data/chennai/focus/central-neighbourhoods';O.mkdir(parents=True,exist_ok=True);M=ROOT/'data/chennai/master';c=settings();manifest=read(ROOT/'public/world/manifest.json')
features=read(M/'landmarks.geojson')['features']+read(O/'source-places.json')['features'];byid={f['id']:f for f in features}
places=[('Royapettah','n247689739'),('Chepauk','n247690296'),('Teynampet','n243059228'),('Alwarpet','n243053506'),('Mylapore','n247677540'),('Triplicane','n247689792'),('Mandaveli','n247677647'),('Nungambakkam','n247688962'),('Kodambakkam','n247689032'),('Vadapalani','n14074374538'),('Virugambakkam','n300218898'),('Mambalam (source: West Mambalam)','n2241055790'),('T. Nagar (source: Thiyagaraya Nagar)','n12255801857'),('Poes Garden','n257899442')]
rows=[];windows=[]
for label,sid in places:
 f=byid[sid];g=transform(PROJECT.transform,shape(f['geometry']));window=g.buffer(1000);windows.append(window)
 rows.append({'name':label,'source_ids':[sid],'location':f['geometry'],'lonlat':f['geometry']['coordinates'],'xy':[g.x,g.y],'location_inside_runtime':c['scope'].covers(g),'inspection_radius_m':1000,'inspection_area_km2':window.area/1e6,'inspection_area_covered_percent':100*window.intersection(c['scope']).area/window.area})
roads=read(M/'roads.geojson')['features']
for label,term in [('Boat Club Road','Boat Club'),('Rutland Gate Road','Rutland Gate')]:
 matches=[f for f in roads if term.lower() in f['properties'].get('name','').lower()];assert matches
 g=unary_union([transform(PROJECT.transform,shape(f['geometry'])) for f in matches]);window=g.buffer(300);windows.append(window)
 main=max(matches,key=lambda f:shape(f['geometry']).length);middle=transform(PROJECT.transform,shape(main['geometry'])).interpolate(.5,normalized=True);inverse=__import__('pyproj').Transformer.from_crs(32644,4326,always_xy=True)
 rows.append({'name':label,'lonlat':list(inverse.transform(middle.x,middle.y)),'xy':[middle.x,middle.y],'viewpoint_method':'Halfway along the longest named source street segment, not a claimed landmark coordinate','source_ids':[f['id'] for f in matches],'location_inside_runtime':c['scope'].covers(g),'source_named_road_length_m':g.length,'inspection_radius_m':300,'inspection_area_km2':window.area/1e6,'inspection_area_covered_percent':100*window.intersection(c['scope']).area/window.area})
# Explicit processing envelope includes the named locations and connected surrounding streets.
bbox=[80.18,13.015,80.30,13.08];requested_envelope=transform(PROJECT.transform,box(*bbox));focus=requested_envelope.intersection(c['scope']);covered=focus.intersection(c['scope']);missing=focus.difference(c['scope']);assert all(focus.covers(transform(PROJECT.transform,shape(byid[sid]['geometry']))) for _,sid in places)
source_roads=[]
for f in read(M/'coastal-roads/latitude-13.geojson')['features']:
 g=transform(PROJECT.transform,shape(f['geometry']));part=g.intersection(focus)
 if part.length>0:source_roads.append((f['id'],part.length,part.intersection(c['scope']).length))
actual_unique={b['id'] for s in manifest['sectors'] if box(*s['bounds']).intersects(focus) for b in read(ROOT/'public/world'/(s['id']+'.json'))['buildings']}
# Count positive source footprints intersecting the new focus, not whole loading cells.
footprints=[f['id'] for f in read(M/'buildings.geojson')['features'] if transform(PROJECT.transform,shape(f['geometry'])).intersection(focus).area>1e-6]
report={'status':'narrowed active scope; geographic foundation audit, not visual completion','requested_locations':16,'deferred_to_version_2':['Valasaravakkam'],'western_boundary_note':'Uses the exact accepted western source-coverage edge near 80.18 E. The separately projected enclosing rectangle differs by a 932.440 m² projection chord sliver; that enclosing rectangle is not the active polygon.','locations_inside_runtime':sum(r['location_inside_runtime'] for r in rows),'rows':rows,'planning_bbox_wgs84':bbox,'planning_area_km2':focus.area/1e6,'projection_chord_sliver_excluded_m2':requested_envelope.difference(focus).area,'covered_area_km2':covered.area/1e6,'missing_area_km2':missing.area/1e6,'area_covered_percent':100*covered.area/focus.area,'source_road_ways_in_focus':len(source_roads),'source_road_length_m':sum(r[1] for r in source_roads),'road_length_in_runtime_m':sum(r[2] for r in source_roads),'road_length_covered_percent':100*sum(r[2] for r in source_roads)/sum(r[1] for r in source_roads),'available_source_footprints_in_focus':len(footprints),'available_source_footprints_represented':len(set(footprints)&actual_unique),'buildings_west_of_acquisition':'Valasaravakkam deferred to version 2. Available-source counts are not physical completeness.','limits':'The rectangular processing envelope and 1 km/300 m inspection buffers are explicit engineering choices, not legal neighbourhood boundaries. Location coverage does not establish neighbourhood completion. No overall visual/architectural percentage is inferred. No further southern expansion is planned under the narrowed user scope. Existing southern data remains preserved.','runtime_manifest_sha256':hashlib.sha256((ROOT/'public/world/manifest.json').read_bytes()).hexdigest()}
(O/'audit.json').write_text(json.dumps(report,indent=2));(O/'boundary.geojson').write_text(json.dumps({'type':'Feature','properties':{'crs':'EPSG:4326','status':'active processing envelope, not administrative boundary'},'geometry':mapping(transform(__import__('pyproj').Transformer.from_crs(32644,4326,always_xy=True).transform,focus))},indent=2));(O/'missing-projected.geojson').write_text(json.dumps({'type':'Feature','properties':{'crs':'EPSG:32644'},'geometry':mapping(missing)},indent=2));print(json.dumps({k:v for k,v in report.items() if k!='rows'},indent=2))

(O/'boundary-projected.geojson').write_text(json.dumps({'type':'Feature','properties':{'crs':'EPSG:32644'},'geometry':mapping(focus)},indent=2))
selected=[s for s in manifest['sectors'] if box(*s['bounds']).intersection(focus).area>.001]
for row in rows:
 row['id']=__import__('re').sub('[^a-z0-9]+','-',row['name'].split(' (')[0].lower()).strip('-')
 row['cells']=[s['id'] for s in selected if box(*s['bounds']).distance(__import__('shapely').geometry.Point(*row['xy']))<=1000]
 assert row['location_inside_runtime'] and row['inspection_area_covered_percent']>99.999
focus_manifest={'id':'central-v1','title':'Central Chennai · 16 areas','default':[80.2700166,13.0316473],'area_km2':focus.area/1e6,'bbox':bbox,'crs':'EPSG:32644','areas':rows,'sectors':[s['id'] for s in selected],'deferred':['Valasaravakkam'],'scope_note':'Explicit processing envelope with exact accepted western acquisition edge; not official neighbourhood boundaries. Geometric source coverage, not complete architecture.'}
(ROOT/'src/world/geo/focus.json').write_text(json.dumps(focus_manifest,indent=2));(O/'focus.json').write_text(json.dumps(focus_manifest,indent=2))

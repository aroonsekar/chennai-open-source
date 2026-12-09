import unittest,sys,math
from pathlib import Path
from shapely.geometry import LineString,Polygon
from shapely import union_all
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts/geo'))
from ribbon_profiles import solve,knots
from ribbon_geometry import ribbon

def road(id,xy,nodes,**tags):
 g=LineString(xy)
 return {'xy':xy,'width':8,'buffer':g.buffer(4,cap_style=1,join_style=1,quad_segs=3),'tags':{'osm_id':id,'nodes':nodes,**tags}}
class RibbonProfiles(unittest.TestCase):
 def test_geometric_crossing_does_not_create_a_source_junction(self):
  ground=road('ground',[(0,0),(100,0)],[1,2]);bridge=road('bridge',[(50,-50),(50,50)],[3,4],bridge='yes')
  solve([ground,bridge]);self.assertEqual(ground['heights'],[0,0]);self.assertEqual(bridge['heights'],[5,5])
 def test_shared_node_profiles_and_clipped_curve_mesh(self):
  approach=road('approach',[(0,0),(120,0),(140,20),(190,20)],[1,2,3,4]);bridge=road('bridge',[(190,20),(240,20)],[4,5],bridge='yes')
  original=list(approach['xy']);solve([approach,bridge]);self.assertEqual(approach['xy'],original);self.assertEqual(approach['heights'][-1],bridge['heights'][0])
  faces,metrics=ribbon(approach);self.assertLess(metrics['max_triangle_slope'],.081)
  xy=union_all([Polygon([(x,y) for x,y,h in face]) for face in faces],grid_size=.0001)
  self.assertLess(xy.hausdorff_distance(approach['buffer']),.001)
  self.assertTrue(all(math.isfinite(h) for face in faces for x,y,h in face))
  self.assertTrue(any(h>0 for x,y,h in knots(approach)))

class JunctionGeometry(unittest.TestCase):
 def test_ways_joining_elsewhere_do_not_merge_a_separate_crossing(self):
  from junction_geometry import connected_patches
  from shapely.geometry import Point
  a=road('a',[(0,0),(100,0)],[1,2]);b=road('b',[(0,0),(0,50),(50,50),(50,-50)],[1,3,4,5])
  patches=connected_patches(a,b)
  self.assertEqual(len(patches),1)
  self.assertTrue(patches[0][0].covers(Point(0,0)))
  self.assertFalse(patches[0][0].covers(Point(50,0)))

class LocalJunctionBlends(unittest.TestCase):
 def test_parallel_overlap_does_not_flatten_an_entire_source_way(self):
  from junction_geometry import connected_patches
  from shapely.geometry import Point
  a=road('a',[(0,0),(200,0)],[1,2])
  b=road('b',[(0,0),(100,2),(200,2)],[1,3,4])
  patches=connected_patches(a,b)
  self.assertTrue(any(p.covers(Point(0,0)) for p,n in patches))
  self.assertTrue(all(p.bounds[2]<=16.001 for p,n in patches))
  self.assertFalse(any(p.covers(Point(150,1)) for p,n in patches))

class DenseCurves(unittest.TestCase):
 def test_dense_shape_nodes_do_not_flatten_the_entire_approach(self):
  xy=[(i*2,.01*i*i) for i in range(51)]
  approach=road('dense',xy,list(range(51)))
  bridge=road('span',[xy[-1],(140,40)],[50,51],bridge='yes')
  solve([approach,bridge])
  self.assertGreater(approach['heights'][-1]-approach['heights'][0],3)
  faces,metrics=ribbon(approach)
  self.assertLess(metrics['max_triangle_slope'],.061)
  self.assertTrue(all(math.isfinite(h) for f in faces for x,y,h in f))

class CapPrecision(unittest.TestCase):
 def test_source_cap_sliver_cannot_inflate_into_a_steep_quantized_triangle(self):
  import json
  data=json.loads((Path(__file__).parent/'fixtures/ribbon-w189500786.json').read_text())
  data['buffer']=LineString(data['xy']).buffer(data['width']/2,cap_style=1,join_style=1,quad_segs=3)
  faces,_=ribbon(data);maximum=0
  for face in faces:
   a,b,c=[(round(x-416000,3),round(y-1442000,3),round(h,4)) for x,y,h in face]
   dx,dy=b[0]-a[0],b[1]-a[1];ex,ey=c[0]-a[0],c[1]-a[1];det=dx*ey-dy*ex
   if abs(det)/2<=.01:continue
   ux=((b[2]-a[2])*ey-(c[2]-a[2])*dy)/det;uy=(dx*(c[2]-a[2])-ex*(b[2]-a[2]))/det
   maximum=max(maximum,math.hypot(ux,uy))
  self.assertLess(maximum,.1)

class ClosedRibbons(unittest.TestCase):
 def test_source_loop_closure_has_no_quantized_hole(self):
  import json,numpy as np
  from shapely.geometry import Point
  data=json.loads((Path(__file__).parent/'fixtures/ribbon-w556038132.json').read_text())
  data['buffer']=LineString(data['xy']).buffer(data['width']/2,cap_style=1,join_style=1,quad_segs=3)
  original=list(data['xy']);faces,metrics=ribbon(data)
  # Match the production millimetre serialization and Three.js Float32 buffer.
  polys=[Polygon([(float(np.float32(round(x-414000,3))),float(np.float32(round(y-1418000,3)))) for x,y,h in face]) for face in faces]
  surface=union_all([p for p in polys if p.area>1e-10])
  x,y=data['xy'][0];self.assertTrue(surface.covers(Point(x-414000,y-1418000)))
  self.assertEqual(data['xy'],original)
  self.assertLess(metrics['max_triangle_slope'],.1)

if __name__=='__main__':unittest.main()

import unittest,sys,json,copy
from pathlib import Path
from shapely.geometry import box,Polygon
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts/geo'))
from terrain_approaches import prepare
from mesh_encoding import triangles,digest

def fixture():
 square=[[[0,0],[2000,0],[2000,2000],[0,2000],[0,0]]]
 return {'id':'synthetic-approach','origin':[0,2000],'bounds':[0,0,2000,2000],'coverage':[square],'surfaces':[{'kind':'parks','rings':[[[50,50],[250,50],[250,150],[50,150],[50,50]]],'height':.02,'color':'#a7bd83'}],'buildings':[],'lines':[],'trees':[],'roadMesh':[{'positions':[100,.12,100,200,-3.88,100,100,.12,110,200,-3.88,100,200,-3.88,110,100,.12,110],'color':'#858b85'}]}
class ApproachTerrain(unittest.TestCase):
 def test_open_approach_keeps_source_tunnel_roof_and_portal_unblocked(self):
  data=fixture();before=digest(data['roadMesh'][0]);source=copy.deepcopy(data['surfaces']);data,r=prepare(data,box(180,100,220,110))
  self.assertAlmostEqual(r['cut_area_m2'],707.5,places=2)
  self.assertEqual(r['source_tunnel_roof_cut_area_m2'],0)
  self.assertGreater(r['portal_boundary_segments_left_open'],0)
  self.assertEqual(digest(data['roadMesh'][0]),before);self.assertEqual(data['surfaces'],source)
  for layer in data['terrainWalls']:
   for tri in triangles(layer):self.assertFalse(all(abs(p[0]-180)<.001 for p in tri))
 def test_sector_boundary_does_not_create_a_retaining_wall(self):
  data=fixture();data['roadMesh'][0]['positions']=[0,-3.88,100,100,.12,100,0,-3.88,110,100,.12,100,100,.12,110,0,-3.88,110]
  data,r=prepare(data,Polygon());self.assertGreater(r['tile_boundary_segments_without_walls'],0)
  for layer in data['terrainWalls']:
   for tri in triangles(layer):self.assertFalse(all(abs(p[0])<.001 for p in tri))
if __name__=='__main__':unittest.main()

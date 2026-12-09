import unittest,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts/geo'))
from mesh_encoding import pack,digest,triangles
class MeshEncoding(unittest.TestCase):
 def test_indexing_preserves_ordered_coordinates_and_is_idempotent(self):
  mesh={'positions':[0.,1.,0., 10.,1.,0., 0.,2.,10., 10.,1.,0., 10.,3.,10., -0.,2.,10.],'color':'#858b85'}
  packed=pack(mesh)
  self.assertEqual(len(packed['positions']),12)
  self.assertEqual(list(triangles(mesh)),list(triangles(packed)))
  self.assertEqual(digest(mesh),digest(packed))
  self.assertEqual(pack(packed),packed)
if __name__=='__main__':unittest.main()

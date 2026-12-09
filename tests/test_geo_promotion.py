import unittest,sys,tempfile,copy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts/geo'))
from promote_ribbon_world import sha,verify_hash,verify_sources
from derived_layers import source_fields,clear_terrain
class Promotion(unittest.TestCase):
 def test_changed_sealed_artifact_is_rejected(self):
  with tempfile.TemporaryDirectory() as directory:
   p=Path(directory)/'sector';p.write_text('original');expected=sha(p);verify_hash(p,expected);p.write_text('changed')
   with self.assertRaisesRegex(ValueError,'Sealed artifact changed'):verify_hash(p,expected)
 def test_inferred_layers_cannot_hide_source_geometry_changes(self):
  base={'roads':[[0,0],[1,1]],'terrainSurface':['old']};candidate={'roads':[[0,0],[1,1]],'roadMesh':['new']};verify_sources(base,candidate)
  candidate['roads'][1][0]=2
  with self.assertRaisesRegex(ValueError,'Original geographic fields'):verify_sources(base,candidate)
 def test_regeneration_removes_stale_derived_layers_only(self):
  data={'roads':[1,2],'roadMesh':[3],'terrainMesh':[4],'terrainSurface':[5],'groundSurfaceCuts':{},'terrainWalls':[6]};before=copy.deepcopy(data)
  self.assertEqual(source_fields(data),{'roads':[1,2]});self.assertEqual(data,before)
  clear_terrain(data);self.assertEqual(data,{'roads':[1,2],'roadMesh':[3]})
if __name__=='__main__':unittest.main()

import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts/geo'))
from parameters import building_height,building_clearance,length
class GeographicParameters(unittest.TestCase):
 def test_tag_precedence_and_units(self):
  self.assertEqual(building_height({'height':'24 m','building:levels':'2'}),(24,'height tag'))
  self.assertAlmostEqual(length('30 ft'),9.144)
 def test_inference_is_explicit_and_repeatable(self):
  for _ in range(10):
   self.assertEqual(building_height({'building':'yes'}),(7,'type-inferred'))
   self.assertEqual(building_height({'building:levels':'2'}),(6.4,'levels-inferred'))
   self.assertEqual(building_height({'height':'unknown','building':'office'}),(12,'type-inferred'))
 def test_roof_clearance_precedence_and_invalid_tags(self):
  self.assertEqual(building_clearance({'building':'roof','height':'5','min_height':'4'},5),{'min_height':4,'min_height_source':'min_height tag'})
  self.assertEqual(building_clearance({'building':'roof'},7),{'min_height':6.7,'min_height_source':'roof-plate-inferred'})
  self.assertAlmostEqual(building_clearance({'min_height':'10 ft'},7)['min_height'],3.048)
  self.assertEqual(building_clearance({'building':'yes'},7),{})
  with self.assertRaises(ValueError):building_clearance({'min_height':'8'},7)
if __name__=='__main__':unittest.main()

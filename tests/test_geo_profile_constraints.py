import unittest,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts/geo'))
from profile_constraints import structure_bounds,audit_structures,water_bounds
from shapely.geometry import box
class StructureBounds(unittest.TestCase):
 def test_uncrossed_bridge_and_tunnel_cannot_collapse_to_ground(self):
  roads=[{'tags':{'osm_id':'bridge','bridge':'yes','nodes':[1,2]}},{'tags':{'osm_id':'tunnel','tunnel':'yes','nodes':[3,4]}}];bounds=[(-25,35)]*4
  structure_bounds(roads,{1:0,2:1,3:2,4:3},bounds)
  self.assertEqual(bounds,[(1.5,35),(1.5,35),(-25,-2.5),(-25,-2.5)])
  for r in roads:r['heights']=[0,0]
  self.assertEqual(len(audit_structures(roads)['failed']),2)
 def test_incompatible_flattened_structure_group_is_reported(self):
  roads=[{'tags':{'osm_id':'bridge','bridge':'yes','nodes':[1]}},{'tags':{'osm_id':'tunnel','tunnel':'yes','nodes':[2]}}]
  with self.assertRaisesRegex(ValueError,'Incompatible'):structure_bounds(roads,{1:0,2:0},[(-25,35)])
class WaterBounds(unittest.TestCase):
 def test_road_width_water_overlap_requires_nonnegative_nodes(self):
  road={'tags':{'osm_id':'bank-road','nodes':[1,2]},'xy':[(0,0),(10,0)],'width':4}
  bounds=[(-25,35)]*2
  self.assertEqual(len(water_bounds([road],{1:0,2:1},bounds,[box(4,1,6,5)])),1)
  self.assertEqual(bounds,[(0,35),(0,35)])
  road['tags']['tunnel']='yes';bounds=[(-25,-2.5)]*2
  self.assertEqual(water_bounds([road],{1:0,2:1},bounds,[box(4,1,6,5)]),[])
  self.assertEqual(bounds,[(-25,-2.5)]*2)
if __name__=='__main__':unittest.main()

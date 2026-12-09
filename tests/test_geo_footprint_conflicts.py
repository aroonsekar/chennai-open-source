import unittest,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts/geo'))
from footprint_conflicts import road_at_grade,classify_pair,width_provenance

class FootprintConflictTriage(unittest.TestCase):
 def test_building_passage_is_retained_for_clearance_review(self):
  road={'highway':'service','tunnel':'building_passage'}
  self.assertTrue(road_at_grade(road))
  self.assertEqual(classify_pair(road,{'building':'yes'},12),'mapped building passage; verify clearance')
 def test_grade_separated_ways_are_not_counted_as_at_grade(self):
  for tags in [{'bridge':'yes'},{'tunnel':'yes'},{'layer':'1'},{'layer':'-1'}]:self.assertFalse(road_at_grade(tags))
  self.assertTrue(road_at_grade({'bridge':'no','tunnel':'no','layer':'0'}))
 def test_centreline_crossing_is_not_relabelled_as_width_inference(self):
  self.assertEqual(classify_pair({'highway':'residential'}, {'building':'house'},3),'centreline intersects footprint')
  self.assertEqual(classify_pair({'width':'5 m'}, {'building':'house'},0),'tagged-width edge overlap')
  self.assertEqual(classify_pair({'lanes':'2'}, {'building':'house'},0),'inferred-width edge overlap')
  self.assertEqual(width_provenance({'lanes':'2'}),'lanes-inferred')
 def test_explicit_overhead_geometry_stays_unverified_clearance_evidence(self):
  self.assertEqual(classify_pair({}, {'building':'roof'},10),'mapped roof footprint; verify clearance')
  self.assertEqual(classify_pair({}, {'min_height':'10 ft'},10),'mapped elevated building; verify clearance')
  self.assertEqual(classify_pair({}, {'building:min_level':'1'},10),'mapped elevated building; verify clearance')
  self.assertEqual(classify_pair({}, {'min_height':'0'},10),'centreline intersects footprint')
if __name__=='__main__':unittest.main()

import json
import tempfile
import unittest
import sys
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'scripts/geo'))
from pipeline_scope import settings, runtime_scope, ROOT, PROJECT
from shapely.geometry import box, mapping
from shapely.ops import transform, unary_union

class IsolatedScope(unittest.TestCase):
    def test_core_is_unchanged_without_config(self):
        with patch.dict('os.environ', {}, clear=True):
            current = settings()
        self.assertEqual(current['output'], ROOT/'public/world')
        with tempfile.TemporaryDirectory() as folder:
            geometry,bbox=runtime_scope(Path(folder)/'missing.json')
            self.assertTrue(geometry.equals_exact(transform(PROJECT.transform,box(80.18,12.9,80.32,13.12)),0))
            self.assertEqual(bbox,[80.18,12.9,80.32,13.12])
        self.assertIsNone(current['selected'])

    def test_candidate_cannot_write_to_public_or_escape_experiments(self):
        with tempfile.TemporaryDirectory() as folder:
            file = Path(folder)/'config.json'
            for target in ['public/world', 'data/chennai/experiments/../../../public/world', '/tmp/world']:
                file.write_text(json.dumps({'crs':'EPSG:32644','source':'data/chennai/master',
                    'output':target,'validation':'data/chennai/experiments/test/validation'}))
                with self.assertRaises(ValueError): settings(file)

    def test_expansion_preserves_exact_projected_core_boundary(self):
        core=transform(PROJECT.transform,box(80.18,12.9,80.32,13.12))
        band=transform(PROJECT.transform,box(80.18,12.84,80.32,12.9))
        scope=unary_union([core,band])
        self.assertEqual(core.difference(scope).area,0)
        # Reprojecting a bigger simplified rectangle changes the two side chords.
        simplified=transform(PROJECT.transform,box(80.18,12.84,80.32,13.12))
        self.assertGreater(scope.symmetric_difference(simplified).area,1)
        with tempfile.TemporaryDirectory() as folder:
            polygon=Path(folder)/'scope.json';polygon.write_text(json.dumps(mapping(scope)))
            config=Path(folder)/'config.json';config.write_text(json.dumps({'id':'test','crs':'EPSG:32644',
                'source':'data/chennai/master','output':'data/chennai/experiments/test/world',
                'validation':'data/chennai/experiments/test/validation','scope':str(polygon),
                'bbox':[80.18,12.84,80.32,13.12],'selected':['utm44-208-713']}))
            self.assertEqual(settings(config)['scope'].symmetric_difference(scope).area,0)

class ProfileRetention(unittest.TestCase):
    def test_outside_nodes_are_fixed_but_inside_nodes_remain_free(self):
        from profile_constraints import retain_outside_heights
        previous=[{'tags':{'nodes':[1,2,3]},'xy':[(-10,0),(5,0),(20,0)],'heights':[2,3,4]}]
        current=[{'tags':{'nodes':[1,2,3]},'xy':[(-10,0),(5,0),(20,0)]}]
        bounds=[(-25,35)]*3
        result=retain_outside_heights(current,previous,{1:0,2:1,3:2},bounds,box(0,-1,10,1))
        self.assertEqual(bounds,[(2,2),(-25,35),(4,4)])
        self.assertEqual(result['retained_nodes'],2)
    def test_conflicting_new_flat_join_cannot_silently_move_accepted_nodes(self):
        from profile_constraints import retain_outside_heights
        previous=[{'tags':{'nodes':[1,2]},'xy':[(-10,0),(-5,0)],'heights':[2,3]}]
        with self.assertRaisesRegex(ValueError,'flat-join'):
            retain_outside_heights(previous,previous,{1:0,2:0},[(-25,35)],box(0,-1,10,1))

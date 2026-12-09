"""Explicit isolated pipeline scopes; default settings preserve the historical core.
POLAM_GEO_CONFIG is a JSON path. Candidate writes must stay below experiments/.
"""
import json
import os
from pathlib import Path
from pyproj import Transformer
from shapely.geometry import box, shape
from shapely.ops import transform

ROOT = Path(__file__).resolve().parents[2]
PROJECT = Transformer.from_crs(4326, 32644, always_xy=True)


def runtime_scope(path):
    if Path(path).exists():
        record=json.loads(Path(path).read_text())
        if record['crs']!='EPSG:32644':raise ValueError('Runtime scope must use projected metres')
        geometry=shape(record['geometry'])
        if not geometry.is_valid or geometry.is_empty:raise ValueError('Invalid runtime scope')
        return geometry,record['bbox']
    return transform(PROJECT.transform,box(80.18,12.9,80.32,13.12)),[80.18,12.9,80.32,13.12]


def settings(config_path=None):
    name = config_path or os.environ.get('POLAM_GEO_CONFIG')
    if not name:
        geometry,bbox=runtime_scope(ROOT/'data/chennai/master/runtime-scope.json')
        return {'source': ROOT/'data/chennai/master', 'output': ROOT/'public/world',
                'validation': ROOT/'data/chennai/validation',
                'scope': geometry,
                'bbox': bbox, 'selected': None, 'candidate': False}
    config = json.loads(Path(name).read_text())
    assert config['crs'] == 'EPSG:32644', 'Scope must use projected metre coordinates'
    allowed = (ROOT/'data/chennai/experiments').resolve()
    paths = {key: (ROOT/config[key]).resolve() for key in ['source','output','validation']}
    for key in ['output','validation']:
        if not paths[key].is_relative_to(allowed) or paths[key] == allowed:
            raise ValueError(f'Candidate {key} must stay within an isolated experiments subdirectory')
    geometry = shape(json.loads((ROOT/config['scope']).read_text()))
    assert geometry.is_valid and geometry.area > 0
    selected = set(config['selected'])
    assert selected, 'Candidate scope needs an explicit sector selection'
    return {**paths, 'scope': geometry, 'bbox': config['bbox'], 'selected': selected,
            'candidate': True, 'id': config['id'],
            'acquired': config.get('acquired'), 'snapshot': config.get('snapshot'),
            'source_sha256': config.get('source_sha256')}


def profile_settings():
    config = settings()
    config['experiment'] = (config['output'].parent/'ribbon-elevations' if config['candidate']
                            else ROOT/'data/chennai/experiments/ribbon-elevations')
    return config

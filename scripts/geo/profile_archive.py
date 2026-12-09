"""Portable, checksummed inferred road profiles; no Python pickle required to read.
Source XY/topology and solved heights are retained. GEOS helpers are reconstructed.
"""
import gzip,hashlib,json,math,pickle
from pathlib import Path
from shapely.geometry import LineString


def write_archive(path,cache,source_sha256):
    roads=[]
    for road in cache['roads']:
        roads.append({k:road[k] for k in ['tags','xy','width','heights','flat_intervals','distance','effective']})
    document={'version':1,'crs':'EPSG:32644','source_roads_sha256':source_sha256,
              'profile_cache_key':cache['key'],'report':cache['report'],'roads':roads,
              'note':'Source topology/XY plus inferred continuous profiles. Reconstructed helpers must not replace source or survey evidence.'}
    encoded=json.dumps(document,separators=(',',':'),allow_nan=False).encode()
    Path(path).parent.mkdir(parents=True,exist_ok=True)
    Path(path).write_bytes(gzip.compress(encoded,compresslevel=9,mtime=0))
    return {'sha256':hashlib.sha256(Path(path).read_bytes()).hexdigest(),'bytes':Path(path).stat().st_size,'raw_bytes':len(encoded),'roads':len(roads)}


def load_archive(path):
    document=json.loads(gzip.decompress(Path(path).read_bytes()))
    if document['version']!=1 or document['crs']!='EPSG:32644':raise ValueError('Unsupported profile archive')
    roads=[]
    for item in document['roads']:
        road={**item,'xy':[tuple(p) for p in item['xy']],
              'flat_intervals':[tuple(p) for p in item['flat_intervals']]}
        if len(road['xy'])!=len(road['heights']) or len(road['xy'])!=len(road['tags']['nodes']):raise ValueError('Profile node/height mismatch')
        if not all(math.isfinite(v) for p in road['xy'] for v in p) or not all(math.isfinite(h) for h in road['heights']):raise ValueError('Non-finite archived profile')
        # Retain the solver's exact floating-point stations; recomputing with
        # Python scalars instead of NumPy scalars can shift the last bit.
        for key in ['distance','effective']:
            if len(road[key])!=len(road['xy']) or not all(math.isfinite(v) for v in road[key]):raise ValueError('Invalid archived profile stations')
        road['centerline']=LineString(road['xy'])
        road['buffer']=road['centerline'].buffer(road['width']/2,cap_style=1,join_style=1,quad_segs=3)
        roads.append(road)
    return {'key':document['profile_cache_key'],'report':document['report'],'roads':roads,'source_sha256':document['source_roads_sha256']}


def accepted_profiles(root):
    path=Path(root)/'data/chennai/master/road-profiles.json.gz'
    if path.exists():
        cache=load_archive(path)
        source=Path(root)/'data/chennai/master/roads.geojson'
        if hashlib.sha256(source.read_bytes()).hexdigest()!=cache['source_sha256']:raise ValueError('Accepted road profiles do not match source roads')
        return cache,path
    path=Path(root)/'data/chennai/experiments/ribbon-elevations/constrained-profile-cache.pkl'
    # Compatibility with the original locally generated, trusted core cache.
    return pickle.loads(path.read_bytes()),path

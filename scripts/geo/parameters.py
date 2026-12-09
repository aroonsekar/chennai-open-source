"""Auditable visual inferences, kept separate from source geometry."""
import re

def number(value, default=0):
    match=re.search(r'[-+]?\d*\.?\d+',str(value))
    return float(match.group()) if match else default

def length(value, default=0):
    result=number(value,default)
    return result*.3048 if re.search(r"ft|feet|'",str(value),re.I) else result

def building_height(tags):
    metres=length(tags.get('height'),0)
    if metres>0:return metres,'height tag'
    levels=number(tags.get('building:levels'),0)
    if levels>0:return levels*3.2,'levels-inferred'
    return (12 if tags.get('building') in ['apartments','commercial','office'] else 7),'type-inferred'

def building_clearance(tags,height):
    """Bottom elevation, preserving explicit tags and the semantics of a roof.
    A 0.3 m roof plate is an artistic inference, never a measured clearance.
    """
    if tags.get('min_height') is not None:
        bottom=length(tags['min_height'],-1);source='min_height tag'
    elif tags.get('building:min_level') is not None:
        bottom=number(tags['building:min_level'],-1)*3.2;source='min-level-inferred'
    elif tags.get('building')=='roof' or tags.get('building:part')=='roof':
        bottom=max(0,height-.3);source='roof-plate-inferred'
    else:return {}
    if not 0<=bottom<height:raise ValueError(f'Invalid building clearance {bottom} for height {height}')
    return {'min_height':bottom,'min_height_source':source}

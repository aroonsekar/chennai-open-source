"""Precision-aware visual footprint subtraction, separate from retained source geometry."""
from shapely import difference,union_all,set_precision

def replace_with_parts(outline, parts, grid=.001):
    # Both inputs must use the renderer's quantisation before overlay. Otherwise
    # sub-millimetre slivers collapse to zero-area rings but still extrude walls.
    return difference(set_precision(outline,grid),union_all(parts,grid_size=grid),grid_size=grid)

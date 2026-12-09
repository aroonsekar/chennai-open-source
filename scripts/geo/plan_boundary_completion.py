"""Quantify four-cell source-envelope completion; does not alter accepted scope."""
import json
from pathlib import Path
from shapely.geometry import box,shape,mapping
from shapely.ops import unary_union,transform
from pyproj import Transformer
from pipeline_scope import settings
R=Path(__file__).resolve().parents[2];V=R/'data/chennai/validation/runtime-road-graph'
def main():
 if (R/'data/chennai/validation/boundary-halo-01-integration.json').exists():raise RuntimeError('Historical south-01 audit: replay d1843f6 in isolation; use audit_boundary_halo_graph.py for the installed boundary extension.')
 c=settings();rows=json.loads((V/'boundary-expansion-candidates.json').read_text());ids=sorted({cell['id'] for r in rows for cell in r['affected_cells']});p=Transformer.from_crs(4326,32644,always_xy=True).transform;inverse=Transformer.from_crs(32644,4326,always_xy=True).transform;master=transform(p,shape(json.loads((c['source']/'boundary.geojson').read_text())['features'][0]['geometry']))
 cells=[]
 for sid in ids:
  x,y=map(int,sid.split('-')[1:]);cells.append(box(x*2000,y*2000,(x+1)*2000,(y+1)*2000))
 extra=unary_union(cells).intersection(master).difference(c['scope']);proposed=c['scope'].union(extra)
 report={'id':'boundary-halo-01','status':'proposal only; not acquired, generated or integrated','cells':ids,'existing_scope_area_km2':c['scope'].area/1e6,'additional_area_km2':extra.area/1e6,'proposed_scope_area_km2':proposed.area/1e6,'additional_bbox_wgs84':list(transform(inverse,extra).bounds),'proposed_bbox_wgs84':list(transform(inverse,proposed).bounds),'source_crs':'EPSG:4326','projected_crs':'EPSG:32644','geometry_method':'Exact union of accepted scope and complete 2km loading cells clipped to the existing master study boundary. This is not a land/coastline boundary.','geometry':mapping(proposed),'additional_geometry':mapping(extra),'performance_implications':'Existing runtime payload replacements; resident-cell limits unchanged, but added roads/buildings increase geometry and transfer. Must measure actual payload/mesh costs.','processing_evidence':'Pinned PBF already local (no new regional download). Previous all-layer south-01 extraction 380.955s; six road-reference windows required 60.21/61.83s per full PBF scan. Full halo extraction cost is not yet measured and cannot be scaled by area alone.','acceptance_steps':['Extract all geographic layers from the same pinned snapshot; retain stable source IDs and licenses.','Merge in isolation and generate exact projected scope; acquire footprint, water, park, rail and landmark references.','Retain accepted profiles outside changed cells; verify any profile changes and all neighbouring seams.','Run source geometry, actual mesh, map comparison, public control/resource checks before promotion.','Recompute both full-source and clipped road graphs; component count is not a replacement for source fidelity.']}
 (V/'boundary-completion-proposal.json').write_text(json.dumps(report,indent=2));print(json.dumps({k:report[k] for k in ['cells','existing_scope_area_km2','additional_area_km2','proposed_scope_area_km2']},indent=2))
if __name__=='__main__':main()

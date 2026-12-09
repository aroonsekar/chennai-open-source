"""Stage source and configs only; accepted world remains untouched."""
from prepare_boundary_halo import prepare,ROOT
if __name__=='__main__':
 prepare('south-02',ROOT/'data/chennai/expansion/south-02/proposal.json')
 from close_south02_render_scope import main as close_render_scope
 close_render_scope()

"""Acquire the approved master-world's next isolated processing band."""
from extract_boundary_halo import acquire,R
if __name__=='__main__':
 acquire(R/'data/chennai/expansion/south-02/proposal.json',R/'data/chennai/expansion/south-02/source',expected_area_km2=None)

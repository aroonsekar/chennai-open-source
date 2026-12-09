"""Source-topology based visual elevations. Absolute heights are inferred, not terrain data."""
import heapq, math
from collections import defaultdict
from parameters import number

def nominal_height(tags):
    if tags.get('bridge') not in (None,'no'):
        return 5 * max(1,number(tags.get('layer'),1))
    if tags.get('tunnel') not in (None,'no','building_passage'):
        return -4 * max(1,abs(number(tags.get('layer'),-1)))
    return 0

def propagate(seeds, graph, slope):
    values=dict(seeds); queue=[(-h,n) for n,h in seeds.items()];heapq.heapify(queue)
    while queue:
        negative,n=heapq.heappop(queue);h=-negative
        if h!=values[n]:continue
        for other,distance in graph[n]:
            candidate=max(0,h-slope*distance)
            if candidate>values.get(other,0)+1e-9:
                values[other]=candidate;heapq.heappush(queue,(-candidate,other))
    return values

def solve_profiles(roads,slope=.06):
    graph=defaultdict(list);positive={};negative={};fixed=defaultdict(set);coords={}
    for xy,tags in roads:
        nodes=tags['nodes'];height=nominal_height(tags)
        for node,point in zip(nodes,xy):
            coords[node]=point
            if height:
                fixed[node].add(height)
                target=positive if height>0 else negative
                target[node]=max(target.get(node,0),abs(height))
        for a,b in zip(nodes,nodes[1:]):
            distance=math.dist(coords[a],coords[b]);graph[a].append((b,distance));graph[b].append((a,distance))
    up=propagate(positive,graph,slope);down=propagate(negative,graph,slope)
    heights={n:up.get(n,0)-down.get(n,0) for n in coords}
    conflicts=[]
    for n,values in fixed.items():
        if min(values)<0<max(values):conflicts.append({'node':n,'fixed_heights':sorted(values)})
        # A lower-layer bridge may rise toward a connected higher-layer span.
        # Do not pin each vertex back down to its nominal layer value.
    profiles={t['osm_id']:[heights[n] for n in t['nodes']] for xy,t in roads}
    slopes=[abs(heights[a]-heights[b])/d for a,edges in graph.items() for b,d in edges if d>1e-6]
    return profiles,{'source_nodes':len(coords),'elevated_or_lowered_nodes':sum(abs(h)>.001 for h in heights.values()),'fixed_height_conflicts':conflicts,'max_edge_slope':max(slopes,default=0),'edges_over_6_percent':sum(s>.06001 for s in slopes)//2,'inference':'Flat base datum. Bridges 5 m per positive source layer (default 1), tunnels 4 m per absolute layer (default 1). Approach influence follows shared OSM node connectivity at 6% falloff; source-node height is identical across every incident way. Not surveyed elevation.'}

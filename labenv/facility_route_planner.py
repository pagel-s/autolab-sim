"""Conservative geometric route planning from declared obstacles, not perception.

Planning occurs after straight undocking and before final docking. Instrument
approach corridors remain separately qualified. No simulator state is changed.
"""
import heapq
import math
from .facility import clear_segment, vector


def plan_transit(start,goal,obstacles,*,bounds,clearance_m=.65,spacing_m=.1):
    if not vector(start,2) or not vector(goal,2):raise ValueError('Finite endpoints required')
    if not vector(bounds,4) or bounds[0]>=bounds[1] or bounds[2]>=bounds[3]:raise ValueError('Invalid bounds')
    if not math.isfinite(clearance_m) or clearance_m<=0 or not math.isfinite(spacing_m) or spacing_m<=0:raise ValueError('Positive finite planner dimensions required')
    for o in obstacles:
        if not vector(o['center'],2) or not vector(o['size'],2) or min(o['size'])<=0:raise ValueError('Invalid obstacle')
    def inside(p):return bounds[0]<=p[0]<=bounds[1] and bounds[2]<=p[1]<=bounds[3]
    def clear(a,b):return clear_segment(a,b,obstacles,clearance_m)
    if not all(inside(p) and clear(p,p) for p in (start,goal)):raise ValueError('Endpoint outside free space')
    if clear(start,goal):return [list(start),list(goal)]
    nx=math.floor((bounds[1]-bounds[0])/spacing_m)+1;ny=math.floor((bounds[3]-bounds[2])/spacing_m)+1
    if nx*ny>100000:raise ValueError('Planning grid budget exceeded')
    nodes={(i,j):[bounds[0]+i*spacing_m,bounds[2]+j*spacing_m] for i in range(nx) for j in range(ny)}
    nodes={k:p for k,p in nodes.items() if clear(p,p)}
    # Explicit endpoint edges avoid snapping a valid endpoint into an obstacle.
    neighbours_start=[k for k,p in nodes.items() if math.dist(start,p)<=2*spacing_m and clear(start,p)]
    neighbours_goal={k for k,p in nodes.items() if math.dist(goal,p)<=2*spacing_m and clear(goal,p)}
    queue=[];cost={};parent={}
    for k in neighbours_start:
        cost[k]=math.dist(start,nodes[k]);parent[k]=None
        heapq.heappush(queue,(cost[k]+math.dist(nodes[k],goal),cost[k],k))
    terminal=None
    while queue:
        _,g,k=heapq.heappop(queue)
        if g!=cost[k]:continue
        if k in neighbours_goal:terminal=k;break
        for di,dj in ((-1,0),(1,0),(0,-1),(0,1),(-1,-1),(-1,1),(1,-1),(1,1)):
            n=(k[0]+di,k[1]+dj)
            if n not in nodes or not clear(nodes[k],nodes[n]):continue
            candidate=g+math.dist(nodes[k],nodes[n])
            if candidate<cost.get(n,float('inf')):
                cost[n]=candidate;parent[n]=k
                heapq.heappush(queue,(candidate+math.dist(nodes[n],goal),candidate,n))
    if terminal is None:raise ValueError('No collision-free route in declared bounds')
    path=[list(goal)];k=terminal
    while k is not None:path.append(nodes[k]);k=parent[k]
    path.append(list(start));path.reverse()
    simplified=[path[0]];i=0
    while i<len(path)-1:
        j=len(path)-1
        while not clear(path[i],path[j]):j-=1
        simplified.append(path[j]);i=j
    return simplified


def plan_network(network):
    """Plan declared transit obstacles before dispatch, retaining dock corridors."""
    from copy import deepcopy
    c=deepcopy(network)
    obstacles=[dict(center=s['bench_center_m'][:2],size=s['bench_size_m'][:2]) for s in c['stations']]
    obstacles.extend(dict(center=o['center_m'][:2],size=o['size_m'][:2]) for o in c.get('obstacles',[]))
    evidence=[]
    for route in [c['transfer']]+c.get('subsequent_transfers',[]):
        start=route['waypoints_m'][0];dock=route['waypoints_m'][-1]
        approach=[start[0],dock[1]]
        transit=plan_transit(start,approach,obstacles,bounds=[-1.,1.6,min(start[1],dock[1])-.2,max(start[1],dock[1])+.2])
        old=route['waypoints_m'];route['waypoints_m']=transit+[[dock[0]-.15,dock[1]],dock]
        evidence.append(dict(source=route['source'],destination=route['destination'],nominal_waypoints_m=old,planned_waypoints_m=route['waypoints_m'],clearance_m=.65,knowledge='declared obstacle geometry; not perception',dock_corridor='separately qualified authored approach'))
    c['route_planning']=evidence
    return c

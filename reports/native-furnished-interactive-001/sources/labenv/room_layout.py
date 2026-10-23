"""Bounded native room-family compilation and declared-geometry route planning.

This extends the existing +X-facing four-port room without changing device/sample
semantics or teleporting a robot. Preparation and robot initialization stay fixed.
Other ports translate in XY; arbitrary rotations, heights and online perception
are outside this compiler. Navigation proxies are not manipulation qualification.
"""
from copy import deepcopy
import heapq
import math
import re

PORTS=('preparation','measurement','compression','archive')


def validate_layout(config):
    required={'schema_version','id','offsets_xy_m','obstacles'}
    if not isinstance(config,dict) or set(config)!=required or config['schema_version']!='native-room-layout-1':
        raise ValueError('Explicit supported room-layout schema required')
    if not isinstance(config['id'],str) or not re.fullmatch('[a-z][a-z0-9-]{0,63}',config['id']):raise ValueError('Bounded layout identity required')
    offsets=config['offsets_xy_m']
    if not isinstance(offsets,dict) or set(offsets)!=set(PORTS):raise ValueError('Every existing port needs an explicit translation')
    for name,xy in offsets.items():
        if not isinstance(xy,list) or len(xy)!=2 or any(type(v)not in(int,float) or not math.isfinite(v) or abs(v)>1. for v in xy):
            raise ValueError('Finite XY translations within one metre required')
        if name=='preparation' and xy!=[0,0]:raise ValueError('This room family retains physical preparation and robot initialization')
    obstacles=config['obstacles']
    if not isinstance(obstacles,list) or len(obstacles)>4:raise ValueError('At most four declared physical obstacles supported')
    ids=[]
    for obstacle in obstacles:
        if not isinstance(obstacle,dict) or set(obstacle)!={'id','center_m','size_m'}:raise ValueError('Explicit obstacle identity/geometry required')
        if not isinstance(obstacle['id'],str) or not re.fullmatch('[A-Za-z][A-Za-z0-9_]{0,31}',obstacle['id']):raise ValueError('USD-compatible obstacle identity required')
        for field in ('center_m','size_m'):
            value=obstacle[field]
            if not isinstance(value,list) or len(value)!=3 or any(type(v)not in(int,float) or not math.isfinite(v) for v in value):raise ValueError('Finite obstacle geometry required')
        if any(not .05<=v<=2. for v in obstacle['size_m']):raise ValueError('Obstacle dimensions within .05..2 m required')
        if obstacle['center_m'][2]-obstacle['size_m'][2]/2<-.001:raise ValueError('Obstacle may not penetrate the floor')
        ids.append(obstacle['id'])
    if len(ids)!=len(set(ids)):raise ValueError('Distinct obstacle identities required')
    return deepcopy(config)


def translated_network(network,config):
    config=validate_layout(config);result=deepcopy(network)
    if {s['id'] for s in result['stations']}!=set(PORTS):raise ValueError('Compiler requires the explicit four-port room contract')
    for station in result['stations']:
        delta=config['offsets_xy_m'][station['id']]
        for field in ('bench_center_m','sample_position_m','dock_xy_m'):
            station[field]=[station[field][k]+(delta[k] if k<2 else 0.) for k in range(len(station[field]))]
    by_id={s['id']:s for s in result['stations']}
    if any(by_id[b]['dock_xy_m'][1]-by_id[a]['dock_xy_m'][1]<1.65 for a,b in zip(PORTS,PORTS[1:])):
        raise ValueError('This unrotated room family requires ordered ports separated by at least 1.65 m')
    result['id']=config['id'];result['room']['layout_configuration']=config
    result['room']['layout_qualification']='Built configuration; native physics qualification required'
    return result


def expanded(rect,padding):
    x,y=padding if isinstance(padding,(tuple,list)) else (padding,padding)
    return [rect[0]-x,rect[1]-y,rect[2]+x,rect[3]+y]


def segment_hits(a,b,rect):
    """Closed line/AABB intersection; no sampled gaps at thin obstacles."""
    lower=0.;upper=1.
    for axis in range(2):
        delta=b[axis]-a[axis]
        if abs(delta)<1e-12:
            if a[axis]<rect[axis] or a[axis]>rect[axis+2]:return False
        else:
            t0=(rect[axis]-a[axis])/delta;t1=(rect[axis+2]-a[axis])/delta
            lower=max(lower,min(t0,t1));upper=min(upper,max(t0,t1))
            if lower>upper:return False
    return True


def visible(a,b,rectangles,bounds):
    return all(bounds[k]<=p[k]<=bounds[k+2] for p in (a,b) for k in range(2)) and not any(segment_hits(a,b,r) for r in rectangles)


def visibility_path(start,goal,rectangles,bounds):
    """Shortest polygonal path in the declared inflated rectangular map."""
    # Keep commanded corners 20 mm beyond the inflated map, rather than
    # depending on an exact turn at a mathematical obstacle boundary.
    start=tuple(start);goal=tuple(goal);nodes=[start,goal];epsilon=.02
    for x0,y0,x1,y1 in rectangles:
        for x,y in ((x0-epsilon,y0-epsilon),(x0-epsilon,y1+epsilon),(x1+epsilon,y0-epsilon),(x1+epsilon,y1+epsilon)):
            point=(x,y)
            if visible(point,point,rectangles,bounds) and point not in nodes:nodes.append(point)
    if not visible(start,start,rectangles,bounds) or not visible(goal,goal,rectangles,bounds):raise ValueError('Transit staging point is blocked or outside the room')
    distances={0:0.};previous={};queue=[(math.dist(start,goal),0.,0)];closed=set()
    while queue:
        _,cost,i=heapq.heappop(queue)
        if i in closed:continue
        if i==1:
            path=[goal]
            while i!=0:i=previous[i];path.append(nodes[i])
            return [list(p) for p in reversed(path)]
        closed.add(i)
        for j,point in enumerate(nodes):
            if j==i or j in closed or not visible(nodes[i],point,rectangles,bounds):continue
            value=cost+math.dist(nodes[i],point)
            if value<distances.get(j,math.inf):
                distances[j]=value;previous[j]=i;heapq.heappush(queue,(value+math.dist(point,goal),value,j))
    raise ValueError('No collision-free declared route connects these ports')


def compile_routes(network,obstacles,bounds,*,transit_radius=.55,docking_half_extent=(.40,.36)):
    """Route the base with separate transit and straight +X docking proxies.

    These are declared engineering clearances. The actual arm/transport shape,
    contact custody, perception and dynamic execution still require validation.
    """
    by_id={s['id']:s for s in network['stations']}
    rectangles=[o['bounds_xy_m'] for o in obstacles]
    transit=[expanded(r,transit_radius) for r in rectangles]
    docking=[expanded(r,docking_half_extent) for r in rectangles]
    interior=[bounds[0]+transit_radius,bounds[1]+transit_radius,bounds[2]-transit_radius,bounds[3]-transit_radius]
    pairs=[(network['transfer']['source'],network['transfer']['destination'])]
    pairs.extend((r['source'],r['destination']) for r in network.get('subsequent_transfers',[]))
    pairs.extend((r['source'],r['destination']) for r in network.get('additional_transfers',[]))
    routes=[];evidence=[]
    for source,destination in pairs:
        a=by_id[source]['dock_xy_m'];b=by_id[destination]['dock_xy_m']
        departure=[a[0]-.3,a[1]];arrival=[b[0]-.3,b[1]]
        if not visible(a,departure,docking,bounds) or not visible(arrival,b,docking,bounds):raise ValueError('Straight dock corridor intersects declared physical geometry')
        path=visibility_path(departure,arrival,transit,interior)
        points=[*path,b]
        route=dict(source=source,destination=destination,waypoints_m=points);routes.append(route)
        evidence.append(dict(source=source,destination=destination,path_length_m=sum(math.dist(x,y) for x,y in zip([a,*points],points)),
            transit_waypoints=len(path),straight_transit_blocked=any(segment_hits(departure,arrival,r) for r in transit)))
    result=deepcopy(network);main_count=1+len(network.get('subsequent_transfers',[]))
    result['transfer']=routes[0];result['subsequent_transfers']=routes[1:main_count];result['additional_transfers']=routes[main_count:]
    result['room']['route_compilation']=dict(provider='declared_geometry_visibility_graph_v1',transit_radius_m=transit_radius,
        corner_buffer_m=.02,straight_docking_half_extent_m=list(docking_half_extent),scope='Configuration geometry only; no online sensing, learned control or manipulation qualification',routes=evidence)
    return result

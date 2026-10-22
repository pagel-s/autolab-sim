"""Online transit from native PhysX range returns and a frozen nominal map.

No obstacle pose/size, collider name or live USD geometry reaches the planner.
One ideal horizontal 360-degree range plane, exact odometry and a conservative
disk footprint are used. This is not camera navigation or moving-obstacle SLAM.
"""
from copy import deepcopy
import heapq
import json
import math
from pathlib import Path

from .room_layout import expanded,segment_hits


def validate_config(config):
    if not isinstance(config,dict) or set(config)!={'schema_version','nominal_map','sensor','planner'} or config['schema_version']!='native-range-navigation-1':raise ValueError('Explicit range-navigation contract required')
    m=config['nominal_map'];s=config['sensor'];p=config['planner']
    if set(m)!={'bounds_xy_m','rectangles_xy_m'} or len(m['bounds_xy_m'])!=4 or not isinstance(m['rectangles_xy_m'],list):raise ValueError('Explicit nominal map required')
    for r in [m['bounds_xy_m'],*m['rectangles_xy_m']]:
        if not isinstance(r,list) or len(r)!=4 or any(type(v)not in(int,float) or not math.isfinite(v) for v in r) or r[0]>=r[2] or r[1]>=r[3]:raise ValueError('Finite ordered map rectangles required')
    if s!=dict(range_m=3.,height_m=.38,angular_step_degrees=2,period_steps=80,min_range_m=.05):raise ValueError('Supported ideal 3 Hz horizontal range sensor required')
    if p!=dict(grid_m=.1,robot_radius_m=.55,guard_margin_m=.04,max_replans=16,lookahead_m=1.3):raise ValueError('Supported conservative disk/grid planning contract required')
    return deepcopy(config)


class OnlineMap:
    """Persistent endpoint occupancy. Unknown space is not assumed occupied.

    Repeated scans guard transit while new occupied cells trigger replanning.
    No free-space clearing or moving-object tracking is implemented.
    """
    def __init__(self,config):
        self.cfg=validate_config(config);self.cells=set();self.grid=config['planner']['grid_m'];self.map=config['nominal_map']

    def update(self,points):
        old=len(self.cells)
        for point in points:
            if len(point)!=3 or any(type(v)not in(int,float) or not math.isfinite(v) for v in point):raise ValueError('Finite measured endpoints required')
            x,y=point[:2]
            if any(r[0]-.025<=x<=r[2]+.025 and r[1]-.025<=y<=r[3]+.025 for r in self.map['rectangles_xy_m']):continue
            self.cells.add((math.floor(x/self.grid),math.floor(y/self.grid)))
        return len(self.cells)-old

    def measured_rectangles(self):
        g=self.grid
        return [[x*g,y*g,(x+1)*g,(y+1)*g] for x,y in sorted(self.cells)]

    def blockers(self,extra=0.):
        p=self.cfg['planner'];radius=p['robot_radius_m']+p['guard_margin_m']+extra
        return [expanded(r,radius) for r in [*self.map['rectangles_xy_m'],*self.measured_rectangles()]]

    def blocked(self,start,goal):
        distance=math.dist(start,goal);look=self.cfg['planner']['lookahead_m']
        end=[start[k]+(goal[k]-start[k])*min(1.,look/max(distance,1e-12)) for k in range(2)]
        p=self.cfg['planner'];margin=p['robot_radius_m']+p['guard_margin_m']
        return any(segment_hits(start,end,expanded(r,margin)) for r in self.measured_rectangles())

    def plan(self,start,goal):
        """A* with explicit endpoints, conservative cells and exact shortcuts."""
        g=self.grid;bounds=self.map['bounds_xy_m'];radius=self.cfg['planner']['robot_radius_m']+self.cfg['planner']['guard_margin_m']
        obstacles=self.blockers();conservative=self.blockers(g/math.sqrt(2));interior=[bounds[0]+radius,bounds[1]+radius,bounds[2]-radius,bounds[3]-radius]
        def clear(a,b):return all(interior[k]<=q[k]<=interior[k+2] for q in (a,b) for k in range(2)) and not any(segment_hits(a,b,r) for r in obstacles)
        if not clear(start,start) or not clear(goal,goal):raise ValueError('Online route endpoint is occupied')
        if clear(start,goal):return [list(start),list(goal)]
        nx=math.ceil((bounds[2]-bounds[0])/g);ny=math.ceil((bounds[3]-bounds[1])/g)
        if nx*ny>20000:raise ValueError('Online grid budget exceeded')
        def xy(k):return [bounds[0]+(k[0]+.5)*g,bounds[1]+(k[1]+.5)*g]
        blocked=set()
        for r in conservative:
            for x in range(max(0,math.floor((r[0]-bounds[0])/g)),min(nx,math.ceil((r[2]-bounds[0])/g)+1)):
                for y in range(max(0,math.floor((r[1]-bounds[1])/g)),min(ny,math.ceil((r[3]-bounds[1])/g)+1)):blocked.add((x,y))
        def free(k):return 0<=k[0]<nx and 0<=k[1]<ny and k not in blocked and all(interior[a]<=xy(k)[a]<=interior[a+2] for a in range(2))
        starts=[];ends=set()
        for point,result in ((start,starts),(goal,ends)):
            cx=int((point[0]-bounds[0])/g);cy=int((point[1]-bounds[1])/g)
            for x in range(cx-3,cx+4):
                for y in range(cy-3,cy+4):
                    k=(x,y)
                    if free(k) and math.dist(point,xy(k))<=4*g and clear(point,xy(k)):
                        if isinstance(result,list):result.append(k)
                        else:result.add(k)
        queue=[];cost={};parent={};closed=set()
        for k in starts:cost[k]=math.dist(start,xy(k));parent[k]=None;heapq.heappush(queue,(cost[k]+math.dist(xy(k),goal),cost[k],k))
        terminal=None
        while queue:
            _,value,k=heapq.heappop(queue)
            if k in closed:continue
            closed.add(k)
            if k in ends:terminal=k;break
            for dx,dy in ((-1,0),(1,0),(0,-1),(0,1),(-1,-1),(-1,1),(1,-1),(1,1)):
                other=(k[0]+dx,k[1]+dy)
                if not free(other) or dx and dy and (not free((k[0]+dx,k[1])) or not free((k[0],k[1]+dy))):continue
                candidate=value+g*math.hypot(dx,dy)
                if candidate<cost.get(other,math.inf):cost[other]=candidate;parent[other]=k;heapq.heappush(queue,(candidate+math.dist(xy(other),goal),candidate,other))
        if terminal is None:raise ValueError('No route through observed occupancy and nominal map')
        path=[list(goal)];k=terminal
        while k is not None:path.append(xy(k));k=parent[k]
        path.append(list(start));path.reverse();result=[path[0]];i=0
        while i<len(path)-1:
            j=len(path)-1
            while j>i+1 and not clear(path[i],path[j]):j-=1
            if not clear(path[i],path[j]):raise ValueError('Grid edge failed exact final clearance')
            result.append(path[j]);i=j
        return result


class NativeRangeSensor:
    """Actual PhysX raycasts; names stay in private scan evidence only."""
    def __init__(self,config,origin,world,output,query=None):
        self.cfg=validate_config(config)['sensor'];self.origin=list(origin);self.world=world;self.output=Path(output);self.serial=0
        if query is None:
            from omni.physx import get_physx_scene_query_interface
            query=get_physx_scene_query_interface()
        self.query=query

    def scan(self,base,step):
        local=[base[0],base[1],self.cfg['height_m']];origin=[local[k]+self.origin[k] for k in range(3)];rays=[]
        for degree in range(0,360,self.cfg['angular_step_degrees']):
            angle=math.radians(degree);direction=[math.cos(angle),math.sin(angle),0.];hits=[]
            def report(hit):
                path=hit.collision
                if '/Mobile/' not in path and '/Arm/' not in path and '/PickSample' not in path and self.cfg['min_range_m']<=hit.distance<=self.cfg['range_m']:
                    hits.append(dict(distance_m=float(hit.distance),point_m=[float(hit.position[k])-self.origin[k] for k in range(3)],collision=path))
                return True
            self.query.raycast_all(tuple(origin),tuple(direction),self.cfg['range_m'],report)
            rays.append(dict(degrees=degree,hit=min(hits,key=lambda h:h['distance_m']) if hits else None))
        self.serial+=1;scan=dict(world=self.world,scan_id=self.serial,step=step,origin_m=local,range_m=self.cfg['range_m'],rays=rays,
            scope='Native PhysX ray queries. Ideal horizontal range returns; own-body hits excluded. Collision identities are private audit fields, not planner inputs.')
        with (self.output/f'range-scans-world-{self.world}.jsonl').open('a') as stream:stream.write(json.dumps(scan)+'\n')
        latest=self.output/f'range-scan-world-{self.world}.json';temp=latest.with_suffix('.tmp');temp.write_text(json.dumps(scan)+'\n');temp.replace(latest)
        return scan


class OnlineTransit:
    def __init__(self,config,sensor,event):
        self.cfg=validate_config(config);self.sensor=sensor;self.map=OnlineMap(config);self.event=event;self.last_scan=-10**9;self.last_scan_id=None;self.replans=0

    def target(self,state,base,goal,step):
        if 'online_path'not in state:state.update(online_path=[list(goal)],online_path_index=0)
        if step-self.last_scan>=self.cfg['sensor']['period_steps']:
            scan=self.sensor.scan(base,step);self.last_scan=step;self.last_scan_id=scan['scan_id']
            added=self.map.update([ray['hit']['point_m'] for ray in scan['rays'] if ray['hit']])
            if added:self.event(outcome='range_occupancy_updated',scan_id=scan['scan_id'],new_cells=added,total_cells=len(self.map.cells))
        path=state['online_path'];index=state['online_path_index']
        while index<len(path)-1 and math.dist(base,path[index])<.005:index+=1
        state['online_path_index']=index;target=path[index]
        if self.map.blocked(base,target):
            self.replans+=1
            if self.replans>self.cfg['planner']['max_replans']:raise ValueError('Online replan budget exhausted')
            path=self.map.plan(base,goal);state.update(online_path=path[1:],online_path_index=0)
            self.event(outcome='range_replanned',scan_id=self.last_scan_id,start_m=list(base),goal_m=list(goal),waypoints_m=path,
                occupied_cells=[list(c) for c in sorted(self.map.cells)],planner_input='Nominal map + range endpoint cells + exact odometry; no obstacle identities/poses/sizes',replans=self.replans)
            return path[1],True
        return target,False

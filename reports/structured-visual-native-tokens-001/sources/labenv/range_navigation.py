"""Online transit from native PhysX range returns and a frozen nominal map.

No unmapped obstacle pose/size, collider name or live USD geometry reaches the planner.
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
    if not isinstance(config,dict) or set(config)!={'schema_version','nominal_map','sensor','planner'} or config['schema_version']not in ('native-range-navigation-1','native-range-navigation-2','native-range-navigation-3','native-range-navigation-4'):raise ValueError('Explicit range-navigation contract required')
    m=config['nominal_map'];s=config['sensor'];p=config['planner']
    fields={'bounds_xy_m','rectangles_xy_m'}|({'colliders_xyz_m'} if config['schema_version'] in ('native-range-navigation-3','native-range-navigation-4') else set())
    if set(m)!=fields or len(m['bounds_xy_m'])!=4 or not isinstance(m['rectangles_xy_m'],list):raise ValueError('Explicit nominal map required')
    if 'colliders_xyz_m'in m:
        if not isinstance(m['colliders_xyz_m'],list) or not m['colliders_xyz_m']:raise ValueError('Frozen known collider heights required')
        for b in m['colliders_xyz_m']:
            if not isinstance(b,list) or len(b)!=6 or any(type(v)not in(int,float) or not math.isfinite(v) for v in b) or any(b[k]>=b[k+3] for k in range(3)):raise ValueError('Finite ordered known collider bounds required')
    for r in [m['bounds_xy_m'],*m['rectangles_xy_m']]:
        if not isinstance(r,list) or len(r)!=4 or any(type(v)not in(int,float) or not math.isfinite(v) for v in r) or r[0]>=r[2] or r[1]>=r[3]:raise ValueError('Finite ordered map rectangles required')
    if s!=dict(range_m=3.,height_m=.38,angular_step_degrees=2,period_steps=80,min_range_m=.05):raise ValueError('Supported ideal 3 Hz horizontal range sensor required')
    expected=dict(grid_m=.1,robot_radius_m=.55,guard_margin_m=.04,max_replans=16,lookahead_m=1.3)
    if config['schema_version']!='native-range-navigation-1':expected.update(endpoint_grid_m=.01,aligned_yaw_rad=.02)
    if p!=expected:raise ValueError('Supported conservative disk/grid planning contract required')
    return deepcopy(config)


class OnlineMap:
    """Persistent endpoint occupancy. Unknown space is not assumed occupied.

    Repeated scans guard transit while new occupied cells trigger replanning.
    No free-space clearing or moving-object tracking is implemented.
    """
    def __init__(self,config):
        self.cfg=validate_config(config);self.cells=set();self.grid=config['planner'].get('endpoint_grid_m',config['planner']['grid_m']);self.map=config['nominal_map'];self.footprint=None;self.layers=None;self.radius=config['planner']['robot_radius_m']

    def use_footprint(self,footprint):
        from .native_footprint import yaw_envelope
        b=footprint['bounds_xy_m'];r=footprint['rotation_radius_m']
        if len(b)!=4 or any(not math.isfinite(v) for v in [*b,r]) or b[0]>=b[2] or b[1]>=b[3] or not 0<r<1.5:raise ValueError('Bounded measured robot collision envelope required')
        self.footprint=yaw_envelope(b,self.cfg['planner']['aligned_yaw_rad']);self.radius=max(self.radius,r)
        if self.cfg['schema_version'] in ('native-range-navigation-3','native-range-navigation-4'):
            pieces=footprint.get('colliders_local_bounds_xyz_m')
            if not isinstance(pieces,list) or not pieces:raise ValueError('Measured own-collider height layers required')
            self.layers=[]
            for p in pieces:
                if len(p)!=6 or any(not math.isfinite(v) for v in p) or any(p[k]>=p[k+3] for k in range(3)):raise ValueError('Finite nondegenerate own collision bounds required')
                self.layers.append((yaw_envelope([p[0],p[1],p[3],p[4]],self.cfg['planner']['aligned_yaw_rad']),p[2],p[5]))

    def clear(self,start,goal,aligned=False):
        margin=self.cfg['planner']['guard_margin_m'];bounds=self.map['bounds_xy_m']
        if aligned:
            if self.footprint is None:raise ValueError('Measured footprint required before aligned planning')
            x0,y0,x1,y1=self.footprint
            interior=[bounds[0]-x0+margin,bounds[1]-y0+margin,bounds[2]-x1-margin,bounds[3]-y1-margin]
            def inflate(r,b):return [r[0]-b[2]-margin,r[1]-b[3]-margin,r[2]-b[0]+margin,r[3]-b[1]+margin]
            if self.layers is None:obstacles=[inflate(r,self.footprint) for r in self.map['rectangles_xy_m']]
            else:
                obstacles=[inflate([r[0],r[1],r[3],r[4]],b) for r in self.map['colliders_xyz_m'] for b,z0,z1 in self.layers if z0-margin<=r[5] and z1+margin>=r[2]]
            # Unknown returns remain full-height obstacles. No hidden cart
            # height or shape is used to make a corridor appear free.
            obstacles.extend(inflate(r,self.footprint) for r in self.measured_rectangles())
        else:
            radius=self.radius+margin;interior=[bounds[0]+radius,bounds[1]+radius,bounds[2]-radius,bounds[3]-radius];obstacles=self.blockers()
        return all(interior[k]<=q[k]<=interior[k+2] for q in (start,goal) for k in range(2)) and not any(segment_hits(start,goal,r) for r in obstacles)

    def plan_aligned(self,start,goal):
        """Rotation-clear transit to an anchor, then guarded straight +X travel.

        Anchors are searched from measured occupancy, not obstacle metadata.
        The enclosing rotation disk is never reduced to obtain a path.
        """
        if not self.clear(goal,goal,aligned=True):raise ValueError('Observed aligned goal is occupied')
        for distance in (.2,.3,.4,.5,.6,.7,.8,.9,1.,1.1,1.2,1.3,1.4,1.5,1.6):
            anchor=[goal[0]-distance,goal[1]]
            if not self.clear(anchor,goal,aligned=True) or not self.clear(anchor,anchor):continue
            try:return self.plan(start,anchor)+[list(goal)]
            except ValueError:continue
        raise ValueError('No rotation-clear anchor for the observed aligned approach')

    def plan_departure(self,start,goal):
        """Reverse with fixed heading until a complete rotation disk is clear."""
        for distance in (.2,.3,.4,.5,.6,.7,.8,.9,1.,1.1,1.2,1.3,1.4,1.5,1.6):
            anchor=[start[0]-distance,start[1]]
            if not self.clear(start,anchor,aligned=True) or not self.clear(anchor,anchor):continue
            aligned=not self.clear(goal,goal)
            try:path=self.plan_aligned(anchor,goal) if aligned else self.plan(anchor,goal)
            except ValueError:continue
            return [list(start),*path],aligned
        raise ValueError('No observed rotation-clear departure corridor')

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
        p=self.cfg['planner'];radius=self.radius+p['guard_margin_m']+extra
        return [expanded(r,radius) for r in [*self.map['rectangles_xy_m'],*self.measured_rectangles()]]

    def blocked(self,start,goal):
        distance=math.dist(start,goal);look=self.cfg['planner']['lookahead_m']
        end=[start[k]+(goal[k]-start[k])*min(1.,look/max(distance,1e-12)) for k in range(2)]
        p=self.cfg['planner'];margin=self.radius+p['guard_margin_m']
        return any(segment_hits(start,end,expanded(r,margin)) for r in self.measured_rectangles())

    def plan(self,start,goal):
        """A* with explicit endpoints, conservative cells and exact shortcuts."""
        g=self.cfg['planner']['grid_m'];bounds=self.map['bounds_xy_m'];radius=self.radius+self.cfg['planner']['guard_margin_m']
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

    def scan(self,base,step,footprint=None):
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
        if footprint is not None:scan['robot_collision_envelope']=footprint
        with (self.output/f'range-scans-world-{self.world}.jsonl').open('a') as stream:stream.write(json.dumps(scan)+'\n')
        latest=self.output/f'range-scan-world-{self.world}.json';temp=latest.with_suffix('.tmp');temp.write_text(json.dumps(scan)+'\n');temp.replace(latest)
        return scan


class StationAlignment:
    """Bounded lateral correction and heading settling at a rotation-clear anchor.

    The caller must certify the full rotation disk on every control step. No
    unqualified turn is performed inside the narrower station approach corridor.
    """
    def __init__(self,base,goal_y):
        self.start=list(base);self.goal_y=goal_y;self.cross_goal_y=goal_y;self.before_turn_y=None;self.last_turn_drift_y=None;self.phase='cross_align';self.corrections=0;self.settled=0

    @staticmethod
    def turn(error):
        error=math.atan2(math.sin(error),math.cos(error));return max(-.2,min(.2,2*error)),error

    def step(self,x,y,yaw):
        if math.dist([x,y],self.start)>.05:raise ValueError('Station alignment left its bounded anchor region')
        dy=self.cross_goal_y-y
        if self.phase=='cross_align':
            if abs(dy)<.0005:self.phase='face_forward';self.before_turn_y=y;return 0.,0.,False
            angular,error=self.turn(math.copysign(math.pi/2,dy)-yaw)
            if abs(error)<.008:self.phase='cross_translate'
            return 0.,angular,False
        if self.phase=='cross_translate':
            if abs(dy)<.0005:self.phase='face_forward';self.before_turn_y=y;return 0.,0.,False
            angular,error=self.turn(math.copysign(math.pi/2,dy)-yaw)
            return (min(.02,max(.001,1.5*abs(dy))) if abs(error)<.02 else 0.),angular,False
        if self.phase=='face_forward':
            angular,error=self.turn(-yaw)
            if abs(error)<.004:self.phase='settle';self.settled=0
            return 0.,angular,False
        if self.phase=='settle':
            self.settled+=1
            if self.settled<60:return 0.,0.,False
            if abs(self.goal_y-y)<.0015 and abs(yaw)<.006:return 0.,0.,True
            self.corrections+=1
            if self.corrections>2:raise ValueError('Station alignment exhausted correction budget')
            self.last_turn_drift_y=y-self.before_turn_y
            if abs(self.last_turn_drift_y)>.02:raise ValueError('Observed alignment turn drift exceeded bounded compensation')
            # Infer the next lateral target from this robot's observed turn
            # displacement. No cart pose or preassigned drift reaches control.
            self.cross_goal_y=self.goal_y-self.last_turn_drift_y
            self.phase='cross_align';return 0.,0.,False
        raise ValueError('Unknown station alignment phase')


class SmallAngleStationAlignment(StationAlignment):
    """Bounded forward/return manoeuvre instead of repeated quarter-turns.

    Every position still requires a rotation-clear disk from the caller. The
    original 50 mm region, 1.5 mm lateral tolerance, two-correction budget and
    final heading/settling checks are retained. This uses own odometry only.
    """
    def __init__(self,base,goal_y):
        super().__init__(base,goal_y);self.phase='small_align';self.cycle_x=None;self.angle=None

    @staticmethod
    def turn(error):
        angular,error=StationAlignment.turn(error)
        # Native attempt 007 stalled at ~4.6 mrad of residual yaw: wheel
        # targets below the platform's friction dead zone made negligible
        # progress. A bounded minimum effort crosses the unchanged 4 mrad
        # phase threshold; at the control period it commands at most 2 mrad.
        if abs(error)>=.004 and abs(angular)<.06:angular=math.copysign(.06,error)
        return angular,error

    def step(self,x,y,yaw):
        if math.dist([x,y],self.start)>.05:raise ValueError('Station alignment left its bounded anchor region')
        if self.phase=='small_align':
            if abs(self.cross_goal_y-y)<.0005:
                self.phase='face_forward';self.before_turn_y=y;return 0.,0.,False
            if self.cycle_x is None:
                self.cycle_x=x;self.angle=max(-.35,min(.35,math.atan2(self.cross_goal_y-y,.025)))
            angular,error=self.turn(self.angle-yaw)
            if abs(error)<.004:self.phase='small_translate'
            return 0.,angular,False
        if self.phase=='small_translate':
            dx=self.cycle_x+.025-x
            if dx<.0005:self.phase='face_forward';self.before_turn_y=y;return 0.,0.,False
            angular,error=self.turn(self.angle-yaw)
            return (min(.02,max(.001,1.5*dx)) if abs(error)<.02 else 0.),angular,False
        if self.phase=='face_forward':
            angular,error=self.turn(-yaw)
            if abs(error)<.004:self.phase='small_return'
            return 0.,angular,False
        if self.phase=='small_return':
            dx=(self.cycle_x if self.cycle_x is not None else self.start[0])-x
            angular,error=self.turn(-yaw)
            if abs(dx)<.0005:self.phase='settle';self.settled=0;return 0.,0.,False
            return (math.copysign(min(.02,max(.001,1.5*abs(dx))),dx) if abs(error)<.02 else 0.),angular,False
        result=super().step(x,y,yaw)
        if self.phase=='cross_align':self.phase='small_align';self.cycle_x=self.angle=None
        return result


def aligned_forward_reachable(base,goal,yaw):
    """The +X wheel skill cannot execute a backwards or lateral corridor.

    Clearance of a swept fixed-orientation footprint does not establish
    differential-drive reachability. Keep the existing heading/lateral limits.
    """
    return abs(yaw)<.008 and (math.dist(base,goal)<.005 or goal[0]>base[0] and abs(goal[1]-base[1])<.0015)


class OnlineTransit:
    def __init__(self,config,sensor,event):
        self.cfg=validate_config(config);self.sensor=sensor;self.map=OnlineMap(config);self.event=event;self.last_scan=-10**9;self.last_scan_id=None;self.replans=0

    def target(self,state,base,goal,step,yaw=None,footprint=None,reverse=False):
        if self.cfg['schema_version']!='native-range-navigation-1':return self.oriented_target(state,base,goal,step,yaw,footprint,reverse)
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

    def oriented_target(self,state,base,goal,step,yaw,footprint,reverse):
        fresh='online_path'not in state
        if fresh:state.update(online_path=[list(goal)],online_path_index=0,online_mode='transit')
        if fresh or step-self.last_scan>=self.cfg['sensor']['period_steps']:
            envelope=footprint();self.map.use_footprint(envelope)
            scan=self.sensor.scan(base,step,envelope);self.last_scan=step;self.last_scan_id=scan['scan_id']
            added=self.map.update([r['hit']['point_m'] for r in scan['rays'] if r['hit']])
            if added:self.event(outcome='range_occupancy_updated',scan_id=scan['scan_id'],new_cells=added,total_cells=len(self.map.cells))
        if reverse:
            state['online_mode']='aligned_reverse'
            if abs(yaw)>self.cfg['planner']['aligned_yaw_rad'] or not self.map.clear(base,goal,aligned=True):raise ValueError('Observed reverse corridor or heading is uncertified')
            return goal,False
        if state['online_mode']=='aligned_departure':
            anchor=state['online_path'][0]
            if abs(yaw)>self.cfg['planner']['aligned_yaw_rad'] or not self.map.clear(base,anchor,aligned=True):raise ValueError('Observed aligned departure became uncertified')
            if math.dist(base,anchor)<.005:
                state.update(online_mode='transit',online_path_index=1)
                self.event(outcome='range_departure_completed',scan_id=self.last_scan_id,base_m=list(base),yaw_rad=yaw)
                return state['online_path'][1],True
            return anchor,False
        if fresh and not self.map.clear(base,base):
            if abs(yaw)>.008:raise ValueError('Departure requires an already aligned heading')
            self.replans+=1
            if self.replans>self.cfg['planner']['max_replans']:raise ValueError('Online replan budget exhausted')
            path,aligned=self.map.plan_departure(base,goal)
            state.update(online_path=path[1:],online_path_index=0,online_aligned=aligned,online_mode='aligned_departure')
            self.event(outcome='range_replanned',scan_id=self.last_scan_id,start_m=list(base),goal_m=list(goal),waypoints_m=path,aligned_departure_segment=True,aligned_final_segment=aligned,
                rotation_radius_m=self.map.radius,aligned_bounds_xy_m=self.map.footprint,occupied_cells=[list(c) for c in sorted(self.map.cells)],
                planner_input='Frozen nominal map + measured endpoints and own collision envelope; reverse before rotation. No unmapped obstacle geometry.',replans=self.replans)
            return path[1],True
        path=state['online_path'];index=state['online_path_index']
        while index<len(path)-1 and math.dist(base,path[index])<.005:index+=1
        state['online_path_index']=index;target=path[index]
        if state.get('online_aligned') and index==len(path)-1:
            if state['online_mode']=='transit':
                alignment=SmallAngleStationAlignment if self.cfg['schema_version']=='native-range-navigation-4' else StationAlignment
                state['online_mode']='align_at_anchor';state['online_alignment']=alignment(base,goal[1])
                self.event(outcome='range_alignment_started',scan_id=self.last_scan_id,base_m=list(base),goal_y_m=goal[1])
            if state['online_mode']=='align_at_anchor':
                if not self.map.clear(base,base):raise ValueError('Observed station alignment disk became occupied')
                aligner=state['online_alignment'];prior_phase=aligner.phase
                v,angular,done=aligner.step(*base,yaw);state['online_alignment_velocity']=(v,angular)
                if prior_phase!=aligner.phase:self.event(outcome='range_alignment_phase',phase=aligner.phase,corrections=aligner.corrections,base_m=list(base),yaw_rad=yaw,observed_turn_drift_y_m=aligner.last_turn_drift_y,lateral_target_y_m=aligner.cross_goal_y)
                if done:
                    state['online_mode']='aligned';self.event(outcome='range_alignment_completed',scan_id=self.last_scan_id,base_m=list(base),yaw_rad=yaw,lateral_error_m=goal[1]-base[1])
                return target,done
            if not self.map.clear(base,goal,aligned=True):raise ValueError('Observed aligned corridor became occupied')
            if state['online_mode']=='aligned' and abs(yaw)>self.cfg['planner']['aligned_yaw_rad']:raise ValueError('Aligned approach exceeded qualified yaw envelope')
            return target,False
        if (not state.get('online_aligned') and not self.map.clear(goal,goal)) or self.map.blocked(base,target):
            self.replans+=1
            if self.replans>self.cfg['planner']['max_replans']:raise ValueError('Online replan budget exhausted')
            aligned=not self.map.clear(goal,goal)
            already_aligned=aligned and aligned_forward_reachable(base,goal,yaw) and self.map.clear(base,goal,aligned=True)
            if already_aligned:path=[list(base),list(goal)]
            else:path=self.map.plan_aligned(base,goal) if aligned else self.map.plan(base,goal)
            state.update(online_path=path[1:],online_path_index=0,online_aligned=aligned,online_mode='aligned' if already_aligned else 'transit')
            self.event(outcome='range_replanned',scan_id=self.last_scan_id,start_m=list(base),goal_m=list(goal),waypoints_m=path,aligned_final_segment=aligned,
                rotation_radius_m=self.map.radius,aligned_bounds_xy_m=self.map.footprint,occupied_cells=[list(c) for c in sorted(self.map.cells)],
                planner_input='Nominal map + measured range endpoint cells + own measured collision envelope + exact odometry; no obstacle identities/poses/sizes',replans=self.replans)
            return path[1],True
        return target,False

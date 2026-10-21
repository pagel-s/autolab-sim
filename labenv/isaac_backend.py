"""Contact-based Isaac adapter. Privileged robot skills stay behind the agent API.

The move_tcp method is the lower-level controller seam. This is not a learned
controller, collision-aware planner, Gym vectorization wrapper, or fracture model.
"""
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from workflow_runtime import Evidence
from recorded_materials import RecordedCompression
from recorded_biology import RecordedPlate
from recorded_biology_controls import ControlledPlate


class IsaacBackend:
    evidence_mode = 'isaac'

    def __init__(self, *, headless=True, render_dir=None):
        from isaacsim import SimulationApp
        from labenv.isaac_gpu import simulation_app_config
        self.app = SimulationApp(simulation_app_config({'headless': headless, 'width': 960, 'height': 720}))
        global np
        import numpy as np
        from isaacsim.core.utils.extensions import enable_extension
        enable_extension('isaacsim.robot.manipulators.examples')
        enable_extension('isaacsim.robot_motion.motion_generation')
        self.world = None
        self.render_dir = Path(render_dir) if render_dir else None
        if self.render_dir: self.render_dir.mkdir(parents=True, exist_ok=True)
        self.reset_count = 0

    def reset(self, config, seed, fault, advance, record):
        from pxr import UsdGeom, UsdPhysics, PhysxSchema, Gf
        from isaacsim.core.utils.stage import open_stage
        from isaacsim.core.api import World
        from isaacsim.core.prims import SingleRigidPrim
        from isaacsim.core.api.sensors import RigidContactView
        from isaacsim.robot.manipulators.examples.franka import Franka, KinematicsSolver
        from isaacsim.sensors.camera import Camera
        self.safety_active = False
        self.allowed_finger_sample = None
        self.collision_events = []
        self.peak_unintended_contact_N = 0.
        self.config = config
        self.advance = advance
        self.record = record
        self.fault = fault
        self.injected = False
        self.physics_steps = 0
        self.measurements = []
        self.sources = {}
        self.sample_sources = {}
        for sample_config in config['samples']:
            bound = {}
            for step, provider in {**config['providers'], **sample_config.get('providers', {})}.items():
                if provider['kind']=='bear_record':
                    bound[step] = RecordedCompression(**{k:v for k,v in provider.items() if k!='kind'})
                elif provider['kind']=='cell_free_record': bound[step] = RecordedPlate()
                elif provider['kind']=='cell_free_controls': bound[step] = ControlledPlate(provider['lysate'])
            self.sample_sources[sample_config['id']] = bound
        for step, provider in config['providers'].items():
            if provider['kind'] == 'bear_record':
                self.sources[step] = RecordedCompression(**{k:v for k,v in provider.items() if k!='kind'})
            elif provider['kind'] == 'cell_free_record':
                self.sources[step] = RecordedPlate()
            elif provider['kind'] == 'cell_free_controls':
                self.sources[step] = ControlledPlate(provider['lysate'])
            elif provider['kind'] not in ('support_force', 'programmed_exposure'):
                raise ValueError('unsupported outcome provider')
        if self.world is not None:
            self.world.stop()
            self.world.clear()
            World.clear_instance()
            self.contacts = None
            self.camera = None
        open_stage(config['stage_path'])
        self.world = World(stage_units_in_meters=1, physics_dt=1/240, rendering_dt=1/30,
                           physics_prim_path='/World/Physics')
        stage = self.world.stage
        # Replace the template's referenced station instances from the layout.
        for prim in list(stage.GetPrimAtPath('/World').GetChildren()):
            if prim.GetName() != 'Sample' and prim.HasAuthoredReferences():
                stage.RemovePrim(prim.GetPath())
        for instance in config['layout']['instances']:
            prim = UsdGeom.Xform.Define(stage, '/World/'+instance['id'])
            prim.GetPrim().GetReferences().AddReference(str(Path(config['asset_root'])/instance['asset']))
            prim.ClearXformOpOrder()
            prim.AddTranslateOp().Set(Gf.Vec3d(*instance['position']))
        base = np.array(config['layout']['robot_base'])
        UsdGeom.Xformable(stage.GetPrimAtPath('/World/RobotMount')).GetOrderedXformOps()[0].Set(Gf.Vec3d(*base))
        UsdGeom.Xformable(stage.GetPrimAtPath('/World/RobotMountPlate')).GetOrderedXformOps()[0].Set(Gf.Vec3d(*(base+[0,0,-.01])))
        self.sample_prims = {}
        self.sample_contacts = {}
        self.initial_offsets = {}
        rng = np.random.default_rng(seed)
        for i, specimen in enumerate(config['samples']):
            path = str(Path(specimen['rigid_body_prim']).parent)
            if not stage.GetPrimAtPath(path):
                obj = UsdGeom.Xform.Define(stage,path)
                obj.GetPrim().GetReferences().AddReference(str(Path(config['asset_root'])/specimen.get('asset','specimen.usda')))
                obj.AddTranslateOp()
            jitter = rng.uniform(-config['initial_xy_jitter_m'],config['initial_xy_jitter_m'],2)
            self.initial_offsets[specimen['id']] = jitter.tolist()
            initial = self.frame(specimen['initial_location'])+np.array([*jitter,0.])
            UsdGeom.Xformable(stage.GetPrimAtPath(path)).GetOrderedXformOps()[0].Set(Gf.Vec3d(*initial))
            if specimen.get('initial_yaw_deg',0):
                UsdGeom.Xformable(stage.GetPrimAtPath(path)).AddRotateZOp().Set(float(specimen['initial_yaw_deg']))
            obj = self.world.scene.add(SingleRigidPrim(specimen['rigid_body_prim'],name='sample_'+str(i)))
            self.sample_prims[specimen['id']] = obj
            source = next(iter(self.sample_sources[specimen['id']].values()), None)
            UsdPhysics.MassAPI(stage.GetPrimAtPath(specimen['rigid_body_prim'])).GetMassAttr().Set(specimen.get('mass_kg',getattr(source,'mass_kg',.075)))
        self.initial_offset = self.initial_offsets[config['samples'][0]['id']]
        robot_config = config['motion']['robot']
        self.robot = self.world.scene.add(Franka('/World/Robot', position=base,
            orientation=np.array(robot_config['orientation_wxyz']), end_effector_prim_name='panda_hand',
            gripper_open_position=np.array([.04,.04])))
        for path, position in config['motion']['joint_initial_positions'].items():
            prim = stage.GetPrimAtPath('/World/'+path)
            if not prim: raise ValueError('configured joint is absent')
            UsdPhysics.DriveAPI(prim,'linear').GetTargetPositionAttr().Set(position)
        for prim in stage.Traverse():
            if prim.HasAPI(UsdPhysics.CollisionAPI):
                contact = PhysxSchema.PhysxCollisionAPI.Apply(prim)
                contact.CreateContactOffsetAttr(.001)
                contact.CreateRestOffsetAttr(0)
        self.robot.set_joints_default_state(positions=np.array(robot_config['default_joints']))
        self.extra_contact_filters = []
        self.configure_scene(stage)
        stations = list(config['motion']['stations'])
        self.support_index = {s: i+2 for i,s in enumerate(stations)}
        filters = ['/World/Robot/panda_leftfinger', '/World/Robot/panda_rightfinger'] + [
            '/World/'+s+'/'+config['motion']['stations'][s]['support'] for s in stations]
        self.extra_contact_start = len(filters)
        filters += self.extra_contact_filters
        for specimen in config['samples']:
            self.sample_contacts[specimen['id']] = RigidContactView(specimen['rigid_body_prim'], filter_paths_expr=filters, max_contact_count=512)
        self.robot_link_paths = ['/World/Robot/panda_link'+str(i) for i in range(1,8)] + ['/World/Robot/panda_hand','/World/Robot/panda_leftfinger','/World/Robot/panda_rightfinger']
        sample_paths = {s['rigid_body_prim'] for s in config['samples']}
        self.obstacle_paths = ['/World/Bench','/World/Floor'] + sorted(str(p.GetPath()) for p in stage.Traverse() if p.HasAPI(UsdPhysics.RigidBodyAPI) and not str(p.GetPath()).startswith('/World/Robot') and str(p.GetPath()) not in sample_paths)
        self.sample_filter_start = len(self.obstacle_paths)
        self.obstacle_paths += [s['rigid_body_prim'] for s in config['samples']]
        self.robot_contacts = RigidContactView(self.robot_link_paths,filter_paths_expr=[self.obstacle_paths for _ in self.robot_link_paths],max_contact_count=2048)
        self.self_contacts = RigidContactView(self.robot_link_paths,filter_paths_expr=[self.robot_link_paths for _ in self.robot_link_paths],max_contact_count=2048)
        self.world.reset()
        for view in self.sample_contacts.values():view.initialize(self.world.physics_sim_view)
        self.robot_contacts.initialize(self.world.physics_sim_view)
        self.self_contacts.initialize(self.world.physics_sim_view)
        self.select_sample(config['samples'][0]['id'])
        self.ik = KinematicsSolver(self.robot)
        self.ik.get_kinematics_solver().set_robot_base_pose(*self.robot.get_world_pose())
        self.camera = Camera('/World/Camera',resolution=(960,720))
        self.camera.initialize()
        self.grip('open')
        self.tare = {s: float(self.contacts.get_contact_force_matrix(dt=1/240)[0,i,2]) for s,i in self.support_index.items()}
        self.last_force = {}
        self.reset_count += 1
        self.snap('initial')
        self.safety_active = config.get('physical_safety', {}).get('monitor_contacts', False)

    def configure_scene(self, stage):
        """Optional scene extension before contact sensors initialize."""
        pass

    def tick(self):
        self.world.step(render=self.physics_steps%8==0)
        self.physics_steps += 1
        self.advance(1/240)
        if self.safety_active:self.check_contacts()

    def select_sample(self, sid):
        self.active_sid = sid
        self.sample = self.sample_prims[sid]
        self.contacts = self.sample_contacts[sid]
        self.sources = self.sample_sources[sid]

    def check_contacts(self):
        forces = np.linalg.norm(self.robot_contacts.get_contact_force_matrix(dt=1/240),axis=-1)
        for i,s in enumerate(self.config['samples']):
            if s['id']==self.allowed_finger_sample:
                forces[-2:,self.sample_filter_start+i]=0
        self_forces = np.linalg.norm(self.self_contacts.get_contact_force_matrix(dt=1/240),axis=-1)
        if float(self_forces.max())>self.config.get('physical_safety',{}).get('contact_limit_N',1.):
            i,j=np.unravel_index(self_forces.argmax(),self_forces.shape)
            event=dict(link=self.robot_link_paths[i],obstacle=self.robot_link_paths[j],force_N=float(self_forces[i,j]),kind='self_contact')
            self.collision_events.append(event);self.record('unintended_contact',**event)
            raise RuntimeError('unintended robot self-contact')
        maximum = float(forces.max())
        self.peak_unintended_contact_N = max(self.peak_unintended_contact_N, maximum)
        threshold = self.config.get('physical_safety',{}).get('contact_limit_N',1.)
        if maximum > threshold:
            link,obstacle = np.unravel_index(forces.argmax(),forces.shape)
            event=dict(link=self.robot_link_paths[link],obstacle=self.obstacle_paths[obstacle],force_N=maximum,tcp_m=self.tcp().tolist(),sample_m=self.sample_pos().tolist())
            self.collision_events.append(event)
            self.record('unintended_contact',**event)
            raise RuntimeError('unintended robot contact')

    def settle(self, count):
        for _ in range(count): self.tick()

    def sample_pos(self):
        return self.sample.get_world_pose()[0]

    def tcp(self):
        return self.ik.compute_end_effector_pose()[0]

    def frame(self, station):
        from pxr import UsdGeom, Usd
        if station == 'robot_base': return np.array(self.config['layout']['robot_base'])
        relative = self.config['motion']['stations'][station]['load_frame']
        prim = self.world.stage.GetPrimAtPath(f'/World/{station}/{relative}')
        if not prim: raise ValueError('load frame is absent')
        return np.array(UsdGeom.Xformable(prim).ComputeLocalToWorldTransform(Usd.TimeCode.Default()).ExtractTranslation())

    def snap(self, name):
        if self.render_dir:
            from PIL import Image
            self.world.render()
            rgba = self.camera.get_rgba()
            if rgba is not None and rgba.size:
                Image.fromarray(rgba.astype(np.uint8)).save(self.render_dir/f'{self.reset_count}-{name}.png')

    def move_tcp(self, target, seconds=2):
        """Lower-level bounded-duration Cartesian control, using true proprioception.

        Internal/controller API, deliberately not an agent HTTP route. Dynamics
        and tracking checks remain active. No sample transforms are edited here.
        """
        target = np.asarray(target, dtype=float)
        if target.shape != (3,) or not np.isfinite(target).all() or not 0.1 <= seconds <= 10:
            raise ValueError('invalid Cartesian command')
        start = self.tcp().copy()
        for f in range(int(seconds*240)):
            alpha = min(1,(f+1)/(seconds*240))
            alpha = alpha*alpha*(3-2*alpha)
            if f%8==0:
                action, ok = self.ik.compute_inverse_kinematics(start+(target-start)*alpha,
                    np.array(self.config['motion']['robot']['tcp_orientation_wxyz']),
                    position_tolerance=.001,orientation_tolerance=.02)
                if not ok: raise RuntimeError('IK failed')
                self.robot.apply_action(action)
            self.tick()
        self.settle(80)
        error = float(np.linalg.norm(self.tcp()-target))
        # The last interpolated IK command precedes the exact endpoint. Give
        # the physical servo a bounded endpoint correction, never teleporting
        # joints/specimens or relaxing the motion/contact acceptance limits.
        corrections = 0
        while error > .001 and corrections < 3:
            action, ok = self.ik.compute_inverse_kinematics(target,
                np.array(self.config['motion']['robot']['tcp_orientation_wxyz']),
                position_tolerance=.0005, orientation_tolerance=.02)
            if not ok: raise RuntimeError('endpoint IK failed')
            self.robot.apply_action(action)
            self.settle(80)
            corrections += 1
            error = float(np.linalg.norm(self.tcp()-target))
        self.record('motion',target=target.tolist(),tracking_error_m=error,endpoint_corrections=corrections,tcp_m=self.tcp().tolist(),joints=self.robot.get_joint_positions().tolist())
        if error > .008: raise RuntimeError(f'blocked motion: {error:.4f} m')

    def grip(self, action):
        self.robot.apply_action(self.robot.gripper.forward(action))
        self.settle(200)
        if action=='close':
            forces = self.contacts.get_contact_force_matrix(dt=1/240)[0,:2]
            self.record('grasp',finger_forces_N=forces.tolist())
            if not np.all(np.linalg.norm(forces,axis=1)>.01):
                raise RuntimeError('bilateral finger contact not established')

    def inspect(self, sid):
        return None if self.fault=='identity_uncertain' else sid

    def pick(self, sid, station):
        self.select_sample(sid)
        self.allowed_finger_sample = sid
        profile = self.config['motion']['stations'][station]
        from .pick_approach import pick_transit
        retreat=self.frame(station)+profile['retreat'][-1] if profile.get('retreat') else None
        configured=profile.get('pick_transit',self.config['motion'].get('pick_transit',[]))
        transit=pick_transit(profile,self.config['motion'].get('pick_transit',[]),self.tcp(),retreat)
        self.record('pickup_route',station=station,direct_from_retreat=bool(configured) and not transit,
                    transit_waypoints=len(transit))
        for point in transit:
            self.move_tcp(self.frame(point['frame'])+point['offset'])
        p = self.sample_pos().copy()
        self.move_tcp(self.frame(station)+profile['pick_approach'])
        self.move_tcp(p+self.config['motion']['grasp_offset'])
        self.grip('close')
        self.move_tcp(self.frame(station)+profile['pick_lift'])
        # Every pickup must produce a measured lift, not just a close command.
        if self.sample_pos()[2]-p[2] < .01:
            raise RuntimeError('specimen did not follow gripper')
        self.snap('picked-'+station)

    def place(self, sid, source, station, destination):
        self.select_sample(sid)
        for point in self.config['motion']['routes'][f'{source}->{station}']:
            self.move_tcp(self.frame(point['frame'])+point['offset'])
        goal = self.frame(station)+[0,0,self.config['motion']['release_height_m']]
        if self.fault=='misaligned_load' and not self.injected and any(c in self.config['devices'].get(station,{}).get('capabilities',[]) for c in ('weigh','incubate')):
            goal += [.012,0,0]
            self.injected = True
        self.move_tcp(self.tcp()+goal-self.sample_pos(),1)
        self.grip('open')
        for offset in self.config['motion']['stations'][station]['retreat']:
            self.move_tcp(self.frame(station)+offset)
        self.allowed_finger_sample = None
        evidence = self.placement(sid,station,destination)
        self.snap('placed-'+station)
        return evidence

    def placement(self, sid, station, destination):
        self.select_sample(sid)
        positions, support = [], []
        for _ in range(120):
            self.tick()
            positions.append(self.sample_pos().copy())
            support.append(float(self.contacts.get_contact_force_matrix(dt=1/240)[0,self.support_index[station],2]))
        positions = np.asarray(positions)
        force = float(np.mean(support))
        error = float(np.linalg.norm(positions[-1]-self.frame(station)))
        drift = float(np.max(np.linalg.norm(positions-positions.mean(axis=0),axis=1)))
        clear = self.robot_clear_of_station(station)
        q = self.sample.get_world_pose()[1]
        tilt = float(np.degrees(np.arccos(np.clip(1-2*(q[1]**2+q[2]**2),-1,1))))
        yaw = float(np.degrees(np.arctan2(2*(q[0]*q[3]+q[1]*q[2]),1-2*(q[2]**2+q[3]**2))))
        limits = self.config.get('physical_safety',{})
        orientation_ok = tilt <= limits.get('max_tilt_deg',180.) and abs(yaw) <= limits.get('max_yaw_deg',180.)
        self.last_force[station] = force
        self.measurements.append(dict(sample=sid,tilt_deg=tilt,yaw_deg=yaw,orientation_ok=orientation_ok,station=station,position_m=positions[-1].tolist(),
            position_error_m=error,drift_m=drift,support_force_N=force,robot_clear=clear))
        return Evidence(sid,destination,drift<.0002 and force>.001 and orientation_ok,clear,error,'isaac_contact')

    def robot_clear_of_station(self,station):
        half=self.config.get('physical_safety',{}).get('clearance_half_extents_m')
        if half is None:return float(np.linalg.norm(self.tcp()-self.sample_pos()))>.12
        import carb
        from omni.physx import get_physx_scene_query_interface
        hits=[]
        def report(hit):
            if str(hit.rigid_body).startswith('/World/Robot/'):
                hits.append(str(hit.rigid_body))
            return True
        center=self.frame(station)+np.array([0,0,.04])
        get_physx_scene_query_interface().overlap_box(carb.Float3(*half),carb.Float3(*center),carb.Float4(0,0,0,1),report,False)
        self.record('robot_clearance',station=station,center_m=center.tolist(),half_extents_m=half,overlapping_robot_bodies=sorted(set(hits)))
        return not hits

    def readiness(self, sid, device, completed):
        evidence = self.placement(sid,device,device)
        return dict(sample_stable=evidence.settled and evidence.position_error_m<=.002,robot_clear=evidence.robot_clear,
            tare_valid=abs(self.tare[device])<.001,
            sample_centered=evidence.position_error_m<=.002,
            guard_clear=evidence.robot_clear,weighed=any(s.get('capability')=='weigh' and s['id'] in completed for s in self.config['workflow']['steps']))

    def duration(self, step):
        source = self.sources.get(step)
        return source.curve[-1][0] if isinstance(source, RecordedCompression) else self.config['providers'][step].get('duration_s', 0.)

    def await_job(self, seconds):
        self.record('instrument_wait',duration_s=seconds,clock_mode='discrete_event_replay')
        self.advance(seconds)

    def result(self, sid, step, jid, device):
        self.select_sample(sid)
        kind = self.config['providers'][step]['kind']
        if kind in ('bear_record','cell_free_record','cell_free_controls'): return self.sources[step].result(sid,jid)
        if kind == 'programmed_exposure':
            p = self.config['providers'][step]
            return dict(sample_id=sid, job_id=jid, provenance='simulated_sensor',
                        programmed_temperature_C=p['temperature_C'], programmed_duration_s=p['duration_s'],
                        limitation='Programmed discrete-event exposure; no thermal or reaction dynamics.')
        return dict(sample_id=sid,job_id=jid,provenance='simulated_sensor',
            mass_kg=(self.last_force[device]-self.tare[device])/9.81,
            calibration='uncalibrated support force estimate')

    def report(self):
        from pxr import UsdGeom, Usd
        instance_positions = {i['id']:list(UsdGeom.Xformable(self.world.stage.GetPrimAtPath('/World/'+i['id'])).ComputeLocalToWorldTransform(Usd.TimeCode.Default()).ExtractTranslation()) for i in self.config['layout']['instances']}
        return {'initial_offsets':self.initial_offsets,'collision_events':self.collision_events,'peak_unintended_contact_N':self.peak_unintended_contact_N,'contact_monitor_enabled':self.safety_active,'physics_steps':self.physics_steps,'placements':self.measurements,
                'initial_xy_offset_m':self.initial_offset,'reset_count':self.reset_count,
                'station_frames':{s:self.frame(s).tolist() for s in self.support_index},
                'instance_positions':instance_positions,
                'limitations':['privileged-state skill controller','no fracture simulation',
                               'configured station clearance uses current collider overlap; no continuous swept-volume guarantee' if self.config.get('physical_safety',{}).get('clearance_half_extents_m') else 'guard-clear is a TCP proxy',
                               'no collision-aware route planner']}

    def close(self):
        self.app.close()

"""REPORTS-ONLY actual PhysX/USD readback port; no SDK imports at module import.

Preview nodes are saved outputs of a fresh CPU job. They are never collision
objects. PhysX rigid custody, gravity and kinematic motion remain a separate
system. Calling this port requires future native qualification and a GPU lease.
"""
from copy import deepcopy
import hashlib
import json
import math
from pathlib import Path


# Explicit project root for direct owned entrypoints.
import sys as _project_sys
from pathlib import Path as _ProjectPath
_project_sys.path.insert(0, str(_ProjectPath(__file__).resolve().parents[2]))

from labenv.cpu_contact_contract_v1 import DOMAIN, require
from labenv.stored_elastic_room_contract_v1 import verify_native_properties


def rotate_xyzw(q, v):
    require(len(q) == 4 and abs(math.fsum(x*x for x in q)-1.) < 1e-5, 'Observed unit quaternion required')
    x,y,z,w=q; a,b,c=v
    uv=[y*c-z*b,z*a-x*c,x*b-y*a]
    uuv=[y*uv[2]-z*uv[1],z*uv[0]-x*uv[2],x*uv[1]-y*uv[0]]
    return [v[i]+2*(w*uv[i]+uuv[i]) for i in range(3)]


def boundary_faces(tetrahedra):
    faces={}
    for tet in tetrahedra:
        a,b,c,d=map(int,tet)
        require(len({a,b,c,d})==4, 'Degenerate tetrahedron')
        for f in ((b,c,d),(a,d,c),(a,b,d),(a,c,b)):
            key=tuple(sorted(f));faces.setdefault(key,[]).append(f)
    require(all(len(v)<=2 for v in faces.values()), 'Nonmanifold tetrahedral faces')
    return [list(v[0]) for key,v in sorted(faces.items()) if len(v)==1]


def retain_json(root, relative, payload):
    root=Path(root).resolve();path=(root/relative).resolve()
    require(path.is_relative_to(root), 'Readback path escaped repository')
    raw=(json.dumps(payload,sort_keys=True,separators=(',',':'),allow_nan=False)+'\n').encode()
    path.parent.mkdir(parents=True,exist_ok=True)
    if path.exists(): require(path.read_bytes()==raw, 'Changed same-step readback would overwrite evidence')
    else:
        with path.open('xb') as stream: stream.write(raw)
    return {'path':path.relative_to(root).as_posix(),'sha256':hashlib.sha256(raw).hexdigest()}


class NativeSolidPort:
    fixture_only=False
    def __init__(self, *, registry, specimen_ids, network, scene, sim, sample, origins,
                 report, output, event, workflow, jobs, native_session_id):
        import torch
        import numpy as np
        from pxr import UsdGeom, UsdPhysics, Usd, Gf, Vt
        from labenv.native_array_readback_v1 import tensor
        from integrations.arena.furnished_workflow_scene_v3 import validate_native_scene
        self.torch,self.np,self.UsdGeom,self.UsdPhysics,self.Usd,self.Gf,self.Vt = torch,np,UsdGeom,UsdPhysics,Usd,Gf,Vt
        self.tensor=tensor;self.registry=registry;self.specimens=list(specimen_ids)
        self.network,self.scene,self.sim,self.sample,self.origins=network,scene,sim,sample,origins
        self.report,self.output,self._event,self.workflow,self.jobs=report,Path(output).resolve(),event,workflow,jobs
        self.native_session_id=native_session_id;self.n=len(origins)
        require(not registry.fixture and jobs.native_session_id==native_session_id and len(self.specimens)==self.n,
                'Actual admission/session/world identities required')
        require(tuple(float(v) for v in workflow.env.cfg.sim.gravity)==(0.,0.,-9.81), 'Declared native gravity required')
        require(float(UsdGeom.GetStageMetersPerUnit(sim.stage))==1., 'Native meter units required')
        self.registration=validate_native_scene(workflow.env,network)
        self.cfg=network['spatial_instrument'];self.guard_cfg=network['compression_guard']
        self.station=next(s for s in network['stations'] if s['id']==self.cfg['station'])
        self.crosshead=scene['compression_crosshead'];self.guard=scene['compression_guard']
        self.initial={id(a):tensor(a.root_view.get_transforms()).clone() for a in (self.crosshead,self.guard)}
        self.meshes={};self.motions={};self.preview_last={}
        self.body_names={i:f'/World/envs/env_{i}/Cell/PickSample' for i in range(self.n)}
        self.crosshead_names={i:f'/World/envs/env_{i}/Cell/'+self.cfg['crosshead_prim'] for i in range(self.n)}
        registry.model.read(registry.root)
        with np.load(registry.root/registry.model.path,allow_pickle=False) as model:
            # Constructor reference only: no historical force/energy result is loaded.
            self.rest=model['rest_positions_m'].tolist()
            self.tets=model['tetrahedra'].tolist()
            self.initial_upper_center=model['initial_body_q'][1,:3].tolist()
            require(self.initial_upper_center[:2]==[0.,0.], 'Exact axial constructor frame required')
        require(len(self.rest)==216 and len(self.tets)==625, 'Exact144 constructor topology required')
        self.faces=boundary_faces(self.tets)
        self.local_offsets={}
        for i in range(self.n):
            body=sim.stage.GetPrimAtPath(self.body_names[i]);require(body.IsA(UsdGeom.Cube),'Actual unit-cube handling proxy required')
            mesh=UsdGeom.Mesh.Define(sim.stage,f'/World/envs/env_{i}/Cell/CPUInstrumentPreview')
            mesh.CreateFaceVertexCountsAttr([3]*len(self.faces));mesh.CreateFaceVertexIndicesAttr([v for f in self.faces for v in f])
            mesh.CreateSubdivisionSchemeAttr('none')
            mesh.AddTranslateOp().Set(Gf.Vec3d(self.station['sample_position_m'][0],self.station['sample_position_m'][1],self.cfg['lower_surface_z_m']))
            mesh.CreatePointsAttr(Vt.Vec3fArray([Gf.Vec3f(*p) for p in self.rest]));self.meshes[i]=mesh.GetPrim()
            # The child local translation comes from actual USD, not the configured nominal offset.
            child=sim.stage.GetPrimAtPath(self.crosshead_names[i]+'/upperPlaten')
            require(child.IsValid(),'Actual upper platen geometry missing')
            matrix=UsdGeom.Xformable(child).GetLocalTransformation()
            self.local_offsets[i]=list(matrix.ExtractTranslation())
            self._no_preview_physics(i)
            self.reset_representation(i)
        report['cpu_instrument_scope']={'CPU_gravity_m_s2':[0.,0.,0.],'native_gravity_m_s2':[0.,0.,-9.81],
            'kinematic_actuators_not_articulated_motors':True,'saved_preview_two_way_coupling':False,
            'provider_acquisition_s':.09375,'separate_room_control_dt_s':1/120.,'display_time_scale':512,
            'camera_captured':False,'native_room_qualified':False}

    def _pose(self, asset, world): return self.tensor(asset.root_view.get_transforms()).reshape(self.n,7)[world].cpu().tolist()
    def _no_preview_physics(self, world):
        for prim in self.Usd.PrimRange(self.meshes[world]):
            require(not prim.HasAPI(self.UsdPhysics.CollisionAPI) and not prim.HasAPI(self.UsdPhysics.RigidBodyAPI),
                    'CPU display must never introduce a physical collision body')
    def _visibility(self, prim, visible):
        self.UsdGeom.Imageable(prim).GetVisibilityAttr().Set(self.UsdGeom.Tokens.inherited if visible else self.UsdGeom.Tokens.invisible)
    def _platen(self,world):
        root=self._pose(self.crosshead,world);offset=rotate_xyzw(root[3:],self.local_offsets[world])
        origin=self.origins[world].cpu().tolist()
        return [root[i]+offset[i]-origin[i] for i in range(3)]
    def _provider_platen(self,world):
        actual=self._platen(world)
        return [actual[0]-self.station['sample_position_m'][0],actual[1]-self.station['sample_position_m'][1],actual[2]-self.cfg['lower_surface_z_m']]
    def _set_z(self,asset,world,z):
        pose=self.tensor(asset.root_view.get_transforms()).reshape(self.n,7)[world:world+1].clone()
        pose[0,2]=float(self.origins[world,2])+z
        asset.write_root_pose_to_sim_index(root_pose=pose,env_ids=[world])
    def _initial_upper_z(self): return self.initial_upper_center[2]

    def _motion_interlock(self,world):
        # Observe real custody BEFORE moving a guard/crosshead. A later failed
        # submit must not be the first time an unsafe motion is noticed.
        state=self.workflow.states[world];origin=self.origins[world].cpu().tolist()
        pose=self._pose(self.sample,world);point=[pose[i]-origin[i] for i in range(3)]
        contacts=self.tensor(self.scene['sample_contacts'].data.normal_force_matrix_w)
        require(tuple(contacts.shape)==(self.n,1,6,3) and bool(self.torch.isfinite(contacts).all()),'Actual motion contacts unavailable')
        vectors=contacts[world,0].cpu().tolist()
        finger=math.sqrt(math.fsum(v*v for row in vectors[:2] for v in row));pad=math.sqrt(math.fsum(v*v for v in vectors[5]))
        hand=self.tensor(self.workflow.robot.data.body_pose_w)[world,self.workflow.hand_id].cpu().tolist()
        rotated=rotate_xyzw(hand[3:],[0.,0.,.1]);tcp=[hand[i]+rotated[i]-origin[i] for i in range(3)]
        joints=self.tensor(self.workflow.robot.data.joint_pos)[world,self.workflow.finger_ids].cpu().tolist()
        mass=float(self.tensor(self.sample.root_view.get_masses()).reshape(self.n)[world])
        require(abs(mass/.008-1.)<1e-5 and state.get('loaded_station')==self.cfg['station']
                and math.dist(point,self.station['sample_position_m'])<=.001 and len(joints)==2 and min(joints)>=.03
                and finger<=.001 and .90*mass*9.81<=pad<=1.10*mass*9.81
                and tcp[0]<self.station['sample_position_m'][0]-.2,
                'Actual released pad loading, open fingers and robot clearance required BEFORE actuator motion')
        return {'world':world,'epoch':state['epoch'],'step':self.report['steps'],'sample_position_m':point,
            'actual_finger_joint_positions_m':joints,'finger_contact_vectors_N':vectors[:2],
            'pad_contact_vector_N':vectors[5],'hand_position_m':tcp,'actual_body_mass_kg':mass}

    def advance(self,world,phase):
        require(phase in ('close_guard','approach','retract','open_guard'),'Unknown actuator phase')
        interlock=self._motion_interlock(world)
        step=int(self.report['steps'])
        guard=phase in ('close_guard','open_guard');asset=self.guard if guard else self.crosshead
        if guard: target=self.guard_cfg['closed_z_m' if phase=='close_guard' else 'open_z_m'];duration=480
        elif phase=='retract': target=self.cfg['open_crosshead_z_m'];duration=960
        else:
            root=self._pose(self.crosshead,world);offset=rotate_xyzw(root[3:],self.local_offsets[world])
            target=self.cfg['lower_surface_z_m']+self._initial_upper_z()-offset[2];duration=960
        key=(world,phase);prior=self.motions.get(key)
        if prior is None:
            prior={'start_step':step,'start_z':self._pose(asset,world)[2]-float(self.origins[world,2])}
            self.motions[key]=prior
        require(step>=prior['start_step'],'Actuator clock reversed')
        fraction=min(1.,(step-prior['start_step'])/duration)
        commanded=prior['start_z']+(target-prior['start_z'])*fraction
        self._set_z(asset,world,commanded)
        observed=self._pose(asset,world)[2]-float(self.origins[world,2])
        require(abs(observed-commanded)<=5e-6,'Actual kinematic actuator readback differs from command')
        self.report.setdefault('cpu_actuator_readbacks',[]).append({'world':world,'epoch':self.workflow.states[world]['epoch'],
            'step':step,'phase':phase,'commanded_z_m':commanded,'actual_z_m':observed,'kinematic_not_motor_torque_control':True,'actual_pre_motion_loading_inputs':interlock})
        return fraction>=1. and abs(observed-target)<=5e-6

    def observe(self,world,epoch,specimen,step):
        require(0<=world<self.n and self.specimens[world]==specimen and self.workflow.states[world]['epoch']==epoch
                and self.report['steps']==step, 'Stale/cross-world native observation')
        state=self.workflow.states[world];pose=self._pose(self.sample,world);origin=self.origins[world].cpu().tolist()
        sample_pos=[pose[i]-origin[i] for i in range(3)]
        prim=self.sim.stage.GetPrimAtPath(self.body_names[world]);cube=self.UsdGeom.Cube(prim)
        require(float(cube.GetSizeAttr().Get())==1.,'Actual unit-cube size changed')
        dims=[float(v) for v in prim.GetAttribute('xformOp:scale').Get()]
        mass=float(self.tensor(self.sample.root_view.get_masses()).reshape(self.n)[world])
        inertia=self.tensor(self.sample.root_view.get_inertias()).reshape(self.n,9)[world].cpu().tolist()
        com=self.tensor(self.sample.root_view.get_coms()).reshape(self.n,7)[world].cpu().tolist()
        body=verify_native_properties(mass,inertia,com,dims)
        raw=self.tensor(self.scene['sample_contacts'].data.normal_force_matrix_w)
        require(tuple(raw.shape)==(self.n,1,6,3) and bool(self.torch.isfinite(raw).all()),'Actual finite six-partner sample contacts required')
        contacts=raw[world,0].cpu().tolist();joints=self.tensor(self.workflow.robot.data.joint_pos)[world,self.workflow.finger_ids].cpu().tolist()
        hand=self.tensor(self.workflow.robot.data.body_pose_w)[world,self.workflow.hand_id].cpu().tolist()
        offset=rotate_xyzw(hand[3:],[0.,0.,.1]);tcp=[hand[i]+offset[i]-origin[i] for i in range(3)]
        guard_z=self._pose(self.guard,world)[2]-origin[2]
        closed=abs(guard_z-self.guard_cfg['closed_z_m'])<=5e-6;opened=abs(guard_z-self.guard_cfg['open_z_m'])<=5e-6
        require(closed or opened,'Guard must be at an observed interlocked endpoint')
        upper=self._provider_platen(world);initial=abs(upper[2]-self._initial_upper_z())<=5e-6
        retracted=abs(self._pose(self.crosshead,world)[2]-origin[2]-self.cfg['open_crosshead_z_m'])<=5e-6
        fingers=math.sqrt(math.fsum(v*v for row in contacts[:2] for v in row));pad=math.sqrt(math.fsum(v*v for v in contacts[5]))
        released=state.get('loaded_station')==self.cfg['station'] and len(joints)==2 and min(joints)>=.03 and fingers<=.001
        require(self.cfg['station']==state.get('loaded_station'),'Physical loading state is not the compression station')
        require(all(math.isfinite(v) for v in sample_pos+tcp+joints),'Nonfinite native body/joint readback')
        self._no_preview_physics(world)
        cross=self.crosshead_names[world];sample=self.body_names[world]
        pairs=self.UsdPhysics.FilteredPairsAPI(self.sim.stage.GetPrimAtPath(cross)).GetFilteredPairsRel().GetTargets()
        require([str(v) for v in pairs]==[sample], 'Actual cloned crosshead/sample filter target is absent or cross-world')
        monitors=[]
        for name in self.registration['monitored_body_sensor_names']:
            values=self.tensor(self.scene[name].data.normal_force_matrix_w)
            require(values.numel()>0 and values.shape[0]==self.n and bool(self.torch.isfinite(values).all()),'Missing/nonfinite robot/guard/room monitor')
            monitors.append({'sensor':name,'forces_N':values[world].cpu().tolist()})
        require(len(monitors)==19 and 'CompressionGuard' in self.registration['monitored_contact_partners'], 'Guard coverage cannot be vacuous')
        common={'native_session_id':self.native_session_id,'world':world,'epoch':epoch,'physics_step':step,'specimen_id':specimen,'support_revision':state['support_revision']}
        details={**body,'actual_orientation_xyzw':pose[3:], 'material':{k:DOMAIN[k] for k in ('young_pa','poisson','metric_damping')},
            'material_binding_kind':'qualified_coupon_metadata; rigid PhysX proxy has no elastic modulus',
            'handling_representation':'rigid_solid_envelope; CPU tetrahedral specimen is separate',
            'geometry_contract_sha256':self.registry.geometry.sha256,'construction_model_sha256':self.registry.model.sha256}
        c={**common,**details,'station':'compression','released':released,'guard_closed':closed,'robot_clear':tcp[0]<self.station['sample_position_m'][0]-.2,
            'crosshead_retracted_or_at_initial':initial or retracted,'actual_upper_platen_center_m':upper,
            'instrument_fixture_isolated':True,'cpu_mesh_collision_enabled':False,'newton_physx_two_way_coupling':False,
            'position_error_m':math.dist(sample_pos,self.station['sample_position_m']),'finger_contact_N':fingers,'pad_contact_N':pad,
            'crosshead_proxy_filtered_pair_observed':True,'robot_guard_collision_monitoring_enabled':True}
        folder=self.output.relative_to(self.registry.root).as_posix()+f'/native-port/world-{world}-epoch-{epoch}-step-{step}'
        c['actual_body_properties']=retain_json(self.registry.root,folder+'-body.json',dict(schema_version='native-solid-body-readback-candidate-1',**common,**details))
        c['actual_sensor_inputs']=retain_json(self.registry.root,folder+'-sensor.json',dict(schema_version='native-solid-loading-sensor-readback-candidate-1',**common,
            finger_contact_vectors_N=contacts[:2],pad_contact_vector_N=contacts[5],sample_position_m=sample_pos,
            station_position_m=self.station['sample_position_m'],hand_position_m=tcp,released=released,guard_closed=closed,
            crosshead_retracted_or_at_initial=initial or retracted,actual_upper_platen_center_m=upper,
            actual_finger_joint_positions_m=joints,actual_guard_z_m=guard_z,all_sample_contact_vectors_N=contacts))
        c['actual_collision_filters']=retain_json(self.registry.root,folder+'-filters.json',dict(schema_version='native-solid-filter-readback-candidate-1',**common,
            actual_crosshead_prim=cross,actual_sample_prim=sample,assay_filtered_pairs=[[cross,sample]],
            active_assay_collision_monitors=['robot','guard','room_obstacles'],cpu_display_mesh_collision_enabled=False,
            two_way_Newton_PhysX_coupling=False,actual_monitor_forces=monitors,registration=self.registration))
        return c

    def apply_saved_frame(self,world,frame,clock):
        require(clock['room_application_step']==self.report['steps'],'Frame application must occur at its actual control boundary')
        mesh=self.UsdGeom.Mesh(self.meshes[world]);mesh.GetPointsAttr().Set(self.Vt.Vec3fArray([self.Gf.Vec3f(*p) for p in frame['node_positions_m']]))
        require(frame['upper_platen_center_m'][:2]==[0.,0.], 'Only declared axial platen geometry supported')
        root=self._pose(self.crosshead,world);offset=rotate_xyzw(root[3:],self.local_offsets[world])
        self._set_z(self.crosshead,world,self.cfg['lower_surface_z_m']+frame['upper_platen_center_m'][2]-offset[2])
        self._visibility(self.meshes[world],True);self._visibility(self.sim.stage.GetPrimAtPath(self.body_names[world]),False)
        self._no_preview_physics(world)
        return {'node_positions_m':[[float(v) for v in p] for p in mesh.GetPointsAttr().Get()],
            'upper_platen_center_m':self._provider_platen(world)}

    def reset_representation(self,world):
        self._visibility(self.meshes[world],False);self._visibility(self.sim.stage.GetPrimAtPath(self.body_names[world]),True)
        self.motions={key:value for key,value in self.motions.items() if key[0]!=world}
        self.preview_last.pop(world,None)
        # Deliberately no actuator teleport: completion/refusal is not a world reset.

    def restore_actuators_on_world_reset(self,world):
        for asset in (self.crosshead,self.guard):
            asset.write_root_pose_to_sim_index(root_pose=self.initial[id(asset)][world:world+1].clone(),env_ids=[world])
            asset.write_root_velocity_to_sim_index(root_velocity=self.torch.zeros((1,6),device=self.sim.device),env_ids=[world])
            actual=self._pose(asset,world)
            require(all(abs(a-b)<=5e-6 for a,b in zip(actual,self.initial[id(asset)][world].cpu().tolist())),
                    'Selected-world reset actuator pose readback mismatch')
        self.reset_representation(world)

    def event(self,world,payload): self._event(world,**payload)

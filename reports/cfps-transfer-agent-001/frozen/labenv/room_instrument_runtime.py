"""Native room actuator/render bridge for online spatial compression jobs.

Robot custody/loading is physical in PhysX. Newton owns the separate deformable
process and platen contacts. A filtered rigid proxy retains custody while exact
online-computed mesh snapshots and actuator positions are applied in the room.
This is an instrument model bridge, not fully coupled soft-body manipulation.
"""
import hashlib
import json
from pathlib import Path


def set_visibility(prim,visible):
    from pxr import UsdGeom
    # Each cloned environment must author its own visibility opinion; relying
    # on MakeVisible's no-op for an already visible inherited prim can let a
    # sibling's hide operation leak through USD inheritance.
    UsdGeom.Imageable(prim).GetVisibilityAttr().Set(UsdGeom.Tokens.inherited if visible else UsdGeom.Tokens.invisible)


class RoomSpatialInstrument:
    def __init__(self,*,network,scene,sim,sample,origins,report,output,event,networks=None):
        import torch
        from pxr import UsdGeom,UsdShade,Sdf
        self.torch=torch;self.network=network;self.config=network['spatial_instrument'];self.guard_config=network['compression_guard']
        self.networks=networks or [network]*len(origins)
        self.scene=scene;self.sim=sim;self.sample=sample;self.origins=origins;self.report=report;self.output=Path(output);self.event=event
        self.crosshead=scene['compression_crosshead'];self.guard=scene['compression_guard'];self.device=sim.device
        self.reset_poses={id(asset):asset.data.root_pose_w.torch.clone() for asset in (self.crosshead,self.guard)}
        self.render_requests=[];self.meshes={};self.UsdGeom=UsdGeom;self.display_states={}
        material=UsdShade.Material.Define(sim.stage,'/World/SpatialLooks/Specimen')
        shader=UsdShade.Shader.Define(sim.stage,'/World/SpatialLooks/Specimen/Shader');shader.CreateIdAttr('UsdPreviewSurface')
        shader.CreateInput('diffuseColor',Sdf.ValueTypeNames.Color3f).Set((.82,.39,.08));shader.CreateInput('roughness',Sdf.ValueTypeNames.Float).Set(.45)
        material.CreateSurfaceOutput().ConnectToSource(shader.ConnectableAPI(),'surface');self.material=material
        for i in range(len(origins)):
            self.meshes[i]=UsdGeom.Mesh.Define(sim.stage,f'/World/envs/env_{i}/Cell/SpatialSpecimen').GetPrim()
            self.reset(i)
        report['spatial_process_scope']=__doc__

    def _display(self,i,phase,frame=None):
        if not self.network.get('instrument_detail'):return
        from .native_instrument_detail import update_readout,read_rendered_readout
        world=f'/World/envs/env_{i}/Cell'
        value=update_readout(self.sim.stage,world,phase=phase,
            force_N=None if frame is None else frame['upper_reaction_N'][2],height_m=None if frame is None else frame['height_m'])
        if value is None:raise RuntimeError('Configured native instrument display is missing')
        rendered=read_rendered_readout(self.sim.stage,world)
        if rendered['phase']!=[value['phase']]:raise RuntimeError('Actual instrument display phase differs from requested state')
        previous=self.display_states.get(i);self.display_states[i]=dict(values=value,rendered=rendered)
        if previous is None or previous['values']['phase']!=value['phase']:
            self.event(i,outcome='instrument_display_phase',phase=value['phase'],rendered=rendered)

    def reset(self,i):
        for asset in (self.crosshead,self.guard):
            pose=self.reset_poses[id(asset)][i:i+1,:7].clone()
            asset.write_root_pose_to_sim_index(root_pose=pose,env_ids=[i])
        if i in self.meshes:set_visibility(self.meshes[i],False)
        set_visibility(self.sim.stage.GetPrimAtPath(f'/World/envs/env_{i}/Cell/PickSample'),True)
        self._display(i,'setup')

    def _set_z(self,asset,i,z):
        pose=asset.data.root_pose_w.torch[i:i+1].clone();pose[:,2]=self.origins[i,2]+z
        asset.write_root_pose_to_sim_index(root_pose=pose,env_ids=[i])

    def _actuate(self,cycle,key,asset,i,target,duration):
        now=self.report['steps']
        if cycle.get('motion_key')!=key:
            cycle.update(motion_key=key,motion_start=now,motion_z=float(asset.data.root_pose_w.torch[i,2]-self.origins[i,2]))
        fraction=min(1.,(now-cycle['motion_start'])/duration)
        self._set_z(asset,i,cycle['motion_z']+(target-cycle['motion_z'])*fraction)
        return fraction>=1

    def handle(self,i,state,command,*,sample_position,hand_position,contacts,jobs,epoch):
        """Return pending/completed or a public refusal reason; never accept science."""
        from .spatial_process import validate_job
        import math
        network=self.networks[i];cfg=network['spatial_instrument'];station=next(s for s in network['stations'] if s['id']==cfg['station'])
        if not command.get('spatial_compression'):return 'refused','provider_command_not_supported'
        if network.get('spatial_architectures')is not None and command['strain']>.1:
            self._display(i,'fault')
            self.event(i,outcome='spatial_request_refused',attempt_id=command.get('attempt_id'),reason='architected_strain_limit',maximum_supported_strain=.1)
            return 'refused','architected_strain_limit_0_10'
        if 'spatial_cycle' not in state:
            error=math.dist(sample_position.tolist(),station['sample_position_m']);finger=float(self.torch.linalg.vector_norm(contacts[:2]));pad=float(self.torch.linalg.vector_norm(contacts[5]))
            robot_clear=float(hand_position[0])<station['sample_position_m'][0]-.2
            if state.get('loaded_station')!=cfg['station'] or error>.01 or finger>.001 or pad<.005 or not robot_clear:
                self._display(i,'fault')
                self.event(i,outcome='spatial_loading_refused',attempt_id=command.get('attempt_id'),station=cfg['station'],position_error_m=error,finger_contact_N=finger,pad_contact_N=pad,robot_clear=robot_clear)
                return 'refused','compression_port_loading_and_robot_clearance_required'
            scale=self.sim.stage.GetPrimAtPath(f'/World/envs/env_{i}/Cell/PickSample').GetAttribute('xformOp:scale').Get()
            mass=float(self.sample.root_view.get_masses().numpy().reshape(len(self.origins))[i])
            identity=self.report.get('specimens',{}).get('specimens',[{} for _ in range(len(self.origins))])[i].get('id',f'world-{i}-epoch-{epoch}-specimen')
            parameters=dict(specimen_id=identity,dimensions_m=[float(v) for v in scale],mass_kg=mass,max_strain=command['strain'],**cfg['material'])
            if network.get('spatial_architectures')is not None:
                row=network['spatial_architectures'][i];parameters.pop('cells')
                parameters.update(geometry=row['geometry'],solid_density_kg_m3=row['solid_density_kg_m3'])
            parameters=validate_job(parameters)
            self.event(i,outcome='spatial_loading_observation',attempt_id=command.get('attempt_id'),station=cfg['station'],sample_position_m=sample_position.tolist(),position_error_m=error,
                finger_contact_N=finger,pad_contact_N=pad,robot_clear=robot_clear,body_mass_kg=mass,dimensions_m=parameters['dimensions_m'])
            state['assay']=None
            self._display(i,'setup')
            state['spatial_cycle']=dict(phase='close_guard',parameters=parameters,captured=[])
        c=state['spatial_cycle'];phase=c['phase']
        if phase=='close_guard':
            if self._actuate(c,'close_guard',self.guard,i,self.guard_config['closed_z_m'],480):
                c['phase']='verify_guard'
        elif phase=='verify_guard':
            actual=float(self.guard.data.root_pose_w.torch[i,2]-self.origins[i,2])
            if abs(actual-self.guard_config['closed_z_m'])>.001:raise RuntimeError('Compression guard did not reach its interlocked position')
            c['phase']='approach';self.event(i,outcome='compression_guard_closed',guard_z_m=actual,guard_position_m=(self.guard.data.root_pose_w.torch[i,:3]-self.origins[i]).tolist())
        elif phase=='approach':
            height=c['parameters']['dimensions_m'][2]
            target=cfg['lower_surface_z_m']+height+.0006+.003+.003-cfg['upper_offset_z_m']
            if self._actuate(c,'approach',self.crosshead,i,target,960):c['phase']='submit'
        elif phase=='submit':
            target=cfg['lower_surface_z_m']+c['parameters']['dimensions_m'][2]+.0006+.003+.003-cfg['upper_offset_z_m']
            actual=float(self.crosshead.data.root_pose_w.torch[i,2]-self.origins[i,2])
            if abs(actual-target)>.001:raise RuntimeError('Compression crosshead approach was not physically applied')
            if float(self.torch.linalg.vector_norm(contacts[5]))<.005 or math.dist(sample_position.tolist(),station['sample_position_m'])>.01:raise RuntimeError('Specimen loading lost before spatial process invocation')
            job=jobs.submit(i,c['parameters'],self.report['steps']);state['assay_job_id']=job;c.update(phase='wait',job_id=job)
            self._display(i,'testing')
            self.report['worlds'][i].setdefault('instrument_job_ids',[]).append(job)
            self.event(i,outcome='assay_submitted',job_id=job,parameters=c['parameters'])
        elif phase=='wait':
            result=jobs.result(i,c['job_id'])
            if result is not None:
                path=Path(result['trace_artifact']);raw=path.read_bytes()
                if hashlib.sha256(raw).hexdigest()!=result['trace_sha256']:raise RuntimeError('Spatial result trace mismatch before native application')
                trace=json.loads(raw)
                hold=[f for f in trace['frames'] if .85<=f['time_s']<=1.05]
                balance=max((abs(f['upper_reaction_N'][2]+f['lower_reaction_N'][2])/max(abs(f['upper_reaction_N'][2]),1e-12) for f in hold),default=float('inf'))
                quality=bool(result['within_declared_domain'] and balance<=.05)
                c.update(phase='process',result=result,trace=trace,process_start=self.report['steps']+8,quality_passed=quality,maximum_force_imbalance_fraction=balance)
                from pxr import UsdShade
                mesh=self.UsdGeom.Mesh.Define(self.sim.stage,f'/World/envs/env_{i}/Cell/SpatialSpecimen')
                mesh.CreateFaceVertexCountsAttr([3]*len(trace['surface_triangles']));mesh.CreateFaceVertexIndicesAttr([int(v) for face in trace['surface_triangles'] for v in face])
                mesh.CreateSubdivisionSchemeAttr('none');UsdShade.MaterialBindingAPI.Apply(mesh.GetPrim()).Bind(self.material)
                from pxr import Gf,Vt
                center=station['sample_position_m'];mesh.CreatePointsAttr(Vt.Vec3fArray([Gf.Vec3f(center[0]+p[0],center[1]+p[1],cfg['lower_surface_z_m']+p[2]) for p in trace['frames'][0]['positions_m']]))
                self.meshes[i]=mesh.GetPrim();set_visibility(mesh.GetPrim(),True)
                set_visibility(self.sim.stage.GetPrimAtPath(f'/World/envs/env_{i}/Cell/PickSample'),False)
                self.event(i,outcome='spatial_process_started',job_id=c['job_id'],trace_sha256=result['trace_sha256'],representation=cfg['representation'])
        elif phase=='process':
            from pxr import Gf,Vt
            frame_index=min(len(c['trace']['frames'])-1,int((self.report['steps']-c['process_start'])/8))
            frame=c['trace']['frames'][frame_index]
            if c.get('display_frame')!=frame_index:
                self._display(i,'testing',frame);c['display_frame']=frame_index
            center=station['sample_position_m'];points=[Gf.Vec3f(center[0]+p[0],center[1]+p[1],cfg['lower_surface_z_m']+p[2]) for p in frame['positions_m']]
            mesh=self.UsdGeom.Mesh(self.meshes[i]);mesh.GetPointsAttr().Set(Vt.Vec3fArray(points))
            self._set_z(self.crosshead,i,cfg['lower_surface_z_m']+frame['upper_platen_center_m'][2]-cfg['upper_offset_z_m'])
            if frame_index in (0,21,27,32,48,60) and frame_index not in c['captured']:
                c['captured'].append(frame_index);self.render_requests.append(dict(world=i,frame=frame_index,job_id=c['job_id'],provider_time_s=frame['time_s']))
                self.event(i,outcome='spatial_mesh_applied',job_id=c['job_id'],frame=frame_index,provider_time_s=frame['time_s'],trace_sha256=c['result']['trace_sha256'])
            if frame_index==len(c['trace']['frames'])-1:
                c['phase']='retract'
        elif phase=='retract':
            set_visibility(self.meshes[i],False)
            set_visibility(self.sim.stage.GetPrimAtPath(f'/World/envs/env_{i}/Cell/PickSample'),True)
            if self._actuate(c,'retract',self.crosshead,i,cfg['open_crosshead_z_m'],960):c['phase']='open_guard'
        elif phase=='open_guard':
            if self._actuate(c,'open_guard',self.guard,i,self.guard_config['open_z_m'],480):
                c['phase']='verify_open'
        elif phase=='verify_open':
            actual=float(self.guard.data.root_pose_w.torch[i,2]-self.origins[i,2])
            if abs(actual-self.guard_config['open_z_m'])>.001:raise RuntimeError('Compression guard did not physically reopen')
            self.event(i,outcome='compression_guard_opened',guard_z_m=actual,guard_position_m=(self.guard.data.root_pose_w.torch[i,:3]-self.origins[i]).tolist())
            if not c['quality_passed']:
                self._display(i,'fault',c['trace']['frames'][-1])
                self.event(i,outcome='spatial_result_refused',job_id=c['job_id'],reason='numerical_quality',maximum_force_imbalance_fraction=c['maximum_force_imbalance_fraction'],trace_sha256=c['result']['trace_sha256'])
                del state['spatial_cycle'];return 'refused','spatial_process_quality_checks_failed'
            state['assay']=c['result']
            self._display(i,'complete',c['trace']['frames'][-1])
            self.event(i,outcome='assay',job_id=c['job_id'],result=c['result'])
            del state['spatial_cycle'];return 'completed',None
        return 'pending',None

    def solve(self,parameters,batch_index):
        from .spatial_process import solve_jobs
        return solve_jobs(parameters,self.output/'spatial-batches'/f'batch-{batch_index:03d}',substeps=16 if any('geometry'in row for row in parameters) else 8)

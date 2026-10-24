"""Fresh protocol-aware instrument bridge for a qualified contact-control profile.

This new bridge retains the original physical loading, guard, crosshead, custody
and actual USD readback behavior. Only the declared provider/hold/capture timing
is explicit. Newton deformation and rigid PhysX custody remain separate models.
No profile is qualified merely by importing or constructing this bridge.
"""
from copy import deepcopy
import hashlib
import json
import math
from pathlib import Path

from .contact_protocol_v1 import validate_protocol
from .room_instrument_runtime import RoomSpatialInstrument,set_visibility


def protocol_capture_indices(trace):
    """Six actual saved frames spanning approach, loading, hold and return."""
    protocol=validate_protocol(trace.get('loading_protocol'))
    frames=trace['frames']
    if len(frames)<6:raise ValueError('Protocol bridge requires actual recorded provider frames')
    times=[f['time_s'] for f in frames]
    if (not all(type(t)in(int,float) and math.isfinite(t) and t>0 for t in times)
            or any(a>=b for a,b in zip(times,times[1:]))
            or not math.isclose(times[-1],protocol['total_s'],rel_tol=0.,abs_tol=1e-10)):
        raise ValueError('Finite ordered full-protocol provider acquisition times required')
    start=protocol['hold_start_s'];end=protocol['hold_end_s']
    approach=protocol['warmup_s']+.5*(protocol['approach_s'] or protocol['load_s'])
    wanted=[frames[0]['time_s'],approach,start-.1,start+.2,end+.5*protocol['return_s'],protocol['total_s']]
    indices=[min(range(len(frames)),key=lambda i:abs(frames[i]['time_s']-t)) for t in wanted]
    if len(set(indices))!=6:raise ValueError('Distinct actual frames must cover all declared instrument phases')
    return tuple(indices)


class ContactProtocolRoomInstrument(RoomSpatialInstrument):
    def __init__(self,*,contact_profile,**kwargs):
        self.contact_profile=deepcopy(contact_profile)
        validate_protocol(self.contact_profile['loading_protocol'])
        super().__init__(**kwargs)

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
                protocol=validate_protocol(trace.get('loading_protocol'))
                if protocol!=self.contact_profile['loading_protocol']:raise RuntimeError('Fresh device result changed the qualified machine protocol')
                hold=[f for f in trace['frames'] if protocol['hold_sample_window_s'][0]<=f['time_s']<=protocol['hold_sample_window_s'][1]]
                c['capture_indices']=protocol_capture_indices(trace)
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
            if frame_index in c['capture_indices'] and frame_index not in c['captured']:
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
        from .native_contact_profile_v1 import require_qualified_contact_jobs
        from .spatial_process_protocol_v1 import solve_jobs
        require_qualified_contact_jobs(self.contact_profile,parameters)
        return solve_jobs(parameters,self.output/'spatial-batches'/f'batch-{batch_index:03d}',
            protocol_id=self.contact_profile['loading_protocol']['protocol_id'],substeps=64,
            solver_iterations=96,contact_penalty=1e6)

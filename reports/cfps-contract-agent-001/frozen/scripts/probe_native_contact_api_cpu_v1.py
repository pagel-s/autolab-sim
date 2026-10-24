"""Small actual-Newton CPU check of public contact API/history assumptions.

This is not the CUDA graph, refinement, quasi-static assay or native room
qualification. A short dynamic actuator ramp is only a nonvacuous SDK probe.
No GPU lease, Isaac/Kit process, model inference or existing job is started.
"""
import argparse
from datetime import datetime,timezone
import hashlib
import importlib.metadata
import json
import os
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from labenv.owned_command import watch_parent


def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def save(path,value):
    path.write_text(json.dumps(value,indent=2,allow_nan=False)+'\n')


def main():
    watch_parent();parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args();out=args.output.resolve();out.mkdir(parents=True,exist_ok=False)
    if os.environ.get('CUDA_VISIBLE_DEVICES')!='':raise ValueError('Explicit empty CUDA_VISIBLE_DEVICES required for CPU-only probe')
    import numpy as np
    import warp as wp
    import newton
    from newton.solvers import SolverVBD
    from newton._src.solvers.vbd import solver_vbd,rigid_vbd_kernels,vbd_coupling_kernels,particle_vbd_kernels
    from newton._src.sim import builder as builder_module
    from newton._src.solvers.vbd.vbd_coupling_kernels import _harvest_vbd_body_particle_contact_forces_on_proxy_bodies_kernel as harvest
    runtime={name:importlib.metadata.version(name)for name in('newton','warp-lang')}
    if runtime!={'newton':'1.5.2','warp-lang':'1.16.0'}:raise ValueError('Pinned native Newton/Warp runtime required')
    files=[Path(__file__),ROOT/'labenv/owned_command.py',ROOT/'scripts/run_owned_command.py',
           *[Path(module.__file__).resolve()for module in(solver_vbd,rigid_vbd_kernels,vbd_coupling_kernels,particle_vbd_kernels,builder_module)]]
    hashes={str(p.relative_to(ROOT)):sha(p)for p in files}
    for p in files:
        target=out/'sources'/p.relative_to(ROOT);target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(p.read_bytes())
    params=dict(dimensions_m=[.035,.03,.04],mass_kg=.008,cells=2,young_pa=50000.,poisson=.3,
        radius_m=.0003,platen_thickness_m=.006,gap_m=.0005,dt_s=1/(60*32),solver_iterations=96,
        steps=16,ramp_start_step=2,ramp_steps=8,total_travel_m=.0008,contact_stiffness_N_m=1e6,
        contact_damping=.001,contact_friction=.05,contact_capacity=128)
    save(out/'admission.json',dict(schema_version='native-contact-api-cpu-probe-1',parameters=params,runtime=runtime,
        source_sha256=hashes,CUDA_VISIBLE_DEVICES=os.environ['CUDA_VISIBLE_DEVICES'],scope=__doc__,created_utc=datetime.now(timezone.utc).isoformat()))
    report=dict(status='initializing',scope=__doc__,runtime=runtime,source_sha256=hashes,actual_solver_step_calls=0,
        cuda_graph_qualified=False,force_history_acquisition_gpu_qualified=False,numerical_profile_qualified=False,
        full_native_lab_qualified=False,gpu_started=False,model_inference_started=False)
    try:
        wp.config.kernel_cache_dir=str(out/'warp-cpu-cache');wp.init();wp.set_device('cpu');newton.use_coord_layout_targets=True
        if wp.get_cuda_devices():raise RuntimeError('CPU-only probe unexpectedly sees CUDA devices')
        b=newton.ModelBuilder();b.gravity=wp.vec3(0.,0.,0.);b.begin_world()
        x,y,z=params['dimensions_m'];radius=params['radius_m'];thick=params['platen_thickness_m'];dt=params['dt_s']
        mu=params['young_pa']/(2*(1+params['poisson']));lam=params['young_pa']*params['poisson']/((1+params['poisson'])*(1-2*params['poisson']))
        b.add_soft_grid(pos=wp.vec3(-x/2,-y/2,radius),rot=wp.quat_identity(),vel=wp.vec3(0.,0.,0.),
            dim_x=2,dim_y=2,dim_z=2,cell_x=x/2,cell_y=y/2,cell_z=z/2,density=params['mass_kg']/(x*y*z),
            k_mu=mu,k_lambda=lam,k_damp=.2,particle_radius=radius)
        cfg=newton.ModelBuilder.ShapeConfig(density=1000.,ke=1e6,kd=.001,kf=100.,mu=.05)
        initial_z=z+2*radius+params['gap_m']+thick/2
        for label,height in(('lower',-thick/2),('upper',initial_z)):
            body=b.add_body(xform=wp.transform(wp.vec3(0.,0.,height),wp.quat_identity()),is_kinematic=True,label=label)
            b.add_shape_box(body,hx=.035,hy=.035,hz=thick/2,cfg=cfg)
        b.end_world();b.color();model=b.finalize(device='cpu');model.soft_contact_ke=1e6;model.soft_contact_kd=.001;model.soft_contact_mu=.05
        state=model.state();other=model.state();control=model.control()
        solver=SolverVBD(model,iterations=96,particle_enable_self_contact=False,particle_enable_tile_solve=False,
            rigid_contact_hard=False,rigid_body_particle_contact_buffer_size=128)
        pipeline=newton.CollisionPipeline(model,soft_contact_margin=.001,soft_contact_max=128);contacts=pipeline.contacts()
        mapping=wp.array([0,1],dtype=int,device='cpu');public=wp.zeros(2,dtype=wp.spatial_vector,device='cpu')
        corrected=wp.zeros_like(public);legacy=wp.zeros_like(public)
        rows=[];initial_q=state.particle_q.numpy().copy();initial_body=state.body_q.numpy().copy()
        for step in range(params['steps']):
            fraction=max(0.,min(1.,(step-params['ramp_start_step']+1)/params['ramp_steps']))
            pose=state.body_q.numpy().copy();pose[1,2]=initial_z-params['total_travel_m']*fraction
            state.body_q.assign(pose);state.body_qd.zero_()
            before_history=solver.body_q_prev.numpy().copy();before_qd=state.body_qd.numpy().copy();before_nodes=state.particle_q.numpy().copy()
            solver.coupling_notify_input_state_update(state,newton.StateFlags.BODY_Q,dt=dt)
            history=wp.clone(solver._coupling_body_q_prev_snapshot);before_velocity=wp.clone(state.body_qd)
            after_history=solver.body_q_prev.numpy().copy();after_qd=state.body_qd.numpy().copy()
            state.clear_forces();pipeline.collide(state,contacts);solver.step(state,other,control,contacts,dt);state,other=other,state
            report['actual_solver_step_calls']+=1
            corrected.zero_();legacy.zero_()
            shared=[dt,mapping,state.particle_q,solver.particle_q_prev,model.particle_radius,state.body_q]
            tail=[state.body_qd,model.body_com,float(solver.friction_epsilon),solver.body_particle_contact_penalty_k,
                solver.body_particle_contact_material_kd,solver.body_particle_contact_material_mu,contacts.soft_contact_count,
                contacts.soft_contact_indices,contacts.soft_contact_barycentric,contacts.soft_contact_shape,
                contacts.soft_contact_body_pos,contacts.soft_contact_body_vel,contacts.soft_contact_normal,model.shape_margin,model.shape_body]
            wp.launch(harvest,dim=contacts.soft_contact_max,inputs=shared+[history]+tail,outputs=[corrected],device='cpu')
            wp.launch(harvest,dim=contacts.soft_contact_max,inputs=shared+[solver.body_q_prev]+tail,outputs=[legacy],device='cpu')
            solver.coupling_harvest_proxy_wrenches(mapping,public,body_qd_before=before_velocity,state=other,state_out=state,contacts=contacts,dt=dt)
            count=int(contacts.soft_contact_count.numpy()[0])
            if not 0<=count<=128:raise RuntimeError('Actual CPU probe contact evidence overflow')
            rows.append(dict(step=step,input_particle_q_m=before_nodes,particle_q_m=state.particle_q.numpy().copy(),particle_qd_m_s=state.particle_qd.numpy().copy(),
                body_q=state.body_q.numpy().copy(),body_qd=state.body_qd.numpy().copy(),before_notify_history=before_history,
                after_notify_history=after_history,public_history=history.numpy().copy(),before_notify_qd=before_qd,after_notify_qd=after_qd,
                finalized_history=solver.body_q_prev.numpy().copy(),public_wrench=public.numpy().copy(),corrected_private_wrench=corrected.numpy().copy(),
                legacy_wrench=legacy.numpy().copy(),contact_count=count,contact_indices=contacts.soft_contact_indices.numpy()[:count].copy(),
                contact_shape=contacts.soft_contact_shape.numpy()[:count].copy(),contact_normal=contacts.soft_contact_normal.numpy()[:count].copy(),
                contact_body_pos=contacts.soft_contact_body_pos.numpy()[:count].copy()))
        fixed={key:np.asarray([row[key]for row in rows])for key in rows[0]if key not in('contact_indices','contact_shape','contact_normal','contact_body_pos')}
        fixed.update(initial_particle_q_m=initial_q,initial_body_q=initial_body,body_flags=model.body_flags.numpy(),body_com_m=model.body_com.numpy(),friction_epsilon=np.asarray(float(solver.friction_epsilon)))
        raw=out/'states.npz';np.savez_compressed(raw,**fixed)
        json_rows=[{k:(v.tolist()if hasattr(v,'tolist')else v)for k,v in row.items()}for row in rows]
        save(out/'actual-steps.json',json_rows)
        q=fixed['body_q'];history=fixed['public_history'];expected_velocity=(q[:,:,:3].astype(float)-history[:,:,:3].astype(float))/dt
        checks=dict(actual_cpu_model=str(model.device)=='cpu',cuda_devices_hidden=not wp.get_cuda_devices(),
            actual_kinematic_body_flags=bool(np.all(fixed['body_flags']==2)),actual_public_rigid_soft_path=bool(solver._coupling_has_rigid_avbd_state),
            actual_friction_regularization=math_isclose(float(solver.friction_epsilon),.01),
            notify_preserves_kinematic_history=bool(np.array_equal(fixed['before_notify_history'],fixed['after_notify_history'])),
            notify_preserves_kinematic_input_velocity=bool(np.array_equal(fixed['before_notify_qd'],fixed['after_notify_qd'])),
            public_history_matches_actual_post_notify_history=bool(np.array_equal(history,fixed['after_notify_history'])),
            actual_poststep_body_velocity_matches_pose_history=bool(np.allclose(fixed['body_qd'][:,:,:3],expected_velocity,rtol=2e-5,atol=2e-8)and np.all(fixed['body_qd'][:,:,3:]==0)),
            actual_finalized_history_advances_to_poststep_pose=bool(np.array_equal(fixed['finalized_history'],q)),
            actual_public_and_corrected_private_wrenches_match=bool(np.allclose(fixed['public_wrench'],fixed['corrected_private_wrench'],rtol=1e-5,atol=2e-5)),
            actual_nonvacuous_contacts_and_force=bool(fixed['contact_count'].max()>0 and np.abs(fixed['public_wrench']).max()>1e-8),
            all_raw_states_finite=all(np.isfinite(value).all()for value in fixed.values()),
            exactly_sixteen_actual_steps=report['actual_solver_step_calls']==16,
            all_current_and_copied_sources_unchanged=all(sha(ROOT/name)==value==sha(out/'sources'/name)for name,value in hashes.items()))
        report.update(status='passed'if all(checks.values())else'failed_checks',checks=checks,
            raw_artifacts={name:sha(out/name)for name in('states.npz','actual-steps.json')},
            actual_particle_count=model.particle_count,actual_tetrahedron_count=model.tet_count,
            maximum_actual_contact_count=int(fixed['contact_count'].max()),
            maximum_actual_public_wrench_component=float(np.abs(fixed['public_wrench']).max()),
            maximum_public_legacy_wrench_difference=float(np.abs(fixed['public_wrench']-fixed['legacy_wrench']).max()),
            maximum_poststep_vs_input_velocity_difference=float(np.abs(fixed['body_qd']-fixed['after_notify_qd']).max()))
    except BaseException as exc:
        report.update(status='failed_runtime',error=repr(exc));raise
    finally:save(out/'qualification.json',report)
    return 0 if report['status']=='passed'else 1


def math_isclose(a,b):return abs(a-b)<=1e-8


if __name__=='__main__':raise SystemExit(main())

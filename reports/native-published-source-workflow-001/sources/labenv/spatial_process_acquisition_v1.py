"""Public upstream force acquisition with retained old/corrected private channels.

The actuator trajectory changes only when a declared protocol requests it. All
material/contact/damping and work accumulation remain fixed. The original motion
is retained as a diagnostic baseline. No protocol is qualified by this module.
Every actual substep and every bounded active contact input is retained without
adding physical simulation steps. Public coupling history is notified BEFORE
the solver advances its histories; the old poststep-history channel is comparison
evidence only. No numerical or empirical qualification is assumed.
The public notify hook can change effective solve history/velocity. Comparisons
between this run and the older provider are not automatically sensor-only causal
comparisons. All three force paths observe the same state within this run, and
the actual before/after notify history/velocity is retained separately.

The caller must verify robot delivery/loading before invoking this provider.
Rigid handling and a deformable process representation remain distinct. Each
Newton world has actual free-node FEM and rigid-soft contacts; it is not a shared
PhysX/Newton deformable manipulation engine. All materials are authored synthetic
elastic solids, with no empirical, plasticity or fracture claim.
"""
from copy import deepcopy
import hashlib
import importlib.metadata
import json
import math
from pathlib import Path
import time

from .spatial_fem import elastic_evidence,lame_parameters,boundary_triangles
from .contact_protocol_v1 import protocol_spec
from .contact_microstate_evidence_v1 import account_world
from .contact_force_reconstruction_v1 import vertex_contact_forces


def validate_job(job):
    expected={'specimen_id','dimensions_m','mass_kg','young_pa','poisson','max_strain','cells'}
    architected=isinstance(job,dict) and 'geometry'in job
    if architected:expected=(expected-{'cells'})|{'geometry','solid_density_kg_m3'}
    if not isinstance(job,dict) or set(job)!=expected:raise ValueError('Explicit spatial specimen geometry, mass, material, strain and resolution required')
    if not isinstance(job['specimen_id'],str) or not job['specimen_id'] or len(job['specimen_id'])>100:raise ValueError('Bounded specimen identity required')
    def number(value,low,high):return type(value)in(int,float) and math.isfinite(value) and low<=value<=high
    dims=job['dimensions_m']
    if not isinstance(dims,list) or len(dims)!=3 or not all(number(x,.02,.08) for x in dims):raise ValueError('Spatial specimen dimensions must be 20..80 mm')
    for key,low,high in [('mass_kg',.001,.1),('young_pa',1000.,200000.),('poisson',.1,.45),('max_strain',.05,.3)]:
        if not number(job[key],low,high):raise ValueError('Spatial parameter outside declared range: '+key)
    if architected:
        from .architected_geometry import validate_geometry
        validate_geometry(job['geometry'])
        if not number(job['solid_density_kg_m3'],100.,2000.):raise ValueError('Bounded constituent density required')
        if job['max_strain']>.1:raise ValueError('Initial architected process is bounded to 10% compression; self-contact/fracture not qualified')
    elif type(job['cells'])is not int or not 3<=job['cells']<=8:raise ValueError('Spatial cell count must be 3..8')
    return deepcopy(job)


def solve_jobs(jobs,output,*,protocol_id,substeps=8,contact_penalty=None,solver_iterations=None):
    """Solve a native instrument microbatch in independent Newton GPU worlds.

    Runs in the caller's already-owned GPU context. This function must not acquire
    a second process lease or launch a second simulator. Results are persisted
    before being returned; callers should expose only public device observations.
    """
    if not isinstance(jobs,list) or not 1<=len(jobs)<=16:raise ValueError('Spatial microbatch must contain 1..16 specimens')
    jobs=[validate_job(j) for j in jobs]
    if any('geometry' in job for job in jobs):raise ValueError('This contact diagnostic is bounded to the declared solid specimens')
    protocol=protocol_spec(protocol_id)
    if substeps not in (8,16,32,64) or solver_iterations is not None and (type(solver_iterations)is not int or solver_iterations not in(12,48,96)) or contact_penalty is not None and (type(contact_penalty)not in(int,float) or not math.isfinite(contact_penalty) or not 1e3<=contact_penalty<=1e6):raise ValueError('Declared backend timestep/contact sensitivity bounds required')
    out=Path(output).resolve();out.mkdir(parents=True,exist_ok=False)
    source_paths=[Path(__file__),*[Path(__file__).with_name(name) for name in ('spatial_process_kernels.py','spatial_fem.py','spatial_protocol_kernels_v1.py','contact_protocol_v1.py','contact_microstate_evidence_v1.py','contact_force_acquisition_kernels_v1.py','contact_force_reconstruction_v1.py')]]
    if any('geometry'in job for job in jobs):source_paths.append(Path(__file__).with_name('architected_geometry.py'))
    sources={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in source_paths}
    for p in source_paths:(out/p.name).write_bytes(p.read_bytes())
    report=dict(status='initializing',scope=__doc__,inputs=jobs,source_sha256=sources,numerical_profile=dict(substeps_per_frame=substeps,solver_iterations=solver_iterations,contact_penalty=contact_penalty,material_contact_unchanged=True,graph_capture_substeps=2),loading_protocol=protocol)
    def save():
        tmp=out/'batch.tmp';tmp.write_text(json.dumps(report,indent=2)+'\n');tmp.replace(out/'batch.json')
    save()
    try:
        import numpy as np
        import warp as wp
        import newton
        from newton.solvers import SolverVBD
        from newton._src.solvers.vbd.vbd_coupling_kernels import _harvest_vbd_body_particle_contact_forces_on_proxy_bodies_kernel as harvest
        from .spatial_process_kernels import work,tick
        from .spatial_protocol_kernels_v1 import drive,record_nodes,record_bodies,record_work,record_contacts
        from .contact_force_acquisition_kernels_v1 import record_channels,record_notify,record_contacts as record_contact_inputs
        wp.init();wp.set_device('cuda:0');newton.use_coord_layout_targets=True
        builder=newton.ModelBuilder();builder.gravity=wp.vec3(0.,0.,0.)
        radius=.0003;thickness=.006;gap=.003;dt=1/(60*substeps)
        upper_ids=[];lower_ids=[];origins=[];initial=[];seated=[];final=[];ranges=[];meshes=[];densities=[]
        contact_stiffness=contact_penalty if contact_penalty is not None else 1e3 if any('geometry'in job for job in jobs) else 1e6
        for i,job in enumerate(jobs):
            builder.begin_world();start=len(builder.particle_q);tet_start=len(builder.tet_indices)
            x,y,z=job['dimensions_m'];origin=wp.vec3(i*.25,0.,0.);origins.append(list(origin))
            mu,lam=lame_parameters(job['young_pa'],job['poisson']);mesh=None;density=job['mass_kg']/(x*y*z)
            if 'geometry'in job:
                from .architected_geometry import build_mesh
                mesh=build_mesh(job['dimensions_m'],job['geometry']);density=job['solid_density_kg_m3']
                if not math.isclose(mesh['volume_m3']*density,job['mass_kg'],rel_tol=1e-5):raise ValueError('Loaded mass disagrees with explicit architecture volume and constituent density')
                builder.add_soft_mesh(pos=origin+wp.vec3(0.,0.,radius),rot=wp.quat_identity(),scale=1.,vel=wp.vec3(0.,0.,0.),
                    vertices=mesh['vertices_m'],indices=np.asarray(mesh['tetrahedra']).ravel().tolist(),density=density,
                    k_mu=mu,k_lambda=lam,k_damp=.2,particle_radius=radius,validate_mesh=True,label=job['specimen_id'])
                (out/f'geometry-{i}.json').write_text(json.dumps(mesh,separators=(',',':'))+'\n')
            else:
                cells=job['cells']
                builder.add_soft_grid(pos=origin+wp.vec3(-x/2,-y/2,radius),rot=wp.quat_identity(),vel=wp.vec3(0.,0.,0.),
                    dim_x=cells,dim_y=cells,dim_z=cells,cell_x=x/cells,cell_y=y/cells,cell_z=z/cells,
                    density=density,k_mu=mu,k_lambda=lam,k_damp=.2,particle_radius=radius)
            meshes.append(mesh);densities.append(density)
            ranges.append((start,len(builder.particle_q),tet_start,len(builder.tet_indices)))
            cfg=newton.ModelBuilder.ShapeConfig(density=1000.,ke=contact_stiffness,kd=.001,kf=100.,mu=.05)
            lower=builder.add_body(xform=wp.transform(origin+wp.vec3(0.,0.,-thickness/2),wp.quat_identity()),is_kinematic=True,label=f'lower-{i}')
            builder.add_shape_box(lower,hx=max(.035,x),hy=max(.035,y),hz=thickness/2,cfg=cfg);lower_ids.append(lower)
            initial.append(z+2*radius+gap+thickness/2);seated.append(z+2*radius+thickness/2);final.append(thickness/2+(z+2*radius)*(1-job['max_strain']))
            upper=builder.add_body(xform=wp.transform(origin+wp.vec3(0.,0.,initial[-1]),wp.quat_identity()),is_kinematic=True,label=f'upper-{i}')
            builder.add_shape_box(upper,hx=max(.035,x),hy=max(.035,y),hz=thickness/2,cfg=cfg);upper_ids.append(upper)
            builder.end_world()
        builder.color();model=builder.finalize(device='cuda:0')
        model.soft_contact_ke=contact_stiffness;model.soft_contact_kd=.001;model.soft_contact_mu=.05
        state=model.state();other=model.state();control=model.control()
        rest=state.particle_q.numpy();tets=model.tet_indices.numpy()
        masses=np.zeros(len(rest),dtype=np.float32)
        for density,(lo,hi,ta,tb) in zip(densities,ranges):
            p=rest[tets[ta:tb]];v=np.abs(np.linalg.det(np.swapaxes(p[:,1:]-p[:,:1],1,2)))/6
            for k in range(4):np.add.at(masses,tets[ta:tb,k],v*density/4)
        model.particle_mass.assign(masses);model.particle_inv_mass.assign(1/masses)
        capacity=16384 if any(meshes) else 4096
        iterations=solver_iterations if solver_iterations is not None else 96 if any(meshes) else 12
        solver=SolverVBD(model,iterations=iterations,particle_enable_self_contact=False,particle_enable_tile_solve=False,
            rigid_contact_hard=False,rigid_body_particle_contact_buffer_size=capacity)
        pipeline=newton.CollisionPipeline(model,soft_contact_margin=.001,soft_contact_max=capacity*len(jobs));contacts=pipeline.contacts()
        clock=wp.zeros(1,dtype=int,device=model.device);upper=wp.array(upper_ids,dtype=int,device=model.device)
        origin_array=wp.array(origins,dtype=wp.vec3,device=model.device);initial_array=wp.array(initial,dtype=float,device=model.device);final_array=wp.array(final,dtype=float,device=model.device)
        reactions=wp.zeros(model.body_count,dtype=wp.spatial_vector,device=model.device)
        mapping=wp.array(list(range(model.body_count)),dtype=int,device=model.device)
        history=wp.array([[0.,z,0.] for z in initial],dtype=float,ndim=2,device=model.device)
        seat_array=wp.array(seated,dtype=float,device=model.device)
        times=wp.array([protocol[k] for k in ('warmup_s','approach_s','dwell_s','load_s','hold_s','return_s')],dtype=float,device=model.device)
        total_frames=round(protocol['total_s']*60);steps=total_frames*substeps
        node_q=wp.zeros((steps,model.particle_count),dtype=wp.vec3,device=model.device)
        node_qd=wp.zeros((steps,model.particle_count),dtype=wp.vec3,device=model.device)
        body_q=wp.zeros((steps,model.body_count),dtype=wp.transform,device=model.device)
        body_qd=wp.zeros((steps,model.body_count),dtype=wp.spatial_vector,device=model.device)
        body_f=wp.zeros((steps,model.body_count),dtype=wp.spatial_vector,device=model.device)
        micro_work=wp.zeros((steps,len(jobs)),dtype=float,device=model.device)
        contact_potential=wp.zeros((steps,len(jobs)),dtype=float,device=model.device)
        maximum_depth=wp.zeros((steps,len(jobs)),dtype=float,device=model.device)
        contact_count=wp.zeros((steps,len(jobs)),dtype=int,device=model.device)
        unsupported_count=wp.zeros((steps,len(jobs)),dtype=int,device=model.device)
        penalty_min=wp.full((steps,len(jobs)),1e30,dtype=float,device=model.device)
        penalty_max=wp.zeros((steps,len(jobs)),dtype=float,device=model.device)
        initial_body=state.body_q.numpy();initial_body_qd=state.body_qd.numpy();initial_node_qd=state.particle_qd.numpy()
        initial_node_q=state.particle_q.numpy();particle_radius=model.particle_radius.numpy()
        shape_body=model.shape_body.numpy();shape_margin=model.shape_margin.numpy()
        initial_path=out/'initial-states.npz'
        np.savez_compressed(initial_path,node_q_m=initial_node_q,node_qd_m_s=initial_node_qd,body_q=initial_body,body_qd=initial_body_qd,
            rest_positions_m=rest,particle_mass_kg=masses,particle_radius_m=particle_radius,shape_body=shape_body,shape_margin_m=shape_margin,
            upper_ids=np.asarray(upper_ids),lower_ids=np.asarray(lower_ids),particle_world=model.particle_world.numpy(),body_world=model.body_world.numpy())
        report['initial_state_artifact']=dict(path=str(initial_path),sha256=hashlib.sha256(initial_path.read_bytes()).hexdigest(),bytes=initial_path.stat().st_size)
        initial_proofs=[];report['initial_state_reference']=initial_proofs
        if not solver._coupling_has_rigid_avbd_state:raise RuntimeError('Public VBD force acquisition must use its explicit rigid/soft contact path')
        previous_body=wp.zeros_like(state.body_q);previous_body_qd=wp.zeros_like(state.body_qd)
        before_notify_pose=wp.zeros_like(state.body_q);before_notify_qd=wp.zeros_like(state.body_qd)
        before_notify_pose_rows=wp.zeros((steps,model.body_count),dtype=wp.transform,device=model.device)
        after_notify_pose_rows=wp.zeros((steps,model.body_count),dtype=wp.transform,device=model.device)
        before_notify_qd_rows=wp.zeros((steps,model.body_count),dtype=wp.spatial_vector,device=model.device)
        after_notify_qd_rows=wp.zeros((steps,model.body_count),dtype=wp.spatial_vector,device=model.device)
        legacy_reactions=wp.zeros_like(reactions);corrected_reactions=wp.zeros_like(reactions)
        legacy_history=wp.array([[0.,z,0.] for z in initial],dtype=float,ndim=2,device=model.device)
        corrected_history=wp.array([[0.,z,0.] for z in initial],dtype=float,ndim=2,device=model.device)
        previous_body_rows=wp.zeros((steps,model.body_count),dtype=wp.transform,device=model.device)
        legacy_force_rows=wp.zeros((steps,model.body_count),dtype=wp.spatial_vector,device=model.device)
        corrected_force_rows=wp.zeros((steps,model.body_count),dtype=wp.spatial_vector,device=model.device)
        legacy_work_rows=wp.zeros((steps,len(jobs)),dtype=float,device=model.device)
        corrected_work_rows=wp.zeros((steps,len(jobs)),dtype=float,device=model.device)
        contact_capacity=512
        contact_counts=wp.zeros(steps,dtype=int,device=model.device)
        contact_indices=wp.full((steps,contact_capacity),wp.vec3i(-1,-1,-1),dtype=wp.vec3i,device=model.device)
        contact_bary=wp.zeros((steps,contact_capacity),dtype=wp.vec3,device=model.device)
        contact_shapes=wp.full((steps,contact_capacity),-1,dtype=int,device=model.device)
        contact_body_pos=wp.zeros((steps,contact_capacity),dtype=wp.vec3,device=model.device)
        contact_body_vel=wp.zeros((steps,contact_capacity),dtype=wp.vec3,device=model.device)
        contact_normal=wp.zeros((steps,contact_capacity),dtype=wp.vec3,device=model.device)
        contact_penalty_rows=wp.zeros((steps,contact_capacity),dtype=float,device=model.device)
        contact_kd_rows=wp.zeros((steps,contact_capacity),dtype=float,device=model.device)
        contact_mu_rows=wp.zeros((steps,contact_capacity),dtype=float,device=model.device)
        # Initialize any upstream output-buffer/module state without advancing
        # the simulator or accumulating work. Both paths still run every step.
        solver.coupling_notify_input_state_update(state,newton.StateFlags.BODY_Q,dt=dt)
        solver.coupling_harvest_proxy_wrenches(mapping,reactions,body_qd_before=state.body_qd,state=state,state_out=state,contacts=contacts,dt=dt)
        if (int(clock.numpy()[0])!=0 or not np.array_equal(state.particle_q.numpy(),initial_node_q)
                or not np.array_equal(state.particle_qd.numpy(),initial_node_qd)
                or not np.array_equal(state.body_q.numpy(),initial_body)
                or not np.array_equal(state.body_qd.numpy(),initial_body_qd)):
            raise RuntimeError('Public sensor initialization changed physical state before the normal first step')
        report['force_acquisition']=dict(schema_version='native-public-contact-force-acquisition-1',primary='SolverVBD.coupling_notify_input_state_update BEFORE step + coupling_harvest_proxy_wrenches AFTER step',
            previous_pose_snapshot='actual body history after public notify and before step',
            legacy_comparison='private body-particle harvest with already-advanced poststep body_q_prev; not qualified',
            corrected_private_comparison='same private harvest with retained pre-step history',
            full_active_contact_input_records=True,contact_record_capacity=contact_capacity,extra_physics_steps=0,
            initial_public_api_warmup_preserved_physical_state=True,
            public_notify_may_change_effective_solve_history=True,pure_readback_only_change_claimed=False,
            comparison_tolerances=dict(public_corrected_wrench_rtol=1e-5,public_corrected_wrench_atol=2e-5,
                independent_force_rtol=2e-4,independent_force_atol_N=.002,independent_torque_rtol=2e-4,independent_torque_atol_Nm=2e-6,
                independent_work_rtol=1e-3,independent_work_atol_J=1e-6,public_corrected_work_rtol=1e-5,public_corrected_work_atol_J=2e-8),
            acquisition_time_convention='row r stores poststep particles with kinematic platen explicitly driven at r*dt; row timestamp is (r+1)*dt')
        for i,(lo,hi,ta,tb) in enumerate(ranges):
            lower_shapes=np.where(shape_body==lower_ids[i])[0];upper_shapes=np.where(shape_body==upper_ids[i])[0]
            if len(lower_shapes)!=1 or len(upper_shapes)!=1:raise RuntimeError('Exactly one declared box platen shape per body required')
            lower_top=initial_body[lower_ids[i],2]+thickness/2
            upper_bottom=initial_body[upper_ids[i],2]-thickness/2
            lower_depth=np.maximum(particle_radius[lo:hi]+shape_margin[lower_shapes[0]]-(initial_node_q[lo:hi,2]-lower_top),0.)
            upper_depth=np.maximum(particle_radius[lo:hi]+shape_margin[upper_shapes[0]]-(upper_bottom-initial_node_q[lo:hi,2]),0.)
            initial_contact_potential=float(.5*contact_stiffness*(np.sum(lower_depth.astype(float)**2)+np.sum(upper_depth.astype(float)**2)))
            proof=dict(specimen_id=jobs[i]['specimen_id'],nodes_exactly_rest=bool(np.array_equal(initial_node_q[lo:hi],rest[lo:hi])),
                maximum_initial_node_speed_m_s=float(np.linalg.norm(initial_node_qd[lo:hi],axis=1).max()),
                maximum_initial_body_speed=float(np.abs(initial_body_qd[[lower_ids[i],upper_ids[i]]]).max()),
                initial_contact_penalty_potential_J=initial_contact_potential,
                maximum_initial_penetration_m=float(max(lower_depth.max(),upper_depth.max())),
                lower_top_m=float(lower_top),upper_bottom_m=float(upper_bottom),
                lower_shape=int(lower_shapes[0]),upper_shape=int(upper_shapes[0]),
                initial_penetration_tolerance_m=1e-8,initial_contact_energy_tolerance_J=1e-10,
                evidence_scope='actual initial arrays and declared flat axis-aligned box platen geometry; instantaneous configured contact law')
            initial_proofs.append(proof)
            if (not proof['nodes_exactly_rest'] or proof['maximum_initial_node_speed_m_s']>1e-12 or proof['maximum_initial_body_speed']>1e-12
                    or proof['maximum_initial_penetration_m']>1e-8 or initial_contact_potential>1e-10
                    or not np.allclose(initial_body[[lower_ids[i],upper_ids[i]],3:],[0.,0.,0.,1.],rtol=0.,atol=0.)):
                raise RuntimeError('Actual initial rest, zero velocity or zero contact-energy reference is not established')
        def step():
            nonlocal state,other
            wp.launch(drive,dim=len(jobs),inputs=[clock,dt,upper,origin_array,initial_array,seat_array,final_array,times,2 if protocol_id=='original-linear' else int(protocol['smooth'])],outputs=[state.body_q,state.body_qd],device=model.device)
            wp.copy(before_notify_pose,solver.body_q_prev);wp.copy(before_notify_qd,state.body_qd)
            solver.coupling_notify_input_state_update(state,newton.StateFlags.BODY_Q,dt=dt)
            wp.copy(previous_body,solver._coupling_body_q_prev_snapshot);wp.copy(previous_body_qd,state.body_qd)
            wp.launch(record_notify,dim=model.body_count,inputs=[clock,before_notify_pose,solver.body_q_prev,before_notify_qd,previous_body_qd],
                outputs=[before_notify_pose_rows,after_notify_pose_rows,before_notify_qd_rows,after_notify_qd_rows],device=model.device)
            state.clear_forces();pipeline.collide(state,contacts);solver.step(state,other,control,contacts,dt);state,other=other,state
            reactions.zero_();legacy_reactions.zero_();corrected_reactions.zero_()
            wp.launch(harvest,dim=contacts.soft_contact_max,inputs=[dt,mapping,state.particle_q,solver.particle_q_prev,model.particle_radius,state.body_q,solver.body_q_prev,state.body_qd,model.body_com,float(solver.friction_epsilon),
                solver.body_particle_contact_penalty_k,solver.body_particle_contact_material_kd,solver.body_particle_contact_material_mu,contacts.soft_contact_count,contacts.soft_contact_indices,contacts.soft_contact_barycentric,contacts.soft_contact_shape,
                contacts.soft_contact_body_pos,contacts.soft_contact_body_vel,contacts.soft_contact_normal,model.shape_margin,model.shape_body],outputs=[legacy_reactions],device=model.device)
            wp.launch(harvest,dim=contacts.soft_contact_max,inputs=[dt,mapping,state.particle_q,solver.particle_q_prev,model.particle_radius,state.body_q,previous_body,state.body_qd,model.body_com,float(solver.friction_epsilon),
                solver.body_particle_contact_penalty_k,solver.body_particle_contact_material_kd,solver.body_particle_contact_material_mu,contacts.soft_contact_count,contacts.soft_contact_indices,contacts.soft_contact_barycentric,contacts.soft_contact_shape,
                contacts.soft_contact_body_pos,contacts.soft_contact_body_vel,contacts.soft_contact_normal,model.shape_margin,model.shape_body],outputs=[corrected_reactions],device=model.device)
            solver.coupling_harvest_proxy_wrenches(mapping,reactions,body_qd_before=previous_body_qd,state=other,state_out=state,contacts=contacts,dt=dt)
            wp.launch(work,dim=len(jobs),inputs=[upper,state.body_q,reactions],outputs=[history],device=model.device)
            wp.launch(work,dim=len(jobs),inputs=[upper,state.body_q,legacy_reactions],outputs=[legacy_history],device=model.device)
            wp.launch(work,dim=len(jobs),inputs=[upper,state.body_q,corrected_reactions],outputs=[corrected_history],device=model.device)
            wp.launch(record_channels,dim=model.body_count,inputs=[clock,previous_body,legacy_reactions,corrected_reactions],outputs=[previous_body_rows,legacy_force_rows,corrected_force_rows],device=model.device)
            wp.launch(record_work,dim=len(jobs),inputs=[clock,legacy_history],outputs=[legacy_work_rows],device=model.device)
            wp.launch(record_work,dim=len(jobs),inputs=[clock,corrected_history],outputs=[corrected_work_rows],device=model.device)
            wp.launch(record_contact_inputs,dim=contact_capacity,inputs=[clock,contacts.soft_contact_count,contacts.soft_contact_indices,contacts.soft_contact_barycentric,
                contacts.soft_contact_shape,contacts.soft_contact_body_pos,contacts.soft_contact_body_vel,contacts.soft_contact_normal,
                solver.body_particle_contact_penalty_k,solver.body_particle_contact_material_kd,solver.body_particle_contact_material_mu],
                outputs=[contact_counts,contact_indices,contact_bary,contact_shapes,contact_body_pos,contact_body_vel,contact_normal,contact_penalty_rows,contact_kd_rows,contact_mu_rows],device=model.device)
            wp.launch(record_nodes,dim=model.particle_count,inputs=[clock,state.particle_q,state.particle_qd],outputs=[node_q,node_qd],device=model.device)
            wp.launch(record_bodies,dim=model.body_count,inputs=[clock,state.body_q,state.body_qd,reactions],outputs=[body_q,body_qd,body_f],device=model.device)
            wp.launch(record_work,dim=len(jobs),inputs=[clock,history],outputs=[micro_work],device=model.device)
            wp.launch(record_contacts,dim=contacts.soft_contact_max,inputs=[clock,contacts.soft_contact_count,contacts.soft_contact_indices,contacts.soft_contact_barycentric,
                contacts.soft_contact_shape,contacts.soft_contact_body_pos,contacts.soft_contact_normal,state.particle_q,model.particle_radius,state.body_q,
                model.shape_margin,model.shape_body,model.body_world,solver.body_particle_contact_penalty_k],outputs=[contact_potential,maximum_depth,contact_count,unsupported_count,penalty_min,penalty_max],device=model.device)
            wp.launch(tick,dim=1,inputs=[clock],device=model.device)
        with wp.ScopedCapture(device=model.device) as capture:
            for _ in range(2):step()
        frames=[[] for _ in jobs];started=time.monotonic()
        for frame in range(total_frames):
            for _ in range(substeps//2):wp.capture_launch(capture.graph)
            if frame%2 and frame!=total_frames-1:continue
            positions=state.particle_q.numpy();body=state.body_q.numpy();force=reactions.numpy();work_values=history.numpy()
            legacy_force=legacy_reactions.numpy();corrected_force=corrected_reactions.numpy();legacy_work=legacy_history.numpy();corrected_work=corrected_history.numpy()
            if frame==54 and any(meshes):
                count=int(contacts.soft_contact_count.numpy()[0]);corners=contacts.soft_contact_indices.numpy()[:count];bary=contacts.soft_contact_barycentric.numpy()[:count]
                shapes=contacts.soft_contact_shape.numpy()[:count];normals=contacts.soft_contact_normal.numpy()[:count];local=contacts.soft_contact_body_pos.numpy()[:count]
                ids=corners[:,0];body_ids=model.shape_body.numpy()[shapes];point=local+body[body_ids,:3]
                depth=-np.sum(normals*(positions[ids]-point),axis=1)+model.particle_radius.numpy()[ids]+model.shape_margin.numpy()[shapes]
                penalty=solver.body_particle_contact_penalty_k.numpy()[:count]
                report['contact_diagnostic']=dict(count=count,capacity=contacts.soft_contact_max,non_vertex_records=int(np.sum(corners[:,1]>=0)),
                    barycentric_values=np.unique(bary,axis=0).tolist()[:20],body_poses=body.tolist(),reaction=force.tolist(),
                    vertex_normal_penalty=[float(np.sum(np.maximum(depth[body_ids==b],0)*penalty[body_ids==b])) for b in range(model.body_count)],
                    maximum_penetration_m=[float(np.maximum(depth[body_ids==b],0).max(initial=0)) for b in range(model.body_count)])
            for i,(job,(lo,hi,ta,tb)) in enumerate(zip(jobs,ranges)):
                points=positions[lo:hi]-np.array(origins[i]);r=rest[lo:hi]-np.array(origins[i]);local_tets=tets[ta:tb]-lo
                frames[i].append(dict(frame=frame,time_s=(frame+1)/60,positions_m=points.tolist(),upper_platen_center_m=(body[upper_ids[i],:3]-origins[i]).tolist(),
                    upper_reaction_N=force[upper_ids[i],:3].tolist(),lower_reaction_N=force[lower_ids[i],:3].tolist(),external_platen_work_J=float(work_values[i,2]),
                    height_m=float(np.ptp(points[:,2])),width_x_m=float(np.ptp(points[:,0])),width_y_m=float(np.ptp(points[:,1])),
                    legacy_upper_reaction_N=legacy_force[upper_ids[i],:3].tolist(),corrected_private_upper_reaction_N=corrected_force[upper_ids[i],:3].tolist(),
                    legacy_external_platen_work_J=float(legacy_work[i,2]),corrected_private_external_platen_work_J=float(corrected_work[i,2]),
                    **elastic_evidence(r,points,local_tets,job['young_pa'],job['poisson'])))
        actual_steps=int(clock.numpy()[0])
        if actual_steps!=steps:raise RuntimeError('Diagnostic must acquire exactly every normal physical substep')
        raw=dict(node_q_m=node_q.numpy(),node_qd_m_s=node_qd.numpy(),body_q=body_q.numpy(),body_qd=body_qd.numpy(),body_f=body_f.numpy(),
                 work_J=micro_work.numpy(),contact_potential_J=contact_potential.numpy(),maximum_penetration_m=maximum_depth.numpy(),
                 contact_count=contact_count.numpy(),unsupported_contact_count=unsupported_count.numpy(),penalty_min_N_m=penalty_min.numpy(),
                 penalty_max_N_m=penalty_max.numpy(),rest_positions_m=rest,tetrahedra=tets,particle_mass_kg=masses,
                 initial_body_q=initial_body,initial_body_qd=initial_body_qd,initial_node_q_m=initial_node_q,initial_node_qd_m_s=initial_node_qd,
                 particle_radius_m=particle_radius,shape_body=shape_body,shape_margin_m=shape_margin,
                 particle_world=model.particle_world.numpy(),body_world=model.body_world.numpy(),upper_ids=np.asarray(upper_ids),lower_ids=np.asarray(lower_ids))
        raw.update(history_body_q_prev=previous_body_rows.numpy(),legacy_body_f=legacy_force_rows.numpy(),corrected_private_body_f=corrected_force_rows.numpy(),
            before_notify_body_history=before_notify_pose_rows.numpy(),after_notify_body_history=after_notify_pose_rows.numpy(),
            before_notify_body_qd=before_notify_qd_rows.numpy(),after_notify_body_qd=after_notify_qd_rows.numpy(),body_flags=model.body_flags.numpy(),
            legacy_work_J=legacy_work_rows.numpy(),corrected_private_work_J=corrected_work_rows.numpy(),contact_record_count=contact_counts.numpy(),
            contact_indices=contact_indices.numpy(),contact_barycentric=contact_bary.numpy(),contact_shape=contact_shapes.numpy(),
            contact_body_pos=contact_body_pos.numpy(),contact_body_vel=contact_body_vel.numpy(),contact_normal=contact_normal.numpy(),
            contact_penalty_N_m=contact_penalty_rows.numpy(),contact_kd_N_s_m=contact_kd_rows.numpy(),contact_mu=contact_mu_rows.numpy(),
            body_com_m=model.body_com.numpy(),friction_epsilon=np.asarray(float(solver.friction_epsilon)))
        raw['penalty_min_N_m'][raw['contact_count']==0]=0.
        micro_path=out/'substep-states.npz';np.savez_compressed(micro_path,**raw)
        micro_sha=hashlib.sha256(micro_path.read_bytes()).hexdigest()
        report['contact_record_overflow']=bool(np.any(raw['contact_record_count']>contact_capacity))
        report['maximum_active_contact_records']=int(raw['contact_record_count'].max())
        if report['contact_record_overflow']:
            report['overflow_artifact']=dict(path=str(micro_path),sha256=micro_sha)
            raise RuntimeError('Actual active contact records exceeded retained diagnostic capacity; truncated evidence is not qualified')
        previous_nodes=np.concatenate((raw['initial_node_q_m'][None,:,:],raw['node_q_m'][:-1]),axis=0)
        bdf1=np.allclose(raw['node_qd_m_s'],(raw['node_q_m'].astype(float)-previous_nodes.astype(float))/dt,rtol=2e-5,atol=2e-8)
        common=dict(particle_q=raw['node_q_m'],particle_prev=previous_nodes,body_q=raw['body_q'],indices=raw['contact_indices'],
            barycentric=raw['contact_barycentric'],shape=raw['contact_shape'],body_pos=raw['contact_body_pos'],body_vel=raw['contact_body_vel'],
            normal=raw['contact_normal'],penalty=raw['contact_penalty_N_m'],kd=raw['contact_kd_N_s_m'],mu=raw['contact_mu'],counts=raw['contact_record_count'],
            particle_radius=raw['particle_radius_m'],shape_body=raw['shape_body'],shape_margin=raw['shape_margin_m'],dt_s=dt,
            friction_epsilon=float(raw['friction_epsilon']),body_com=raw['body_com_m'])
        independent=vertex_contact_forces(**common,body_prev=raw['history_body_q_prev'])
        independent_wrench=independent['body_wrench_N_Nm']
        comparison=dict(nodal_previous_history_verified_from_actual_BDF1=bool(bdf1),
            public_snapshot_matches_actual_post_notify_history=bool(np.array_equal(raw['history_body_q_prev'],raw['after_notify_body_history'])),
            public_and_corrected_private_wrenches_match=bool(np.allclose(raw['body_f'],raw['corrected_private_body_f'],rtol=1e-5,atol=2e-5)),
            independent_corrected_force_matches_public=bool(np.allclose(raw['body_f'][:,:,:3],independent_wrench[:,:,:3],rtol=2e-4,atol=.002)),
            independent_corrected_torque_matches_public=bool(np.allclose(raw['body_f'][:,:,3:],independent_wrench[:,:,3:],rtol=2e-4,atol=2e-6)),
            maximum_independent_force_error_N=float(np.max(np.abs(raw['body_f'][:,:,:3]-independent_wrench[:,:,:3]))),
            maximum_independent_torque_error_Nm=float(np.max(np.abs(raw['body_f'][:,:,3:]-independent_wrench[:,:,3:]))),
            maximum_public_legacy_force_difference_N=float(np.max(np.abs(raw['body_f'][:,:,:3]-raw['legacy_body_f'][:,:,:3]))),
            maximum_notify_history_pose_change=float(np.max(np.abs(raw['before_notify_body_history']-raw['after_notify_body_history']))),
            maximum_notify_input_velocity_change=float(np.max(np.abs(raw['before_notify_body_qd']-raw['after_notify_body_qd']))),
            scope='Three sensor paths on the same actual poststep state; cross-run physics identity is not assumed')
        del independent
        legacy_independent=vertex_contact_forces(**common,body_prev=raw['body_q'])
        comparison['independent_legacy_force_matches_private']=bool(np.allclose(raw['legacy_body_f'][:,:,:3],legacy_independent['body_force_N'],rtol=2e-4,atol=.002))
        del legacy_independent
        independent_work=[]
        for world,body_id in enumerate(upper_ids):
            z=raw['body_q'][:,body_id,2].astype(float);f=independent_wrench[:,body_id,2]
            work_trace=np.cumsum(.5*(np.r_[0.,f[:-1]]+f)*(np.r_[initial[world],z[:-1]]-z))
            independent_work.append(work_trace)
        independent_work=np.asarray(independent_work).T
        comparison['independent_public_work_matches']=bool(np.allclose(raw['work_J'],independent_work,rtol=1e-3,atol=1e-6))
        comparison['maximum_independent_public_work_error_J']=float(np.max(np.abs(raw['work_J']-independent_work)))
        comparison['public_and_corrected_private_work_match']=bool(np.allclose(raw['work_J'],raw['corrected_private_work_J'],rtol=1e-5,atol=2e-8))
        required_sensor_checks=('nodal_previous_history_verified_from_actual_BDF1','public_snapshot_matches_actual_post_notify_history','public_and_corrected_private_wrenches_match',
            'independent_corrected_force_matches_public','independent_corrected_torque_matches_public',
            'independent_legacy_force_matches_private','independent_public_work_matches','public_and_corrected_private_work_match')
        comparison['all_declared_sensor_comparisons_verified']=all(comparison[key]is True for key in required_sensor_checks)
        report['force_path_comparison']=comparison
        report['substep_state_artifact']=dict(path=str(micro_path),sha256=micro_sha,steps=actual_steps,bytes=micro_path.stat().st_size,
            initial_state_included=True,extra_physics_steps=0,scope='actual native node/body/force/work/contact acquisition; contact potential is instantaneous harvested law evidence')
        results=[]
        for i,(job,(lo,hi,ta,tb)) in enumerate(zip(jobs,ranges)):
            case=out/f'job-{i}';case.mkdir();local_tets=tets[ta:tb]-lo
            trace=dict(schema_version='spatial-compression-1',source='actual batched Newton GPU solver nodal output',specimen_id=job['specimen_id'],
                rest_positions_m=(rest[lo:hi]-np.array(origins[i])).tolist(),tetrahedra=local_tets.tolist(),surface_triangles=boundary_triangles(local_tets).tolist(),
                platen_size_m=[2*max(.035,job['dimensions_m'][0]),2*max(.035,job['dimensions_m'][1]),thickness],frames=frames[i],
                material=dict(young_pa=job['young_pa'],poisson=job['poisson'],density_kg_m3=densities[i]))
            if meshes[i]is not None:
                trace['architecture']={k:meshes[i][k] for k in ('geometry','mesh_sha256','volume_m3','relative_density','centroid_m','inertia_per_kg_m2','discretization')}
            trace['numerics']=dict(dt_s=dt,iterations=iterations,substeps_per_frame=substeps,self_contact=False,per_vertex_contact_stiffness_N_per_m=contact_stiffness,graph_capture_substeps=2)
            trace['loading_protocol']=protocol
            trace['force_acquisition']=report['force_acquisition']
            trace['force_path_comparison']=comparison
            trace['substep_state_artifact']=report['substep_state_artifact']
            accounting=account_world(rest=rest[lo:hi],positions=raw['node_q_m'][:,lo:hi],velocities=raw['node_qd_m_s'][:,lo:hi],tetrahedra=local_tets,
                masses=masses[lo:hi],young_pa=job['young_pa'],poisson=job['poisson'],upper_positions=raw['body_q'][:,upper_ids[i],:3],
                upper_forces=raw['body_f'][:,upper_ids[i],:3],recorded_work=raw['work_J'][:,i],initial_upper_z=initial[i],
                contact_potential=raw['contact_potential_J'][:,i],maximum_depth=raw['maximum_penetration_m'][:,i],contact_count=raw['contact_count'][:,i],
                unsupported_count=raw['unsupported_contact_count'][:,i],penalty_min=raw['penalty_min_N_m'][:,i],penalty_max=raw['penalty_max_N_m'][:,i],dt_s=dt)
            accounting.update(schema_version='native-contact-substeps-1',specimen_id=job['specimen_id'],loading_protocol=protocol,initial_state_reference=initial_proofs[i],
                substep_state_sha256=micro_sha,actual_substeps=actual_steps,extra_physics_steps=0)
            accounting_raw=json.dumps(accounting,separators=(',',':')).encode()+b'\n'
            (case/'substep-accounting.json').write_bytes(accounting_raw)
            trace['substep_accounting_artifact']=dict(path=str(case/'substep-accounting.json'),sha256=hashlib.sha256(accounting_raw).hexdigest())
            trace_raw=json.dumps(trace,separators=(',',':')).encode()+b'\n';(case/'spatial-trace.json').write_bytes(trace_raw)
            hold=[f for f in frames[i] if protocol['hold_sample_window_s'][0]<=f['time_s']<=protocol['hold_sample_window_s'][1]]
            energy=float(np.mean([f['energy_J'] for f in hold]));reaction=float(np.mean([f['upper_reaction_N'][2] for f in hold]));external_work=hold[-1]['external_platen_work_J']
            minimum=min(f['min_volume_ratio'] for f in frames[i]);mass=float(masses[lo:hi].sum())
            upper_hold=np.asarray([f['upper_reaction_N'] for f in hold]);lower_hold=np.asarray([f['lower_reaction_N'] for f in hold])
            imbalance=float(np.linalg.norm(np.mean(upper_hold+lower_hold,axis=0))/max(abs(reaction),1e-12))
            valid=minimum>.1 and energy>0 and .8<external_work/energy<1.2 and abs(mass/job['mass_kg']-1)<1e-5 and imbalance<=.05
            valid=bool(valid and accounting['summary']['all_states_finite'] and accounting['summary']['all_substep_work_matches'] and accounting['summary']['unsupported_nonvertex_contact_records']==0
                and comparison['all_declared_sensor_comparisons_verified'])
            results.append(dict(provider='newton_spatial_neo_hookean_v1',specimen_id=job['specimen_id'],elastic_strain_energy_J=energy,
                hold_reaction_N=reaction,external_platen_work_J=external_work,min_volume_ratio=minimum,hold_force_imbalance=imbalance,within_declared_domain=bool(valid),
                substep_accounting_sha256=hashlib.sha256(accounting_raw).hexdigest(),substep_accounting_summary=accounting['summary'],
                dimensions_m=job['dimensions_m'],max_strain=job['max_strain'],trace_artifact=str(case/'spatial-trace.json'),trace_sha256=hashlib.sha256(trace_raw).hexdigest(),
                device='cuda:0',particle_count=hi-lo,tetrahedron_count=tb-ta,
                validity='Synthetic 3D elastic material/contact process; distinct rigid handling proxy. Self-contact disabled. No calibrated real material, fracture or plasticity.',
                **(dict(geometry=job['geometry'],mesh_sha256=meshes[i]['mesh_sha256'],rest_volume_m3=meshes[i]['volume_m3']) if meshes[i]is not None else {})))
        report.update(status='passed' if all(r['within_declared_domain'] for r in results) else 'invalid_numerical_domain',results=results,
            world_count=len(jobs),newton_world_count=model.world_count,world_ids=model.particle_world.numpy().tolist(),
            runtime={k:importlib.metadata.version(k) for k in ('newton','warp-lang')},wall_time_s=time.monotonic()-started)
        save();return results
    except BaseException as exc:report.update(status='failed',error=repr(exc));save();raise

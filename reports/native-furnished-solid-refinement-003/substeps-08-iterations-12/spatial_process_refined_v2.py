"""Same native spatial physics with bounded two-substep CUDA graph capture.

Each frame replays that unchanged two-substep graph substeps/2 times. No kernel,
timestep, iteration, contact/material/damping, actuator or work rule is changed.
The fresh baseline replay and numerical qualification remain mandatory.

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


def solve_jobs(jobs,output,*,substeps=8,contact_penalty=None,solver_iterations=None):
    """Solve a native instrument microbatch in independent Newton GPU worlds.

    Runs in the caller's already-owned GPU context. This function must not acquire
    a second process lease or launch a second simulator. Results are persisted
    before being returned; callers should expose only public device observations.
    """
    if not isinstance(jobs,list) or not 1<=len(jobs)<=16:raise ValueError('Spatial microbatch must contain 1..16 specimens')
    jobs=[validate_job(j) for j in jobs]
    if substeps not in (8,16,32,64) or solver_iterations is not None and (type(solver_iterations)is not int or solver_iterations not in(12,48,96)) or contact_penalty is not None and (type(contact_penalty)not in(int,float) or not math.isfinite(contact_penalty) or not 1e3<=contact_penalty<=1e6):raise ValueError('Declared backend timestep/contact sensitivity bounds required')
    out=Path(output).resolve();out.mkdir(parents=True,exist_ok=False)
    source_paths=[Path(__file__),Path(__file__).with_name('spatial_process_kernels.py'),Path(__file__).with_name('spatial_fem.py')]
    if any('geometry'in job for job in jobs):source_paths.append(Path(__file__).with_name('architected_geometry.py'))
    sources={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in source_paths}
    for p in source_paths:(out/p.name).write_bytes(p.read_bytes())
    report=dict(status='initializing',scope=__doc__,inputs=jobs,source_sha256=sources,numerical_profile=dict(substeps_per_frame=substeps,solver_iterations=solver_iterations,contact_penalty=contact_penalty,physical_model_unchanged=True,graph_capture_substeps=2))
    def save():
        tmp=out/'batch.tmp';tmp.write_text(json.dumps(report,indent=2)+'\n');tmp.replace(out/'batch.json')
    save()
    try:
        import numpy as np
        import warp as wp
        import newton
        from newton.solvers import SolverVBD
        from newton._src.solvers.vbd.vbd_coupling_kernels import _harvest_vbd_body_particle_contact_forces_on_proxy_bodies_kernel as harvest
        from .spatial_process_kernels import drive,work,tick
        wp.init();wp.set_device('cuda:0');newton.use_coord_layout_targets=True
        builder=newton.ModelBuilder();builder.gravity=wp.vec3(0.,0.,0.)
        radius=.0003;thickness=.006;gap=.003;dt=1/(60*substeps)
        upper_ids=[];lower_ids=[];origins=[];initial=[];final=[];ranges=[];meshes=[];densities=[]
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
            initial.append(z+2*radius+gap+thickness/2);final.append(thickness/2+(z+2*radius)*(1-job['max_strain']))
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
        def step():
            nonlocal state,other
            wp.launch(drive,dim=len(jobs),inputs=[clock,dt,upper,origin_array,initial_array,final_array],outputs=[state.body_q,state.body_qd],device=model.device)
            state.clear_forces();pipeline.collide(state,contacts);solver.step(state,other,control,contacts,dt);state,other=other,state
            reactions.zero_()
            wp.launch(harvest,dim=contacts.soft_contact_max,inputs=[dt,mapping,state.particle_q,solver.particle_q_prev,model.particle_radius,state.body_q,solver.body_q_prev,state.body_qd,model.body_com,float(solver.friction_epsilon),
                solver.body_particle_contact_penalty_k,solver.body_particle_contact_material_kd,solver.body_particle_contact_material_mu,contacts.soft_contact_count,contacts.soft_contact_indices,contacts.soft_contact_barycentric,contacts.soft_contact_shape,
                contacts.soft_contact_body_pos,contacts.soft_contact_body_vel,contacts.soft_contact_normal,model.shape_margin,model.shape_body],outputs=[reactions],device=model.device)
            wp.launch(work,dim=len(jobs),inputs=[upper,state.body_q,reactions],outputs=[history],device=model.device)
            wp.launch(tick,dim=1,inputs=[clock],device=model.device)
        with wp.ScopedCapture(device=model.device) as capture:
            for _ in range(2):step()
        frames=[[] for _ in jobs];started=time.monotonic()
        for frame in range(120):
            for _ in range(substeps//2):wp.capture_launch(capture.graph)
            if frame%2 and frame!=119:continue
            positions=state.particle_q.numpy();body=state.body_q.numpy();force=reactions.numpy();work_values=history.numpy()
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
                    **elastic_evidence(r,points,local_tets,job['young_pa'],job['poisson'])))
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
            raw=json.dumps(trace,separators=(',',':')).encode()+b'\n';(case/'spatial-trace.json').write_bytes(raw)
            hold=[f for f in frames[i] if .85<=f['time_s']<=1.05]
            energy=float(np.mean([f['energy_J'] for f in hold]));reaction=float(np.mean([f['upper_reaction_N'][2] for f in hold]));external_work=hold[-1]['external_platen_work_J']
            minimum=min(f['min_volume_ratio'] for f in frames[i]);mass=float(masses[lo:hi].sum())
            valid=minimum>.1 and energy>0 and .8<external_work/energy<1.2 and abs(mass/job['mass_kg']-1)<1e-5
            results.append(dict(provider='newton_spatial_neo_hookean_v1',specimen_id=job['specimen_id'],elastic_strain_energy_J=energy,
                hold_reaction_N=reaction,external_platen_work_J=external_work,min_volume_ratio=minimum,within_declared_domain=bool(valid),
                dimensions_m=job['dimensions_m'],max_strain=job['max_strain'],trace_artifact=str(case/'spatial-trace.json'),trace_sha256=hashlib.sha256(raw).hexdigest(),
                device='cuda:0',particle_count=hi-lo,tetrahedron_count=tb-ta,
                validity='Synthetic 3D elastic material/contact process; distinct rigid handling proxy. Self-contact disabled. No calibrated real material, fracture or plasticity.',
                **(dict(geometry=job['geometry'],mesh_sha256=meshes[i]['mesh_sha256'],rest_volume_m3=meshes[i]['volume_m3']) if meshes[i]is not None else {})))
        report.update(status='passed' if all(r['within_declared_domain'] for r in results) else 'invalid_numerical_domain',results=results,
            world_count=len(jobs),newton_world_count=model.world_count,world_ids=model.particle_world.numpy().tolist(),
            runtime={k:importlib.metadata.version(k) for k in ('newton','warp-lang')},wall_time_s=time.monotonic()-started)
        save();return results
    except BaseException as exc:report.update(status='failed',error=repr(exc));save();raise

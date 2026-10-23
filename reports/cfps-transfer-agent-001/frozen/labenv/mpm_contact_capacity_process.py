"""Versioned contact-capacity experiment derived from mpm_compression.py.

Experimental process development, not a calibrated material or an integrated
Isaac instrument. Only rigid platens are driven; material particles are never
prescribed or reset during a cycle. Numerical/physical qualification is separate.
"""
from copy import deepcopy
from contextlib import redirect_stdout
import hashlib
import inspect
import io
import json
import math
from pathlib import Path
import re


def validate_job(job):
    fields={'id','dimensions_m','mass_kg','young_pa','poisson','yield_stress_pa','max_strain','particle_pitch_m'}
    if not isinstance(job,dict) or set(job)!=fields:raise ValueError('Explicit MPM specimen, discretization and material contract required')
    if not isinstance(job['id'],str) or not job['id'] or len(job['id'])>80:raise ValueError('Bounded MPM specimen id required')
    def bounded(value,a,b):return type(value)in(int,float) and math.isfinite(value) and a<=value<=b
    if not isinstance(job['dimensions_m'],list) or len(job['dimensions_m'])!=3 or not all(bounded(v,.02,.06) for v in job['dimensions_m']):raise ValueError('MPM specimen dimensions must be 20..60 mm')
    for name,a,b in [('mass_kg',.001,.03),('young_pa',1e4,1e5),('poisson',.1,.4),('yield_stress_pa',100.,1e10),('max_strain',.05,.3),('particle_pitch_m',.001,.005)]:
        if not bounded(job[name],a,b):raise ValueError('MPM parameter outside development domain: '+name)
    pitch=job['particle_pitch_m'];counts=[round(v/pitch) for v in job['dimensions_m']]
    if any(not math.isclose(v/pitch,n,rel_tol=0.,abs_tol=1e-7) or n<4 for v,n in zip(job['dimensions_m'],counts)) or math.prod(counts)>30000:raise ValueError('Exact cubical particle packing with 4+ particles per axis and at most 30,000 particles required')
    return deepcopy(job)


def packing(job):
    job=validate_job(job);h=job['particle_pitch_m'];nx,ny,nz=[round(v/h) for v in job['dimensions_m']]
    points=[[-job['dimensions_m'][0]/2+(i+.5)*h,-job['dimensions_m'][1]/2+(j+.5)*h,(k+.5)*h] for i in range(nx) for j in range(ny) for k in range(nz)]
    return dict(points_m=points,particle_mass_kg=job['mass_kg']/len(points),particle_radius_m=h/2,particle_volume_m3=h**3,counts=[nx,ny,nz],density_kg_m3=job['mass_kg']/math.prod(job['dimensions_m']))


def platen_height(t,height,strain,gap=.004):
    initial=height+gap;loaded=height*(1-strain)
    if t<=.5:return initial
    if t<=1.5:return initial+(loaded-initial)*(t-.5)
    if t<=2.:return loaded
    if t<=3.:return loaded+(initial-loaded)*(t-2.)
    return initial


def cycle_work(frames):
    """Signed platen work from observed reaction and displacement; SI units."""
    loading=0.;returned=0.
    for a,b in zip(frames,frames[1:]):
        values=[a['upper_reaction_N'],b['upper_reaction_N'],a['upper_bottom_z_m'],b['upper_bottom_z_m']]
        if any(not math.isfinite(v) for v in values):raise ValueError('Finite actual force/position samples required')
        # Each reaction is the collider impulse divided by its preceding step
        # duration. The prescribed rigid-platen velocity is constant over that
        # interval, so use its interval mean rather than interpolating it again.
        work=values[1]*(values[2]-values[3])
        if values[3]<values[2]:loading+=work
        elif values[3]>values[2]:returned-=work
    return dict(loading_work_J=loading,returned_work_J=returned,net_platen_work_J=loading-returned,
                scope='Signed measured platen work; numerical damping, gravity, kinetic energy and plasticity are not automatically separated.')


def solver_reports(text):
    """Parse the installed SDK's verbose reports; missing output stays missing."""
    result=[]
    pattern=r'^(.+?) terminated after (\d+) iterations with residuals ([^,]+),\s*(\S+)\s*$'
    for line in text.splitlines():
        match=re.match(pattern,line)
        if not match:continue
        a,b=float(match[3]),float(match[4])
        if not all(math.isfinite(v) and v>=0 for v in (a,b)):raise ValueError('Nonfinite/negative native solver residual')
        result.append(dict(solver=match[1],iterations=int(match[2]),residual_l2=a,residual_linf=b))
    return result


def coordinate_origins(count,layout):
    """Declared coordinate diagnostic; world IDs still provide the isolation."""
    if type(count)is not int or not 1<=count<=4 or layout not in ('translated','coincident'):
        raise ValueError('One to four MPM worlds and explicit coordinate layout required')
    return [[i*.2 if layout=='translated'else 0.,0.,0.]for i in range(count)]


def solve(jobs,output,*,dt=1/240,diagnostics=False,integration_scheme='pic',collider_basis='S2',solver_iterations=1000,coordinate_layout='translated',rheology_solver='gs-batched'):
    if not isinstance(jobs,list) or not 1<=len(jobs)<=4:raise ValueError('One to four independent MPM jobs required')
    jobs=[validate_job(j) for j in jobs]
    declared_origins=coordinate_origins(len(jobs),coordinate_layout)
    if len({j['id'] for j in jobs})!=len(jobs):raise ValueError('Distinct MPM job identities required')
    if dt not in (1/120,1/240,1/480):raise ValueError('Declared MPM timestep required')
    if type(diagnostics)is not bool or integration_scheme not in ('pic','gimp') or collider_basis not in ('pic8','pic27','pic'):raise ValueError('Explicit versioned contact-capacity diagnostic options required')
    if type(solver_iterations)is not int or solver_iterations not in (1000,5000,10000):raise ValueError('Declared MPM solver budget must be 1000, 5000 or 10000 iterations')
    if type(rheology_solver)is not str or rheology_solver not in ('gs-batched','gs','jacobi'):raise ValueError('Explicit supported MPM rheology solver required')
    output=Path(output);output.mkdir(parents=True,exist_ok=False);report=dict(status='initializing',scope=__doc__,inputs=jobs,dt_s=dt,coordinate_layout=coordinate_layout,world_origins_m=declared_origins,integrated_native_instrument=False,empirically_validated=False)
    def save():
        p=output/'process.tmp';p.write_text(json.dumps(report,indent=2,allow_nan=False)+'\n');p.replace(output/'process.json')
    sources=[Path(__file__),Path(__file__).with_name('mpm_compression_kernels.py')]
    report['source_sha256']={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in sources}
    for p in sources:(output/p.name).write_bytes(p.read_bytes())
    save()
    try:
        import numpy as np
        import warp as wp
        import newton
        from newton.solvers import SolverImplicitMPM
        from .mpm_compression_kernels import drive,integrate_material_frames
        wp.init();wp.set_device('cuda:0');newton.use_coord_layout_targets=True
        builder=newton.ModelBuilder();SolverImplicitMPM.register_custom_attributes(builder);builder.gravity=wp.vec3(0.,0.,-9.81)
        particle_ranges=[];upper_ids=[];lower_ids=[];origins=[];packs=[]
        for i,job in enumerate(jobs):
            builder.begin_world();pack=packing(job);packs.append(pack);origin=declared_origins[i];origins.append(origin);start=len(builder.particle_q)
            points=np.asarray(pack['points_m'])+np.asarray(origin)
            builder.add_particles(pos=points.tolist(),vel=np.zeros_like(points).tolist(),mass=[pack['particle_mass_kg']]*len(points),radius=[pack['particle_radius_m']]*len(points))
            particle_ranges.append((start,len(builder.particle_q)))
            cfg=newton.ModelBuilder.ShapeConfig(density=1000.,mu=0.)
            lower=builder.add_body(xform=wp.transform(wp.vec3(*origin)+wp.vec3(0.,0.,-.005),wp.quat_identity()),is_kinematic=True,label=job['id']+'-lower')
            builder.add_shape_box(lower,hx=.06,hy=.06,hz=.005,cfg=cfg);lower_ids.append(lower)
            upper=builder.add_body(xform=wp.transform(wp.vec3(*origin)+wp.vec3(0.,0.,job['dimensions_m'][2]+.009),wp.quat_identity()),is_kinematic=True,label=job['id']+'-upper')
            builder.add_shape_box(upper,hx=.06,hy=.06,hz=.005,cfg=cfg);upper_ids.append(upper);builder.end_world()
        model=builder.finalize(device='cuda:0')
        for field,values in dict(young_modulus=[j['young_pa'] for j in jobs],poisson_ratio=[j['poisson'] for j in jobs],yield_stress=[j['yield_stress_pa'] for j in jobs],
                                 yield_pressure=[1e10]*len(jobs),tensile_yield_ratio=[1.]*len(jobs),friction=[0.]*len(jobs),hardening=[0.]*len(jobs),dilatancy=[0.]*len(jobs),viscosity=[0.]*len(jobs),damping=[0.]*len(jobs)).items():
            array=np.empty(model.particle_count,dtype=np.float32)
            for value,(lo,hi) in zip(values,particle_ranges):array[lo:hi]=value
            getattr(model.mpm,field).assign(array)
        cfg=SolverImplicitMPM.Config(voxel_size=2*min(j['particle_pitch_m'] for j in jobs),grid_type='fixed',grid_padding=3,separate_worlds=True,max_iterations=solver_iterations,tolerance=1e-7,solver=rheology_solver,air_drag=1.,warmstart_mode='particles',velocity_basis='B2',strain_basis='P1d',integration_scheme=integration_scheme,collider_basis=collider_basis)
        solver=SolverImplicitMPM(model,config=cfg,enable_timers=False,verbose=diagnostics)
        if tuple(solver.solver)!=(rheology_solver,):raise ValueError('Resolved SDK rheology solver differs from the explicit selection')
        state=model.state();other=model.state()
        material_frames=wp.full(model.particle_count,wp.mat33(1.,0.,0.,0.,1.,0.,0.,0.,1.),dtype=wp.mat33,device='cuda:0');other_frames=wp.empty_like(material_frames)
        sdk=Path(inspect.getfile(SolverImplicitMPM));sdk_folder=output/'mpm-sdk-sources';sdk_folder.mkdir()
        names=['solver_implicit_mpm.py','implicit_mpm_model.py','implicit_mpm_solver_kernels.py','rheology_solver_kernels.py']
        report['sdk_sources']={}
        for name in names:
            p=sdk.parent/name;raw=p.read_bytes();(sdk_folder/name).write_bytes(raw);report['sdk_sources'][name]=dict(path=str(p),sha256=hashlib.sha256(raw).hexdigest())
        if diagnostics:
            p=sdk.parent/'solve_rheology.py';raw=p.read_bytes();(sdk_folder/p.name).write_bytes(raw)
            report['sdk_diagnostic_sources']={p.name:dict(path=str(p),sha256=hashlib.sha256(raw).hexdigest())}
        report.update(diagnostics_enabled=diagnostics,solver_diagnostics=[],diagnostics_scope='Unmodified SDK verbose iteration/residual reports, largest batch residuals; no inferred convergence or numerical qualification.')
        report.update(status='running',solver='Newton SolverImplicitMPM',world_count=model.world_count,particle_count=model.particle_count,
                      resolved_rheology_solvers=list(solver.solver),
                      particle_ranges=particle_ranges,upper_body_ids=upper_ids,lower_body_ids=lower_ids,
                      model_particle_world=model.particle_world.numpy().tolist(),model_body_world=model.body_world.numpy().tolist(),
                      config=dict(voxel_size_m=cfg.voxel_size,separate_worlds=cfg.separate_worlds,grid_type=cfg.grid_type,grid_padding=cfg.grid_padding,max_iterations=cfg.max_iterations,tolerance=cfg.tolerance,solver=cfg.solver,gravity_m_s2=[0.,0.,-9.81],velocity_basis=cfg.velocity_basis,strain_basis=cfg.strain_basis,air_drag=cfg.air_drag,warmstart_mode=cfg.warmstart_mode,integration_scheme=cfg.integration_scheme,collider_basis=cfg.collider_basis),
                      source_documentation='https://newton-physics.github.io/newton/latest/api/_generated/newton.solvers.SolverImplicitMPM.html',
                      particle_mass_kg=model.particle_mass.numpy().tolist(),particle_radius_m=model.particle_radius.numpy().tolist(),
                      actual_material_readbacks={name:getattr(model.mpm,name).numpy().tolist() for name in ('young_modulus','poisson_ratio','yield_stress','yield_pressure','tensile_yield_ratio','friction','damping')},
                      parcel_frame_source='Unclamped first-order integration of actual MPM material-point velocity gradients. Used only for parcel extent/visualization; does not prescribe particles or change constitutive state. SDK render-frame clamping is not used for measurements.');save()
        ids=wp.array(upper_ids,dtype=int,device='cuda:0');origin_array=wp.array(origins,dtype=wp.vec3,device='cuda:0')
        heights=wp.array([j['dimensions_m'][2] for j in jobs],dtype=float,device='cuda:0');strains=wp.array([j['max_strain'] for j in jobs],dtype=float,device='cuda:0')
        frames=[[] for _ in jobs];snapshots=[[] for _ in jobs];steps=round(4./dt);snapshot_steps={round(t/dt) for t in (0.,.5,1.,1.5,2.,2.5,3.,4.)}
        for step in range(steps+1):
            t=step*dt
            for target in (state,other):wp.launch(drive,dim=len(jobs),inputs=[t,dt,ids,origin_array,heights,strains],outputs=[target.body_q,target.body_qd],device='cuda:0')
            if step:
                impulses,positions,colliders=solver.collect_collider_impulses(state);impulse=impulses.numpy();collider=colliders.numpy();body_index=solver.collider_body_index.numpy()
                reactions=np.zeros((model.body_count,3));valid=(collider>=0)&(collider<len(body_index))
                body=body_index[collider[valid]]
                if np.any(body<0) or np.any(body>=model.body_count):raise ValueError('Unexpected unbound MPM instrument collider')
                np.add.at(reactions,body,impulse[valid]/dt)
            else:reactions=np.zeros((model.body_count,3))
            points=state.particle_q.numpy();velocities=state.particle_qd.numpy();stress=state.mpm.particle_stress.numpy();elastic=state.mpm.particle_elastic_strain.numpy();deformation=material_frames.numpy();body_poses=state.body_q.numpy()
            if body_poses.shape!=(model.body_count,7):raise ValueError('Explicit native rigid-body xyzw pose readback required')
            arrays=dict(positions=points,velocities=velocities,cauchy_stress=stress,elastic_strain=elastic,reactions=reactions,parcel_frames=deformation,body_poses=body_poses)
            invalid={name:int(np.count_nonzero(~np.isfinite(value))) for name,value in arrays.items() if not np.isfinite(value).all()}
            if invalid:
                snapshot=output/'failed-state.npz';np.savez_compressed(snapshot,**arrays)
                report.update(failed_state_step=step,nonfinite_components=invalid,failure_snapshot=dict(path=snapshot.name,sha256=hashlib.sha256(snapshot.read_bytes()).hexdigest()))
                raise ValueError('Nonfinite MPM state or force; no result accepted')
            if np.any(np.linalg.det(deformation)<=0):raise ValueError('Inverted MPM material parcel; no result accepted')
            for i,(job,(lo,hi),pack) in enumerate(zip(jobs,particle_ranges,packs)):
                local=points[lo:hi]-np.asarray(origins[i]);h=pack['particle_radius_m'];support_z=h*np.abs(deformation[lo:hi,2,:]).sum(axis=1)
                height=float(np.max(local[:,2]+support_z)-np.min(local[:,2]-support_z))
                actual_z=float(body_poses[upper_ids[i],2]-origins[i][2]-.005);command_z=platen_height(t,job['dimensions_m'][2],job['max_strain'])
                if not math.isclose(actual_z,command_z,rel_tol=0.,abs_tol=1e-7):raise ValueError('Native platen readback differs from the recorded kinematic command')
                frames[i].append(dict(time_s=t,upper_bottom_z_m=actual_z,commanded_upper_bottom_z_m=command_z,platen_readback_error_m=actual_z-command_z,upper_reaction_N=float(reactions[upper_ids[i],2]),lower_reaction_N=float(reactions[lower_ids[i],2]),
                    material_height_m=height,height_representation='Bounding extent of transformed material parcels; not a reconstructed free-surface mesh',minimum_particle_surface_z_m=float(np.min(local[:,2]-support_z)),kinetic_energy_J=float(.5*pack['particle_mass_kg']*np.sum(velocities[lo:hi]**2)),maximum_speed_m_s=float(np.linalg.norm(velocities[lo:hi],axis=1).max())))
                if step in snapshot_steps:
                    name=f'world-{i}-step-{step}.json';record=dict(world=i,step=step,time_s=t,positions_m=local.tolist(),cauchy_stress_Pa=stress[lo:hi].tolist(),elastic_strain=elastic[lo:hi].tolist(),deformation_gradient=deformation[lo:hi].tolist(),upper_body_pose_m_xyzw=body_poses[upper_ids[i]].tolist(),upper_bottom_z_m=frames[i][-1]['upper_bottom_z_m'])
                    (output/name).write_text(json.dumps(record,separators=(',',':'),allow_nan=False)+'\n');snapshots[i].append(dict(path=name,sha256=hashlib.sha256((output/name).read_bytes()).hexdigest(),step=step,time_s=t))
            if step==steps:break
            state.clear_forces()
            if diagnostics:
                stream=io.StringIO()
                with redirect_stdout(stream):solver.step(state,other,None,None,dt)
                text=stream.getvalue();row=dict(step=step,time_s=t,end_time_s=t+dt,raw_sdk_output=text,reports=solver_reports(text))
                report['solver_diagnostics'].append(row)
                with (output/'solver-diagnostics.jsonl').open('a') as log:log.write(json.dumps(row,allow_nan=False)+'\n')
            else:solver.step(state,other,None,None,dt)
            wp.launch(integrate_material_frames,dim=model.particle_count,inputs=[dt,other.mpm.particle_qd_grad,material_frames],outputs=[other_frames],device='cuda:0')
            state,other=other,state;material_frames,other_frames=other_frames,material_frames
            if step%120==0:report['steps']=step;save();print('MPM',step,'/',steps,flush=True)
        report['worlds']=[]
        for i,(job,rows) in enumerate(zip(jobs,frames)):
            before=rows[round(.5/dt)]['material_height_m'];after=rows[-1]['material_height_m']
            report['worlds'].append(dict(world=i,job=job,frames=rows,snapshots=snapshots[i],work=cycle_work(rows),residual_height_strain=(before-after)/before,
                                        maximum_compressive_reaction_N=max(r['upper_reaction_N'] for r in rows),minimum_surface_z_m=min(r['minimum_particle_surface_z_m'] for r in rows)))
        report.update(status='executed_unqualified',steps=steps);save();return report
    except BaseException as exc:
        report.update(status='failed',error=repr(exc));save();raise

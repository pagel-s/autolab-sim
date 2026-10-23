"""Versioned CPU reconstruction of native MPM contact-basis participation.

Uses saved physical particle/body snapshots with the installed Newton/Warp grid,
world-aware quadrature, basis restriction and collider rasterizer. It runs no
material integration and establishes neither force loss nor a numerical fix.
"""
import hashlib
import inspect
import json
from pathlib import Path

import numpy as np


def summarize_arrays(offsets,indices,represented,particle_world,raster_particle_ids,raster_ids,raster_distances):
    """Independent integer/identity accounting for captured native arrays."""
    offsets=np.asarray(offsets);indices=np.asarray(indices);represented=np.asarray(represented)
    worlds=np.asarray(particle_world);raster_particles=np.asarray(raster_particle_ids)
    ids=np.asarray(raster_ids);distances=np.asarray(raster_distances,dtype=float)
    if(offsets.ndim!=1 or indices.ndim!=1 or represented.ndim!=1 or worlds.ndim!=1
       or len(offsets)<2 or offsets[0]!=0 or offsets[-1]!=len(indices)or(np.diff(offsets)<0).any()
       or len(indices)!=len(worlds)or sorted(indices.tolist())!=list(range(len(worlds)))
       or len(set(represented.tolist()))!=len(represented)or not set(represented.tolist())<=set(indices.tolist())
       or len(raster_particles)!=len(ids)or len(ids)!=len(distances)or not np.isfinite(distances).all()
       or len(set(raster_particles.tolist()))!=len(raster_particles)or set(raster_particles.tolist())!=set(represented.tolist())):
        raise ValueError('Complete disjoint native quadrature/restriction/raster identities required')
    omitted=sorted(set(indices.tolist())-set(represented.tolist()));counts=np.diff(offsets)
    return dict(particle_count=len(worlds),actual_quadrature_max_points_per_cell=int(counts.max(initial=0)),
                native_restricted_particles=len(represented),omitted_particle_ids=omitted,
                cells_exceeding_eight=int((counts>8).sum()),
                raster_candidates=int((ids>=0).sum()),raster_nonpositive_distance_candidates=int(((ids>=0)&(distances<=0)).sum()),
                worlds=[dict(world=int(w),particles=int((worlds==w).sum()),represented=int(np.isin(represented,np.flatnonzero(worlds==w)).sum()),
                             omitted=int(np.isin(omitted,np.flatnonzero(worlds==w)).sum()))for w in sorted(set(worlds.tolist()))])


def native_sample(solver,state,positions,body_poses):
    """Inspect the actual SDK assembly; no solve/step or force inference."""
    import warp as wp
    state.particle_q.assign(np.asarray(positions,dtype=np.float32));state.body_q.assign(np.asarray(body_poses,dtype=np.float32));state.body_qd.zero_()
    pic=solver._particles_to_cells(state.particle_q)
    solver._rebuild_scratchpad(pic)
    solver._require_collision_space_fields(solver._scratchpad,solver._last_step_data)
    solver._require_velocity_space_fields(solver._scratchpad,solver._mpm_model.has_compliant_particles)
    scratch=solver._scratchpad
    solver._rasterize_colliders(state,1/240,solver._last_step_data,scratch,solver._mpm_model.voxel_size**-3)
    restriction=scratch.collider_fraction_test.space_restriction
    count=restriction.node_count_sync();partition_ids=restriction.node_partition_indices().numpy()[:count]
    space_nodes=restriction.space_partition.space_node_indices().numpy()[partition_ids]
    point_ids=pic.cell_particle_indices.numpy()
    represented=point_ids[space_nodes]
    collider_ids=scratch.collider_ids.numpy()[partition_ids]
    distances=scratch.collider_distance_field.dof_values.numpy()[partition_ids]
    raw=dict(offsets=pic.cell_particle_offsets.numpy().tolist(),quadrature_particle_ids=point_ids.tolist(),
             native_restriction_partition_indices=partition_ids.tolist(),native_restriction_space_indices=space_nodes.tolist(),
             represented_particle_ids=represented.tolist(),native_raster_particle_ids=represented.tolist(),
             native_raster_collider_ids=collider_ids.tolist(),native_raster_distance_m=distances.tolist(),
             native_topology_capacity=scratch._collision_space.topology.MAX_NODES_PER_ELEMENT,
             native_colliding_environment_offsets=None if scratch.collider_environment_offsets is None else scratch.collider_environment_offsets.numpy().tolist(),
             native_body_world=solver.model.body_world.numpy().tolist(),native_collider_body_index=solver.collider_body_index.numpy().tolist(),
             particle_world=solver.model.particle_world.numpy().tolist(),native_grid_bounds_lo=list(scratch.grid.bounds_lo),
             native_grid_bounds_hi=list(scratch.grid.bounds_hi),native_grid_resolution=list(scratch.grid.res))
    raw['summary']=summarize_arrays(raw['offsets'],raw['quadrature_particle_ids'],raw['represented_particle_ids'],raw['particle_world'],
        raw['native_raster_particle_ids'],raw['native_raster_collider_ids'],raw['native_raster_distance_m'])
    return raw


def reconstruct(process,case_path,output,*,snapshots=(0,120,240,360,480,600,720,960),bases=('pic8','pic27','pic')):
    """Construct CPU worlds with the original initial fixed-grid geometry."""
    import warp as wp
    import newton
    from newton.solvers import SolverImplicitMPM
    case_path=Path(case_path);output=Path(output);output.mkdir(parents=True,exist_ok=False)
    if(process.get('status')!='executed_unqualified'or process['config']['grid_type']!='fixed'
       or process['config']['integration_scheme']!='pic'or process['world_count']!=3):raise ValueError('Declared completed three-world fixed PIC source required')
    world_count=process['world_count'];origins=np.asarray(process['world_origins_m']);initial=[]
    evidence={};source_inputs={}
    def read_snapshot(world,step):
        snap=next(s for s in process['worlds'][world]['snapshots']if s['step']==step);path=case_path/snap['path'];raw=path.read_bytes()
        if hashlib.sha256(raw).hexdigest()!=snap['sha256']:raise ValueError('Physical source snapshot changed')
        source_inputs[str(path)]=hashlib.sha256(raw).hexdigest();return json.loads(raw)
    for world in range(world_count):initial.extend((np.asarray(read_snapshot(world,0)['positions_m'])+origins[world]).tolist())
    initial=np.asarray(initial,dtype=np.float32)
    for basis in bases:
        if basis not in ('pic8','pic27','pic'):raise ValueError('Declared contact-capacity basis required')
        builder=newton.ModelBuilder();SolverImplicitMPM.register_custom_attributes(builder);lower=[];upper=[]
        for world,job in enumerate(process['inputs']):
            builder.begin_world();lo,hi=process['particle_ranges'][world];points=initial[lo:hi]
            builder.add_particles(pos=points.tolist(),vel=np.zeros_like(points).tolist(),mass=process['particle_mass_kg'][lo:hi],radius=process['particle_radius_m'][lo:hi])
            cfg=newton.ModelBuilder.ShapeConfig(density=1000.,mu=0.);origin=wp.vec3(*origins[world])
            body=builder.add_body(xform=wp.transform(origin+wp.vec3(0.,0.,-.005),wp.quat_identity()),is_kinematic=True);lower.append(body);builder.add_shape_box(body,hx=.06,hy=.06,hz=.005,cfg=cfg)
            body=builder.add_body(xform=wp.transform(origin+wp.vec3(0.,0.,job['dimensions_m'][2]+.009),wp.quat_identity()),is_kinematic=True);upper.append(body);builder.add_shape_box(body,hx=.06,hy=.06,hz=.005,cfg=cfg);builder.end_world()
        model=builder.finalize(device='cpu');state=model.state();c=process['config']
        config=SolverImplicitMPM.Config(voxel_size=c['voxel_size_m'],grid_type='fixed',grid_padding=c['grid_padding'],separate_worlds=True,
            max_iterations=c['max_iterations'],tolerance=c['tolerance'],solver=c['solver'],air_drag=c['air_drag'],warmstart_mode=c['warmstart_mode'],
            velocity_basis=c['velocity_basis'],strain_basis=c['strain_basis'],integration_scheme='pic',collider_basis=basis)
        solver=SolverImplicitMPM(model,config=config,enable_timers=False,verbose=False)
        for step in snapshots:
            points=[];poses=model.body_q.numpy()
            for world in range(world_count):
                snap=read_snapshot(world,step);points.extend((np.asarray(snap['positions_m'])+origins[world]).tolist());poses[upper[world]]=snap['upper_body_pose_m_xyzw']
            result=native_sample(solver,state,points,poses);path=output/f'{basis}-step-{step}.json';path.write_text(json.dumps(result,separators=(',',':'),allow_nan=False)+'\n')
            evidence[f'{basis}-step-{step}']=dict(path=path.name,sha256=hashlib.sha256(path.read_bytes()).hexdigest(),summary=result['summary'],native_topology_capacity=result['native_topology_capacity'])
        del solver,state,model
    return dict(schema_version='native-mpm-contact-capacity-1',compute_device='cpu',status='native_assembly_captured',
                material_integration_executed=False,force_loss_demonstrated=False,numerically_qualified=False,empirically_validated=False,
                inputs=source_inputs,records=evidence,scope=__doc__)


def assess(folder):
    """Independently reconstruct capacity/participation from saved integer arrays."""
    folder=Path(folder);report=json.loads((folder/'capacity.json').read_text());checks=[];details=[]
    def check(name,passed):checks.append(dict(name=name,passed=bool(passed)))
    check('cpu_assembly_without_physics_or_empirical_upgrade',report['compute_device']=='cpu'and report['material_integration_executed']is False
          and report['force_loss_demonstrated']is False and report['numerically_qualified']is False and report['empirically_validated']is False)
    rows={}
    for key,record in report['records'].items():
        raw=(folder/record['path']).read_bytes();check(key+'_actual_saved_bytes',hashlib.sha256(raw).hexdigest()==record['sha256']);r=json.loads(raw);rows[key]=r
        reconstructed=summarize_arrays(r['offsets'],r['quadrature_particle_ids'],r['represented_particle_ids'],r['particle_world'],r['native_raster_particle_ids'],r['native_raster_collider_ids'],r['native_raster_distance_m'])
        check(key+'_integer_identity_accounting',reconstructed==r['summary']==record['summary'])
        cap=r['native_topology_capacity'];counts=np.diff(r['offsets']);expected=[]
        for lo,hi in zip(r['offsets'],r['offsets'][1:]):expected.extend(r['quadrature_particle_ids'][lo:min(hi,lo+cap)])
        check(key+'_native_restriction_matches_actual_topology_cap',sorted(expected)==sorted(r['represented_particle_ids']))
        check(key+'_all_native_raster_candidates_belong_to_own_world',all(cid<0 or r['native_body_world'][r['native_collider_body_index'][cid]]==r['particle_world'][pid]
              for pid,cid in zip(r['native_raster_particle_ids'],r['native_raster_collider_ids'])))
    steps=sorted({key.split('-step-')[1]for key in rows})
    for step in steps:
        reference=rows['pic-step-'+step];all_ids=set(reference['represented_particle_ids']);by_particle={pid:(cid,d)for pid,cid,d in zip(reference['native_raster_particle_ids'],reference['native_raster_collider_ids'],reference['native_raster_distance_m'])}
        check('step-'+step+'_uncapped_all_particles_represented',len(all_ids)==len(reference['particle_world']))
        for basis in ('pic8','pic27'):
            r=rows[basis+'-step-'+step];omitted=sorted(all_ids-set(r['represented_particle_ids']))
            # Candidate and sign are the uncapped native rasterizer's geometry,
            # not a claim that omitted particles carried nonzero solver impulse.
            details.append(dict(step=int(step),basis=basis,omitted_particles=len(omitted),
                omitted_native_raster_candidates=sum(by_particle[p][0]>=0 for p in omitted),
                omitted_nonpositive_distance_candidates=sum(by_particle[p][0]>=0 and by_particle[p][1]<=0 for p in omitted)))
    passed=bool(checks)and all(c['passed']for c in checks)
    return dict(schema_version='native-mpm-contact-capacity-audit-1',status='assembly_evidence_verified'if passed else'not_qualified',
        assembly_integrity_passed=passed,capacity_truncation_observed=passed and any(d['omitted_particles']for d in details if d['basis']=='pic8'),
        omitted_contact_candidates_observed=passed and any(d['omitted_native_raster_candidates']for d in details if d['basis']=='pic8'),
        force_loss_demonstrated=False,numerical_fix_qualified=False,empirically_validated=False,checks=checks,comparisons=details)

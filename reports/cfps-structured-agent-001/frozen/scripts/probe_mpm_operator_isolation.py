"""Inspect MPM geometry/partition/collider and matrix ownership before solving.

Manufactured contact lookups use overlapping kinematic platens and per-world
friction markers. No particles are advanced and no cyclic response is qualified.
CPU default hides CUDA before importing the runtime; GPU mode takes the ordinary
lease and can wait for an exact owned predecessor. Existing GPU jobs are unchanged.
"""
import argparse
from datetime import datetime,timezone
import hashlib
import importlib
import inspect
import json
import os
from pathlib import Path
import sys
import traceback

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from labenv.mpm_compression import packing,validate_job
from labenv.gpu_lease import GpuLease
from labenv.owned_command import watch_parent
from labenv.owned_job_dependency import wait_for_owner
from labenv.mpm_operator_audit import ANNOTATION,LABEL_ATOL,RUNTIME_NAMES


def assemble(jobs,out,device):
    import numpy as np
    import warp as wp
    import warp.fem as fem
    import newton
    from newton.solvers import SolverImplicitMPM
    from labenv.mpm_operator_kernels import geometry_environment,geometry_unit
    wp.config.kernel_cache_dir=str(out/'kernel-cache');wp.init();wp.set_device(device)
    runtime={};runtime_paths={}
    for name in sorted(RUNTIME_NAMES):
        module=importlib.import_module(name[:-3].replace('/','.'))
        path=Path(inspect.getfile(module)).resolve();raw=path.read_bytes()
        dest=out/'runtime-sources'/name;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(raw)
        runtime[name]=hashlib.sha256(raw).hexdigest();runtime_paths[name]=path
    builder=newton.ModelBuilder();SolverImplicitMPM.register_custom_attributes(builder);builder.gravity=wp.vec3(0.,0.,-9.81)
    markers=[.11+.11*i for i in range(len(jobs))];ranges=[]
    for i,job in enumerate(jobs):
        builder.begin_world();pack=packing(job);lo=len(builder.particle_q);points=pack['points_m']
        builder.add_particles(pos=points,vel=np.zeros_like(points).tolist(),mass=[pack['particle_mass_kg']]*len(points),radius=[pack['particle_radius_m']]*len(points))
        ranges.append((lo,len(builder.particle_q)));shape=newton.ModelBuilder.ShapeConfig(density=1000.,mu=markers[i])
        for tag,z in [('lower',-.0035),('upper',job['dimensions_m'][2]+.0035)]:
            body=builder.add_body(xform=wp.transform(wp.vec3(0.,0.,z),wp.quat_identity()),is_kinematic=True,label=job['id']+'-'+tag)
            builder.add_shape_box(body,hx=.06,hy=.06,hz=.005,cfg=shape)
        builder.end_world()
    model=builder.finalize(device=device)
    for field,default in [('young_modulus',None),('poisson_ratio',None),('yield_stress',None),('yield_pressure',1e10),('tensile_yield_ratio',1.),('friction',0.),('hardening',0.),('dilatancy',0.),('viscosity',0.),('damping',0.)]:
        data=np.empty(model.particle_count,dtype=np.float32)
        key={'young_modulus':'young_pa','poisson_ratio':'poisson','yield_stress':'yield_stress_pa'}.get(field)
        for job,(lo,hi)in zip(jobs,ranges):data[lo:hi]=job[key]if key else default
        getattr(model.mpm,field).assign(data)
    cfg=SolverImplicitMPM.Config(voxel_size=2*min(j['particle_pitch_m']for j in jobs),grid_type='fixed',grid_padding=3,separate_worlds=True,
        max_iterations=1000,tolerance=1e-7,solver='gs-batched',air_drag=1.,warmstart_mode='particles',velocity_basis='B2',strain_basis='P1d',integration_scheme='pic',collider_basis='pic8')
    solver=SolverImplicitMPM(model,config=cfg,enable_timers=False,verbose=False);state=model.state();dt=1/240
    pic=solver._particles_to_cells(state.particle_q);solver._rebuild_scratchpad(pic);scratch=solver._scratchpad;last=solver._last_step_data
    solver._require_collision_space_fields(scratch,last);solver._require_velocity_space_fields(scratch,solver._mpm_model.has_compliant_particles);solver._require_strain_space_fields(scratch,last)
    arrays={};metadata={}
    for name,basis,restriction in [('velocity',scratch._velocity_basis,scratch._vel_space_restriction),('strain',scratch._strain_basis,scratch._strain_space_restriction),('collider',scratch._collision_basis,scratch._collision_space_restriction)]:
        space=fem.make_collocated_function_space(basis,dtype=float);field=space.make_field(space_partition=restriction.space_partition);field.dof_values.fill_(-1.)
        fem.interpolate(geometry_environment,dest=field,at=restriction,reduction='first',temporary_store=solver.temporary_store)
        arrays[name+'_geometry_environment']=field.dof_values.numpy().copy()
        unit=space.make_field(space_partition=restriction.space_partition);unit.dof_values.fill_(0.)
        fem.interpolate(geometry_unit,dest=unit,at=restriction,reduction='first',temporary_store=solver.temporary_store)
        arrays[name+'_geometry_unit']=unit.dof_values.numpy().copy()
        offsets=getattr(scratch,name+'_environment_offsets');arrays[name+'_environment_offsets']=offsets.numpy().copy()
        metadata[name]=dict(node_count=len(arrays[name+'_geometry_environment']))
    inv_volume=1/cfg.voxel_size**3
    solver._rasterize_colliders(state,dt,last,scratch,inv_volume)
    solver._compute_unconstrained_velocity(state,dt,pic,scratch,inv_volume)
    solver._build_elasticity_system(state,dt,pic,scratch,inv_volume)
    solver._build_plasticity_system(state,dt,pic,scratch,inv_volume)
    matrices={}
    for name,matrix in [('strain',scratch.strain_matrix),('compliance',scratch.compliance_matrix),('collider',scratch.collider_matrix)]:
        offsets=matrix.offsets.numpy()[:matrix.nrow+1].copy();count=int(offsets[-1]);arrays[name+'_offsets']=offsets
        arrays[name+'_columns']=matrix.columns.numpy()[:count].copy();arrays[name+'_values']=matrix.values.numpy()[:count].copy()
        counts=matrix.row_counts
        if counts is not None:arrays[name+'_row_counts']=counts.numpy()[:matrix.nrow].copy()
        matrices[name]=dict(nrow=int(matrix.nrow),ncol=int(matrix.ncol),block_shape=list(matrix.block_shape),
            storage_blocks=count,compact=counts is None)
    collider=solver._mpm_model.collider
    for name,value in [('collider_ids',scratch.collider_ids),('collider_friction',scratch.collider_friction),('native_collider_world',collider.collider_world),('native_collider_body',collider.collider_body_index),('native_body_world',model.body_world),('native_particle_world',model.particle_world),('native_shape_world',model.shape_world)]:arrays[name]=value.numpy().copy()
    np.savez_compressed(out/'operator-arrays.npz',**arrays)
    if any(hashlib.sha256(path.read_bytes()).hexdigest()!=runtime[name]for name,path in runtime_paths.items()):
        raise RuntimeError('Executed SDK sources changed during operator assembly')
    return dict(device=str(model.device),world_count=int(model.world_count),particle_count=int(model.particle_count),spaces=metadata,matrices=matrices,
        friction_markers=markers,dt_s=dt,voxel_size_m=cfg.voxel_size,velocity_basis=cfg.velocity_basis,strain_basis=cfg.strain_basis,collider_basis=cfg.collider_basis,
        runtime_source_sha256=runtime,runtime_sources_unchanged_during_assembly=True,
        arrays_sha256=hashlib.sha256((out/'operator-arrays.npz').read_bytes()).hexdigest())


def main():
    watch_parent();p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',type=Path,required=True);p.add_argument('--device',choices=('cpu','cuda:0'),default='cpu')
    p.add_argument('--after-owner-record',type=Path);a=p.parse_args()
    if a.device=='cpu':os.environ['CUDA_VISIBLE_DEVICES']=''
    base=ROOT/'reports/mpm-rheology-isolation-001/base-inputs.json';jobs=json.loads(base.read_text());jobs=[validate_job(j)for j in jobs]
    out=a.output.resolve();out.mkdir(parents=True,exist_ok=False);(out/'inputs.json').write_bytes(base.read_bytes())
    sources=[Path(__file__),*(ROOT/'labenv'/n for n in ('mpm_operator_kernels.py','mpm_operator_audit.py','mpm_compression.py','gpu_lease.py','owned_job_dependency.py','owned_command.py'))]
    source_hashes={}
    for path in sources:
        name=str(path.relative_to(ROOT));dest=out/'sources'/name;dest.parent.mkdir(parents=True,exist_ok=True);raw=path.read_bytes();dest.write_bytes(raw);source_hashes[name]=hashlib.sha256(raw).hexdigest()
    q=dict(status='frozen',schema='mpm_operator_isolation_v2',annotation=ANNOTATION,label_absolute_tolerance=LABEL_ATOL,
        scope=__doc__,started_utc=datetime.now(timezone.utc).isoformat(),source_sha256=source_hashes,input_sha256=hashlib.sha256(base.read_bytes()).hexdigest(),
        requested_device=a.device,solver_iterations_executed=0,particle_advection_executed=False,numerically_qualified=False,integrated_native_instrument=False,empirically_validated=False,root_cause_established=False,
        manufactured_setup='Original particle packing, coincident worlds, 1.5 mm platen overlap and per-world friction markers. Snapshot stops after operator assembly; it is not a physical cycle.')
    def save():
        path=out/'operator.tmp';path.write_text(json.dumps(q,indent=2,allow_nan=False)+'\n');path.replace(out/'operator.json')
    def guard():
        if any(hashlib.sha256((ROOT/name).read_bytes()).hexdigest()!=sha for name,sha in source_hashes.items()):raise RuntimeError('Operator probe sources changed')
        if base.read_bytes()!=(out/'inputs.json').read_bytes():raise RuntimeError('Frozen operator inputs changed')
    save();lease=None
    try:
        if a.after_owner_record:
            q['status']='waiting_for_dependency';save()
            def observe(value):q['dependency']=value;save()
            wait_for_owner(a.after_owner_record,on_observation=observe)
        guard()
        if a.device!='cpu':lease=GpuLease.from_environment(ROOT/'reports/.lab-gpu-owner.lock');lease.acquire();q['gpu_lease']=lease.metadata()
        q['status']='assembling';save();q.update(assemble(jobs,out,a.device));guard();q['status']='assembled_operator_snapshot'
    except BaseException as exc:q.update(status='failed',error=repr(exc),traceback=traceback.format_exc());raise
    finally:
        q['finished_utc']=datetime.now(timezone.utc).isoformat();save()
        if lease is not None:lease.close()
    from labenv.mpm_operator_audit import audit_run
    report=audit_run(out);(out/'independent-assessment.json').write_text(json.dumps(report,indent=2,allow_nan=False)+'\n');print('MPM OPERATOR SNAPSHOT',report['status'],report['error'],flush=True)
    return 0 if report['status']=='operator_checks_passed'else 1


if __name__=='__main__':raise SystemExit(main())

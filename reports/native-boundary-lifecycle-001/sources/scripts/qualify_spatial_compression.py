"""Actual GPU 3D tetrahedral compression between rigid contacting platens.

Development qualification of a synthetic elastic material. All nodal coordinates
come from Newton VBD; only the instrument platen is position controlled. Contact
reaction uses the pinned solver's contact-force harvesting kernel. This process
job is not yet connected to room-scale specimen delivery, and does not simulate
fracture, plasticity, printing or a measured real material.
"""
import argparse
import hashlib
import importlib.metadata
import json
from pathlib import Path
import signal
import sys
import time
import traceback

ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT))
from labenv.gpu_lease import GpuLease, watch_owning_parent
from labenv.spatial_fem import elastic_evidence, lame_parameters, boundary_triangles


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--young-pa', type=float, default=50000.)
    parser.add_argument('--cells', type=int, default=5)
    parser.add_argument('--substeps', type=int, default=8)
    args = parser.parse_args()
    if not 3 <= args.cells <= 12 or args.substeps not in (8, 16): parser.error('Use 3..12 cells and 8 or 16 substeps')
    lame_parameters(args.young_pa, .3)
    out = args.output.resolve(); out.mkdir(parents=True, exist_ok=False)
    sources = [Path(__file__), ROOT/'labenv/spatial_fem.py', ROOT/'labenv/spatial_platen.py']
    for path in sources: (out/path.name).write_bytes(path.read_bytes())
    report = dict(status='waiting_for_gpu_lease', scope=__doc__, checks=[],
                  source_sha256={str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in sources})
    def save():
        tmp=out/'qualification.tmp'; tmp.write_text(json.dumps(report,indent=2)+'\n'); tmp.replace(out/'qualification.json')
    def interrupted(*_): raise KeyboardInterrupt('Owned spatial compression interrupted')
    signal.signal(signal.SIGINT,interrupted); signal.signal(signal.SIGTERM,interrupted); watch_owning_parent()
    lease=GpuLease.from_environment(ROOT/'reports/.lab-gpu-owner.lock')
    try:
        save(); lease.acquire(); report.update(status='initializing',gpu_lease=lease.metadata()); save()
        import numpy as np
        import warp as wp
        import newton
        from newton.solvers import SolverVBD
        from newton._src.solvers.vbd.vbd_coupling_kernels import _harvest_vbd_body_particle_contact_forces_on_proxy_bodies_kernel as harvest
        import newton._src.solvers.vbd.solver_vbd as solver_source
        import newton._src.solvers.vbd.vbd_coupling_kernels as contact_source
        import newton._src.solvers.vbd.particle_vbd_kernels as material_source
        wp.init(); wp.set_device('cuda:0')
        report['runtime']={name:importlib.metadata.version(name) for name in ('newton','warp-lang')}
        report['runtime_source_sha256']={str(Path(module.__file__).name):hashlib.sha256(Path(module.__file__).read_bytes()).hexdigest() for module in (solver_source,contact_source,material_source)}
        newton.use_coord_layout_targets=True
        builder=newton.ModelBuilder(); builder.gravity=wp.vec3(0.,0.,0.)
        radius=.0003; size=.04; gap=.003; thickness=.006
        builder.default_particle_radius=radius
        mu,lam=lame_parameters(args.young_pa,.3)
        builder.add_soft_grid(pos=wp.vec3(-size/2,-size/2,radius),rot=wp.quat_identity(),vel=wp.vec3(0,0,0),
            dim_x=args.cells,dim_y=args.cells,dim_z=args.cells,cell_x=size/args.cells,cell_y=size/args.cells,cell_z=size/args.cells,
            density=250.,k_mu=mu,k_lambda=lam,k_damp=.2,particle_radius=radius)
        cfg=newton.ModelBuilder.ShapeConfig(density=1000.,ke=1e6,kd=.001,kf=100.,mu=.05)
        lower=builder.add_body(xform=wp.transform(wp.vec3(0,0,-thickness/2),wp.quat_identity()),is_kinematic=True,label='lower_platen')
        builder.add_shape_box(lower,hx=.035,hy=.035,hz=thickness/2,cfg=cfg)
        upper=builder.add_body(xform=wp.transform(wp.vec3(0,0,size+2*radius+gap+thickness/2),wp.quat_identity()),is_kinematic=True,label='upper_platen')
        builder.add_shape_box(upper,hx=.035,hy=.035,hz=thickness/2,cfg=cfg)
        builder.color(); model=builder.finalize(device='cuda:0')
        model.soft_contact_ke=1e6; model.soft_contact_kd=.001; model.soft_contact_mu=.05
        solver=SolverVBD(model,iterations=12,particle_enable_self_contact=False,particle_enable_tile_solve=False,
                         rigid_contact_hard=False,rigid_body_particle_contact_buffer_size=4096)
        state=model.state(); other=model.state(); control=model.control()
        pipeline=newton.CollisionPipeline(model,soft_contact_margin=.001,soft_contact_max=4096)
        contacts=pipeline.contacts()
        rest=state.particle_q.numpy().copy(); tets=model.tet_indices.numpy().copy(); surface=boundary_triangles(tets)
        # Newton's convenience grid uses one cell mass per vertex. Correct the
        # lumped mass using the actual tetrahedral volumes before any integration.
        tet_points=rest[tets]; volumes=np.abs(np.linalg.det(np.swapaxes(tet_points[:,1:]-tet_points[:,:1],1,2)))/6
        masses=np.zeros(len(rest),dtype=np.float32)
        for corner in range(4):np.add.at(masses,tets[:,corner],volumes*250/4)
        model.particle_mass.assign(masses);model.particle_inv_mass.assign(1/masses)
        dt=1/(60*args.substeps); total_frames=120
        clock=wp.zeros(1,dtype=int,device=model.device)
        reactions=wp.zeros(2,dtype=wp.spatial_vector,device=model.device)
        mapping=wp.array([0,1],dtype=int,device=model.device)
        work_history=wp.array([0.,size+2*radius+gap+thickness/2,0.],dtype=float,device=model.device)
        report.update(status='running',particle_count=model.particle_count,tetrahedron_count=model.tet_count,
            surface_triangle_count=len(surface),dt_s=dt,iterations=12,total_frames=total_frames,
            material=dict(young_pa=args.young_pa,poisson=.3,density_kg_m3=250.,model='Newton VBD stable Neo-Hookean; synthetic bounded elastic solid'),
            mass_kg=float(masses.sum()),rest_volume_m3=float(volumes.sum()),device=str(model.device))
        save()
        # Defining kernels at module scope is required by Warp source inspection.
        from labenv.spatial_platen import drive_platen, advance_clock, accumulate_platen_work
        # Analytic discrete-work check on the same GPU kernel used below.
        probe_forces=wp.array([[0.,0.,3.,0.,0.,0.]],dtype=wp.spatial_vector,device=model.device)
        probe_poses=wp.array([[0.,0.,.04,0.,0.,0.,1.]],dtype=wp.transform,device=model.device)
        probe_history=wp.array([1.,.05,0.],dtype=float,device=model.device)
        wp.launch(accumulate_platen_work,dim=1,inputs=[0,probe_forces,probe_poses],outputs=[probe_history],device=model.device)
        work_kernel_passed=abs(float(probe_history.numpy()[2])-.02)<1e-7
        def harvest_reaction():
            reactions.zero_()
            wp.launch(harvest,dim=contacts.soft_contact_max,inputs=[dt,mapping,state.particle_q,solver.particle_q_prev,
                model.particle_radius,state.body_q,solver.body_q_prev,state.body_qd,model.body_com,float(solver.friction_epsilon),
                solver.body_particle_contact_penalty_k,solver.body_particle_contact_material_kd,solver.body_particle_contact_material_mu,
                contacts.soft_contact_count,contacts.soft_contact_indices,contacts.soft_contact_barycentric,contacts.soft_contact_shape,
                contacts.soft_contact_body_pos,contacts.soft_contact_body_vel,contacts.soft_contact_normal,model.shape_margin,model.shape_body],outputs=[reactions],device=model.device)
        def substep():
            nonlocal state,other
            wp.launch(drive_platen,dim=1,inputs=[clock,dt,upper,size+2*radius+gap+thickness/2,thickness/2,size+2*radius],outputs=[state.body_q,state.body_qd],device=model.device)
            state.clear_forces();pipeline.collide(state,contacts)
            solver.step(state,other,control,contacts,dt)
            state,other=other,state
            harvest_reaction()
            wp.launch(accumulate_platen_work,dim=1,inputs=[upper,reactions,state.body_q],outputs=[work_history],device=model.device)
            wp.launch(advance_clock,dim=1,inputs=[clock],device=model.device)
        with wp.ScopedCapture(device=model.device) as capture:
            for _ in range(args.substeps):substep()
        frames=[]; started=time.monotonic()
        for frame in range(total_frames):
            wp.capture_launch(capture.graph)
            if frame%2==0 or frame==total_frames-1:
                points=state.particle_q.numpy();body=state.body_q.numpy();force=reactions.numpy()
                evidence=elastic_evidence(rest,points,tets,args.young_pa,.3)
                frames.append(dict(frame=frame,time_s=(frame+1)/60,positions_m=points.tolist(),upper_platen_center_m=body[upper,:3].tolist(),
                    upper_reaction_N=force[upper,:3].tolist(),lower_reaction_N=force[lower,:3].tolist(),
                    external_platen_work_J=float(work_history.numpy()[2]),
                    kinetic_energy_J=float(.5*np.sum(masses[:,None]*state.particle_qd.numpy()**2)),
                    contact_count=int(contacts.soft_contact_count.numpy()[0]),height_m=float(np.ptp(points[:,2])),
                    width_x_m=float(np.ptp(points[:,0])),width_y_m=float(np.ptp(points[:,1])),**evidence))
                report.update(completed_frames=frame+1,last_observation={k:v for k,v in frames[-1].items() if k!='positions_m'});save()
        trace=dict(schema_version='spatial-compression-1',source='actual Newton GPU solver nodal output',
                   rest_positions_m=rest.tolist(),tetrahedra=tets.tolist(),surface_triangles=surface.tolist(),
                   platen_size_m=[.07,.07,thickness],frames=frames,material=report['material'])
        (out/'spatial-trace.json').write_text(json.dumps(trace,separators=(',',':'))+'\n')
        compressed=min(frames,key=lambda f:f['height_m']);end=frames[-1]
        checks=[('gpu_work_integrator_matches_analytic_trapezoid',work_kernel_passed),
            ('actual_gpu_tetrahedral_dynamics',model.device.is_cuda and model.particle_count>100 and model.tet_count>100),
            ('conserves_authored_material_mass',abs(masses.sum()-size**3*250)<1e-7),
            ('finite_noninverted_tetrahedra',all(np.isfinite(f['positions_m']).all() and f['min_volume_ratio']>.1 for f in frames)),
            ('contacting_platens_compress_spatial_specimen',compressed['height_m']<.85*size and compressed['contact_count']>0),
            ('transverse_deformation_is_not_scalar_height_animation',max(compressed['width_x_m'],compressed['width_y_m'])>1.015*size),
            ('actual_contact_reaction',max(abs(f['upper_reaction_N'][2]) for f in frames)>.1),
            ('unloading_recovers_elastic_shape',abs(end['height_m']-size)<.03*size),
            ('bounded_positive_strain_energy',min(f['energy_J'] for f in frames)>-1e-7 and compressed['energy_J']>1e-4)]
        report.update(status='passed' if all(p for _,p in checks) else 'failed',checks=[dict(name=n,passed=bool(p)) for n,p in checks],
            wall_time_s=time.monotonic()-started,trace_sha256=hashlib.sha256((out/'spatial-trace.json').read_bytes()).hexdigest())
        save(); print(json.dumps({k:v for k,v in report.items() if k not in ('scope','last_observation')},indent=2),flush=True)
    except BaseException as exc:
        report.update(status='failed',error=repr(exc),traceback=traceback.format_exc());save();raise
    finally:
        # The CUDA context must disappear before this standalone process releases
        # the lifetime lease. Retain the descriptor until process exit.
        save()


if __name__=='__main__':main()

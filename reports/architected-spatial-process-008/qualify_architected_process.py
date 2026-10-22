"""Qualify explicit porous geometry, mass, GPU deformation and independent energy.

Synthetic BCC and Schwarz-P specimens, capped and voxel-resolved. Literature
inspiration is not empirical calibration or reproduction. No crush, plasticity,
fracture, self-contact or full-room execution claim follows from this fixture.
"""
import argparse
import hashlib
import json
from pathlib import Path
import signal
import sys
import traceback

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from labenv.architected_geometry import build_mesh
from labenv.spatial_process import solve_jobs
from labenv.spatial_fem import elastic_evidence
from labenv.gpu_lease import GpuLease,watch_owning_parent


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',type=Path,required=True)
    p.add_argument('--resolution',type=int,default=24);p.add_argument('--substeps',type=int,choices=(8,16),default=8)
    p.add_argument('--contact-penalty',type=float);p.add_argument('--only',choices=('bcc','schwarz_p'));a=p.parse_args()
    out=a.output.resolve();out.mkdir(parents=True,exist_ok=False)
    paths=[Path(__file__),*[ROOT/'labenv'/name for name in ['architected_geometry.py','spatial_process.py','spatial_process_kernels.py','spatial_fem.py']]]
    sources={x.name:hashlib.sha256(x.read_bytes()).hexdigest() for x in paths}
    for path in paths:(out/path.name).write_bytes(path.read_bytes())
    q=dict(status='waiting_for_gpu_lease',scope=__doc__,checks=[],source_sha256=sources)
    def save():
        temp=out/'qualification.tmp';temp.write_text(json.dumps(q,indent=2)+'\n');temp.replace(out/'qualification.json')
    def interrupted(*_):raise KeyboardInterrupt('Owned architected process interrupted')
    signal.signal(signal.SIGTERM,interrupted);signal.signal(signal.SIGINT,interrupted);watch_owning_parent()
    lease=GpuLease.from_environment(ROOT/'reports/.lab-gpu-owner.lock')
    def check(name,value):q['checks'].append(dict(name=name,passed=bool(value)))
    try:
        save();lease.acquire();q.update(status='initializing',gpu_lease=lease.metadata());save()
        jobs=[];dims=[.035,.03,.04]
        for kind,parameter in [('bcc',dict(relative_radius=.16)),('schwarz_p',dict(level_band=.65))]:
            if a.only and kind!=a.only:continue
            geometry=dict(type=kind,unit_cells=2,resolution=a.resolution,cap_layers=1,**parameter)
            mesh=build_mesh(dims,geometry)
            jobs.append(dict(specimen_id=kind,dimensions_m=dims,mass_kg=mesh['volume_m3']*500.,young_pa=50000.,poisson=.3,max_strain=.08,geometry=geometry,solid_density_kg_m3=500.))
        q.update(status='running',jobs=jobs,backend_settings=dict(substeps=a.substeps,contact_penalty=a.contact_penalty));save();results=solve_jobs(jobs,out/'batch',substeps=a.substeps,contact_penalty=a.contact_penalty)
        import numpy as np
        batch=json.loads((out/'batch/batch.json').read_text())
        check('exact_independent_newton_gpu_worlds',batch['newton_world_count']==len(jobs) and len(set(batch['world_ids']))==len(jobs))
        check('sources_unchanged_during_gpu_execution',all(hashlib.sha256(path.read_bytes()).hexdigest()==sources[path.name] for path in paths))
        for i,(job,result) in enumerate(zip(jobs,results)):
            base=out/'batch'/f'job-{i}';raw=(base/'spatial-trace.json').read_bytes();trace=json.loads(raw)
            prefix=job['specimen_id']+'_';geometry=json.loads((out/'batch'/f'geometry-{i}.json').read_text())
            check(prefix+'trace_identity_and_bytes',result['trace_sha256']==hashlib.sha256(raw).hexdigest() and trace['specimen_id']==job['specimen_id'])
            check(prefix+'porous_connected_manifold_actual_mesh',geometry['boundary_nonmanifold_edges']==0 and .1<geometry['relative_density']<.8 and result['mesh_sha256']==geometry['mesh_sha256'])
            check(prefix+'mass_is_geometry_volume_times_density',abs(geometry['volume_m3']*job['solid_density_kg_m3']/job['mass_kg']-1)<1e-8)
            hold=[f for f in trace['frames'] if .85<=f['time_s']<=1.05]
            evidence=[elastic_evidence(trace['rest_positions_m'],f['positions_m'],trace['tetrahedra'],job['young_pa'],job['poisson']) for f in hold]
            energy=float(np.mean([e['energy_J'] for e in evidence]));upper=np.mean([f['upper_reaction_N'][2] for f in hold]);lower=np.mean([f['lower_reaction_N'][2] for f in hold])
            check(prefix+'independently_recomputed_spatial_energy',energy>0 and abs(energy/result['elastic_strain_energy_J']-1)<1e-6)
            check(prefix+'upper_lower_contact_equilibrium',upper>0 and abs(upper+lower)/upper<.05)
            check(prefix+'positive_volume_and_bounded_work',result['within_declared_domain'] and all(f['min_volume_ratio']>.1 for f in trace['frames']) and .8<result['external_platen_work_J']/energy<1.2)
        q.update(results=results,status='passed' if all(c['passed'] for c in q['checks']) else 'failed');save()
        print('ARCHITECTED',q['status'],len(q['checks']),flush=True)
        if q['status']!='passed':raise RuntimeError('Architected numerical qualification did not pass')
    except BaseException as exc:q.update(status='failed',error=repr(exc),traceback=traceback.format_exc());save();raise
    finally:save()


if __name__=='__main__':main()

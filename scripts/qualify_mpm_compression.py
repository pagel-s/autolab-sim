"""Own an experimental contact/plasticity probe or an independent numerical matrix.

Probe execution never establishes numerical qualification. Matrix acceptance is
predeclared below; failed attempts and all synthetic material assumptions remain
visible. Neither stage establishes native instrument integration or calibration.
"""
import argparse
from copy import deepcopy
import hashlib
import json
import os
from pathlib import Path
import signal
import sys

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from labenv.gpu_lease import GpuLease,watch_owning_parent
from labenv.mpm_compression import solve


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',type=Path,required=True);p.add_argument('--stage',choices=('probe','matrix'),default='probe')
    p.add_argument('--solver-iterations',type=int,choices=(1000,5000,10000),default=1000)
    p.add_argument('--rheology-solver',choices=('gs-batched','gs','jacobi'),default='gs-batched',help='Explicit SDK solver selection; all original numerical acceptance limits remain unchanged')
    p.add_argument('--diagnostics',action='store_true',help='Retain actual per-step native iteration/residual reports; does not change numerical acceptance limits')
    p.add_argument('--integration-scheme',choices=('pic','gimp'),default='pic');p.add_argument('--collider-basis',choices=('S2','pic8'),default='S2');a=p.parse_args()
    out=a.output.resolve();out.mkdir(parents=True,exist_ok=False);source=Path(__file__).read_bytes();(out/Path(__file__).name).write_bytes(source)
    sources=[Path(__file__),ROOT/'labenv/mpm_compression.py',ROOT/'labenv/mpm_compression_kernels.py']
    for s in sources:(out/s.name).write_bytes(s.read_bytes())
    report=dict(status='waiting_for_gpu_lease',stage=a.stage,scope=__doc__,coordinator_pid=os.getpid(),numerically_qualified=False,integrated_native_instrument=False,empirically_validated=False,
                source_sha256={s.name:hashlib.sha256(s.read_bytes()).hexdigest() for s in sources},cases=[],checks=[],
                solver_options=dict(solver_iterations=a.solver_iterations,integration_scheme=a.integration_scheme,collider_basis=a.collider_basis,rheology_solver=a.rheology_solver))
    def save():
        temp=out/'qualification.tmp';temp.write_text(json.dumps(report,indent=2,allow_nan=False)+'\n');temp.replace(out/'qualification.json')
    def guard():
        if any(hashlib.sha256(s.read_bytes()).hexdigest()!=report['source_sha256'][s.name] for s in sources):raise RuntimeError('MPM matrix sources changed after startup')
    def interrupted(*_):raise KeyboardInterrupt('Owned MPM numerical development interrupted')
    signal.signal(signal.SIGINT,interrupted);signal.signal(signal.SIGTERM,interrupted);watch_owning_parent();save()
    lease=GpuLease.from_environment(ROOT/'reports/.lab-gpu-owner.lock',legacy_flock=True)
    try:
        lease.acquire();guard();report.update(status='running',gpu_lease=lease.metadata());save()
        elastic=dict(id='synthetic-elastic',dimensions_m=[.035,.03,.04],mass_kg=.008,young_pa=50000.,poisson=.3,yield_stress_pa=1e6,max_strain=.25,particle_pitch_m=.0025)
        plastic={**elastic,'id':'synthetic-plastic','yield_stress_pa':1200.}
        jobs=[elastic,plastic]
        if a.stage=='matrix':jobs+=[{**elastic,'id':'elastic-independent-world'}]
        cases=[('baseline',jobs,1/240)]
        if a.stage=='matrix':
            fine=deepcopy(jobs)
            for j in fine:j['particle_pitch_m']=.005/3
            cases+=[('half-timestep',jobs,1/480),('refined-particles',fine,1/240)]
        results={}
        for name,inputs,dt in cases:
            guard();report['active_case']=name;save();result=solve(inputs,out/name,dt=dt,diagnostics=a.diagnostics,**report['solver_options']);guard();results[name]=result
            report['cases'].append(dict(name=name,status=result['status'],artifact=name+'/process.json',sha256=hashlib.sha256((out/name/'process.json').read_bytes()).hexdigest()));save()
        if a.stage=='probe':report.update(status='probe_executed_unqualified',numerically_qualified=False)
        else:
            def check(name,value):report['checks'].append(dict(name=name,passed=bool(value)))
            base=results['baseline'];worlds=base['worlds']
            for name,r in results.items():
                for i,w in enumerate(r['worlds']):
                    lo,hi=r['particle_ranges'][i];mass=sum(r['particle_mass_kg'][lo:hi])
                    check(name+f'-world-{i}-declared_mass_and_world_isolation',abs(mass-.008)<1e-7 and all(v==i for v in r['model_particle_world'][lo:hi]))
                    check(name+f'-world-{i}-actual_load_contact',w['maximum_compressive_reaction_N']>.1)
                    check(name+f'-world-{i}-native_platen_pose_readback',all(abs(f['platen_readback_error_m'])<=1e-7 for f in w['frames']))
                    check(name+f'-world-{i}-bounded_parcel_floor_penetration',w['minimum_surface_z_m']>=-r['config']['voxel_size_m'])
                    check(name+f'-world-{i}-finite_cycle_work',all(abs(w['work'][k])<10. for k in ('loading_work_J','returned_work_J','net_platen_work_J')))
                check(name+'-elastic_recovery',abs(r['worlds'][0]['residual_height_strain'])<.03)
                check(name+'-plastic_residual_exceeds_elastic',r['worlds'][1]['residual_height_strain']-r['worlds'][0]['residual_height_strain']>.05)
                check(name+'-independent_identical_world_response',abs(r['worlds'][0]['maximum_compressive_reaction_N']-r['worlds'][2]['maximum_compressive_reaction_N'])/max(abs(r['worlds'][0]['maximum_compressive_reaction_N']),1e-6)<.02)
            for name in ('half-timestep','refined-particles'):
                for i in range(2):
                    a0=worlds[i];b0=results[name]['worlds'][i]
                    check(name+f'-world-{i}-residual_sensitivity',abs(a0['residual_height_strain']-b0['residual_height_strain'])<.02)
                    check(name+f'-world-{i}-loading_work_sensitivity',abs(a0['work']['loading_work_J']-b0['work']['loading_work_J'])/max(abs(b0['work']['loading_work_J']),1e-5)<.15)
            report['numerically_qualified']=all(c['passed'] for c in report['checks']);report['status']='numerically_qualified' if report['numerically_qualified'] else 'failed_numerical_checks'
        save();print('MPM',report['status'],len(report['checks']),'checks',flush=True)
        if a.stage=='matrix' and not report['numerically_qualified']:raise RuntimeError('MPM numerical matrix did not pass')
    except BaseException as exc:
        report.update(status='failed' if report['status']not in ('failed_numerical_checks',) else report['status'],error=repr(exc));save();raise
    finally:lease.close()


if __name__=='__main__':main()

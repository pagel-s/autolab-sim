"""Capture actual contact-solver convergence evidence without qualifying MPM.

Keep the elastic/plastic controls, platen cycle, material parameters, timestep
and solver limits explicit. Diagnostics are unmodified SDK stdout plus parsed
reports. This probe does not replace the numerical sensitivity matrix.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import signal
import sys

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from labenv.gpu_lease import GpuLease,watch_owning_parent
from labenv.mpm_compression import solve
from labenv.owned_job_dependency import wait_for_owner


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',type=Path,required=True)
    p.add_argument('--integration-scheme',choices=('pic','gimp'),default='pic');p.add_argument('--collider-basis',choices=('S2','pic8'),default='S2')
    p.add_argument('--after-owner-record',type=Path,help='Wait for this exact recorded owner before taking the GPU lease')
    p.add_argument('--solver-iterations',type=int,choices=(1000,5000,10000),default=1000)
    a=p.parse_args();out=a.output.resolve();out.mkdir(parents=True,exist_ok=False)
    raw=Path(__file__).read_bytes();(out/Path(__file__).name).write_bytes(raw)
    helper=ROOT/'labenv/owned_job_dependency.py';sources=[Path(__file__),helper,ROOT/'labenv/mpm_compression.py',ROOT/'labenv/mpm_compression_kernels.py']
    for source in sources:(out/source.name).write_bytes(source.read_bytes())
    report=dict(status='waiting_for_gpu_lease',scope=__doc__,coordinator_pid=os.getpid(),numerically_qualified=False,integrated_native_instrument=False,
        empirically_validated=False,options=dict(integration_scheme=a.integration_scheme,collider_basis=a.collider_basis,solver_iterations=a.solver_iterations),source_sha256={s.name:hashlib.sha256(s.read_bytes()).hexdigest() for s in sources})
    def save():
        tmp=out/'qualification.tmp';tmp.write_text(json.dumps(report,indent=2)+'\n');tmp.replace(out/'qualification.json')
    def interrupted(signum,_frame):report['interruption_signal']=signum;raise KeyboardInterrupt('Owned MPM solver diagnostic interrupted')
    signal.signal(signal.SIGINT,interrupted);signal.signal(signal.SIGTERM,interrupted);watch_owning_parent();save()
    lease=GpuLease.from_environment(ROOT/'reports/.lab-gpu-owner.lock',legacy_flock=True)
    try:
        if a.after_owner_record:
            report['status']='waiting_for_dependency';save()
            def observed(value):report['dependency']=value;save()
            wait_for_owner(a.after_owner_record,on_observation=observed)
        report['status']='waiting_for_gpu_lease';save()
        lease.acquire()
        if any(hashlib.sha256(s.read_bytes()).hexdigest()!=report['source_sha256'][s.name] for s in sources):raise RuntimeError('MPM diagnostic sources changed while queued')
        report.update(status='running',gpu_lease=lease.metadata());save()
        elastic=dict(id='synthetic-elastic',dimensions_m=[.035,.03,.04],mass_kg=.008,young_pa=50000.,poisson=.3,yield_stress_pa=1e6,max_strain=.25,particle_pitch_m=.0025)
        result=solve([elastic,{**elastic,'id':'synthetic-plastic','yield_stress_pa':1200.}],out/'process',diagnostics=True,**report['options'])
        records=result['solver_diagnostics'];rows=[v for r in records for v in r['reports']]
        report.update(status='diagnostics_executed_unqualified',diagnostic_steps=len(records),reported_solves=len(rows),
            all_step_reports_present=len(records)==result['steps'] and all(r['reports'] for r in records),
            at_iteration_budget=sum(r['iterations']>=result['config']['max_iterations'] for r in rows),
            largest_reported_l2=max((r['residual_l2'] for r in rows),default=None),largest_reported_linf=max((r['residual_linf'] for r in rows),default=None),
            process_sha256=hashlib.sha256((out/'process/process.json').read_bytes()).hexdigest(),
            scope_limit='Reported residual definitions/scaling are the captured SDK implementation. Reaching or missing a configured tolerance is not inferred here; the independent numerical matrix remains required.')
        save();print('MPM DIAGNOSTICS',report['status'],report['diagnostic_steps'],'steps',report['at_iteration_budget'],'reports at iteration budget',flush=True)
        if not report['all_step_reports_present']:raise RuntimeError('SDK did not emit complete requested diagnostic reports')
    except BaseException as exc:report.update(status='failed',error=repr(exc));save();raise
    finally:lease.close()


if __name__=='__main__':main()

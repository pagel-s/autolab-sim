"""Predeclared pic8/uncapped-pic duplicate-elastic GPU cycles after owner 047.

Uses a separately versioned process. Original response/force limits remain fixed;
this tests contact discretization, not full plasticity or empirical fidelity.
"""
import argparse
from datetime import datetime,timezone
import hashlib
import json
import os
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from labenv.owned_command import run_owned,watch_parent
from labenv.owned_job_dependency import wait_for_owner


def main():
    watch_parent();p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',type=Path,required=True)
    p.add_argument('--after-owner-record',type=Path,default=ROOT/'reports/development-owned-qualification-047/launch.json');p.add_argument('--worker-basis',choices=('pic8','pic'));a=p.parse_args();out=a.output.resolve()
    if a.worker_basis:
        from labenv.gpu_lease import GpuLease
        from labenv.mpm_contact_capacity_process import solve
        with GpuLease.from_environment(ROOT/'reports/.lab-gpu-owner.lock',legacy_flock=True):
            jobs=[dict(id='capacity-elastic-'+str(i),dimensions_m=[.035,.03,.04],mass_kg=.008,young_pa=50000.,poisson=.3,yield_stress_pa=1e6,max_strain=.25,particle_pitch_m=.005/3)for i in range(2)]
            solve(jobs,out/a.worker_basis,dt=1/240,diagnostics=True,integration_scheme='pic',collider_basis=a.worker_basis,solver_iterations=5000,rheology_solver='gs')
        return 0
    out.mkdir(parents=True,exist_ok=False)
    design=dict(schema_version='mpm-contact-capacity-cycle-1',bases=['pic8','pic'],worlds=2,solver_iterations=5000,particle_pitch_m=.005/3,dt_s=1/240,
                duplicate_peak_relative_limit=.02,young_pa=50000.,yield_stress_pa=1e6,poisson=.3,mass_kg=.008,dimensions_m=[.035,.03,.04],
                scope='Independent duplicate elastic cycles; no original matrix replacement or plasticity/empirical qualification. Local boxes remain rigid platens, material particles unconstrained.')
    (out/'design.json').write_text(json.dumps(design,indent=2)+'\n')
    names=['scripts/run_mpm_contact_capacity_cycles.py','labenv/mpm_contact_capacity_process.py','labenv/mpm_contact_capacity_cycle_audit.py',
           'labenv/mpm_compression_kernels.py','labenv/owned_command.py','labenv/owned_job_dependency.py','labenv/gpu_lease.py']
    # Source-only attribution: the versioned derivative changes only its module
    # description and allowed contact-capacity selector; production stays frozen.
    base=(ROOT/'labenv/mpm_compression.py').read_text();derived=(ROOT/'labenv/mpm_contact_capacity_process.py').read_text()
    expected=base.replace('Contact-driven cyclic compression of synthetic elastic/plastic MPM solids.','Versioned contact-capacity experiment derived from mpm_compression.py.').replace("collider_basis not in ('S2','pic8'):raise ValueError('Explicit supported MPM diagnostic/discretization options required')","collider_basis not in ('pic8','pic27','pic'):raise ValueError('Explicit versioned contact-capacity diagnostic options required')")
    if derived!=expected:raise ValueError('Versioned process changed beyond the declared contact selector')
    names.append('labenv/mpm_compression.py');sources={}
    for name in names:
        raw=(ROOT/name).read_bytes();path=out/'sources'/name;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(raw);sources[name]=hashlib.sha256(raw).hexdigest()
    sdk=ROOT/'vendor/IsaacLab-Arena/.venv/lib/python3.12/site-packages/newton/_src/solvers/implicit_mpm';sdk_sources={}
    for path in sdk.glob('*.py'):
        raw=path.read_bytes();name=str(path.relative_to(ROOT));target=out/'sdk-sources'/path.name;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(raw);sdk_sources[name]=hashlib.sha256(raw).hexdigest()
    report=dict(status='waiting_for_dependency',scope=__doc__,started_utc=datetime.now(timezone.utc).isoformat(),source_sha256=sources,sdk_source_sha256=sdk_sources,
                design_sha256=hashlib.sha256((out/'design.json').read_bytes()).hexdigest(),cases=[],numerically_qualified=False,integrated_native_instrument=False,empirically_validated=False)
    def save():
        t=out/'run.tmp';t.write_text(json.dumps(report,indent=2,allow_nan=False)+'\n');t.replace(out/'run.json')
    def guard():
        if any(hashlib.sha256((ROOT/name).read_bytes()).hexdigest()!=sha or hashlib.sha256((out/'sources'/name).read_bytes()).hexdigest()!=sha for name,sha in sources.items()):raise ValueError('Versioned contact comparison source changed')
        if any(hashlib.sha256((ROOT/name).read_bytes()).hexdigest()!=sha or hashlib.sha256((out/'sdk-sources'/Path(name).name).read_bytes()).hexdigest()!=sha for name,sha in sdk_sources.items()):raise ValueError('Pinned MPM SDK changed')
        if hashlib.sha256((out/'design.json').read_bytes()).hexdigest()!=report['design_sha256']:raise ValueError('Predeclared contact comparison changed')
    save()
    try:
        guard()
        def observe(value):report['dependency']=value;save()
        wait_for_owner(a.after_owner_record,on_observation=observe);guard()
        for basis in design['bases']:
            report.update(status='running_owned_cycle',active_basis=basis);save()
            command=[sys.executable,'-X','faulthandler','-u',str(Path(__file__).resolve()),'--worker-basis',basis,'--output',str(out)]
            owner=run_owned(command,out/(basis+'-worker'),cwd=ROOT);guard()
            if owner['returncode']!=0 or owner.get('interruption_signal')or owner.get('termination_signal'):raise RuntimeError('Contact comparison worker failed; no replacement inserted')
            path=out/basis/'process.json';report['cases'].append(dict(basis=basis,artifact=str(path.relative_to(out)),sha256=hashlib.sha256(path.read_bytes()).hexdigest()));save()
        from labenv.mpm_contact_capacity_cycle_audit import assess
        result=assess(out);(out/'qualification.json').write_text(json.dumps(result,indent=2)+'\n');report.update(status=result['status'],execution_integrity_passed=result['execution_integrity_passed'])
    except BaseException as exc:report.update(status='failed',error=repr(exc));raise
    finally:report['finished_utc']=datetime.now(timezone.utc).isoformat();save()
    return 0 if report.get('execution_integrity_passed')else 1


if __name__=='__main__':raise SystemExit(main())

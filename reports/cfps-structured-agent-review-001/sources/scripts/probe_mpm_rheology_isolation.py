"""Compare predeclared SDK rheology modes under the failed MPM isolation controls.

Fresh owned workers execute complete loading/unloading/settling cycles. The sole
solver intervention is gs-batched/gs/jacobi, with fixed 1000 iterations, 1e-7
tolerance and the original 2% isolation checks. This is a diagnostic, never full
numerical, empirical or native-instrument qualification.
"""
import argparse
from datetime import datetime,timezone
import hashlib
import json
import os
from pathlib import Path
import signal
import sys
import traceback

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from labenv.gpu_lease import GpuLease
from labenv.mpm_solver_cases import solver_cases
from labenv.owned_command import run_owned,watch_parent
from labenv.owned_job_dependency import wait_for_owner


def main():
    watch_parent()
    interruptions={}
    def interrupted(signum,_frame):
        interruptions['signal']=signum
        raise KeyboardInterrupt('Owned MPM solver diagnostic interrupted '+str(signum))
    signal.signal(signal.SIGINT,interrupted);signal.signal(signal.SIGTERM,interrupted)
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',type=Path,required=True)
    p.add_argument('--after-owner-record',type=Path);p.add_argument('--worker-case',help=argparse.SUPPRESS)
    a=p.parse_args();out=a.output.resolve()
    def guard(q):
        for name,digest in q['source_sha256'].items():
            path=ROOT/name
            if hashlib.sha256(path.read_bytes()).hexdigest()!=digest:raise RuntimeError('MPM solver diagnostic source changed while owned')
        for name,digest in q['frozen_input_sha256'].items():
            if hashlib.sha256((out/name).read_bytes()).hexdigest()!=digest:raise RuntimeError('Predeclared MPM solver input changed')
        if hashlib.sha256((ROOT/q['original_source']).read_bytes()).hexdigest()!=q['original_source_sha256']:raise RuntimeError('Original failed MPM evidence changed')
        for name,meta in q['sdk_expected'].items():
            if hashlib.sha256(Path(meta['path']).read_bytes()).hexdigest()!=meta['sha256']:raise RuntimeError('Pinned SDK changed before solver comparison: '+name)
    if a.worker_case:
        q=json.loads((out/'qualification.json').read_text());guard(q)
        case=next(c for c in json.loads((out/'case-definitions.json').read_text())if c['name']==a.worker_case)
        options={k:case[k]for k in ('diagnostics','rheology_solver','solver_iterations','integration_scheme','collider_basis','coordinate_layout')}
        with GpuLease.from_environment(ROOT/'reports/.lab-gpu-owner.lock',legacy_flock=True):
            guard(q)
            from labenv.mpm_compression import solve
            solve(case['jobs'],out/case['name'],dt=case['dt_s'],**options)
        guard(q);return 0
    out.mkdir(parents=True,exist_ok=False)
    source=ROOT/'reports/mpm-coordinate-isolation-001/coincident-worlds/process.json';raw=source.read_bytes()
    baseline=json.loads(raw);(out/'original-baseline.json').write_bytes(raw)
    (out/'base-inputs.json').write_text(json.dumps(baseline['inputs'],indent=2)+'\n')
    (out/'case-definitions.json').write_text(json.dumps(solver_cases(baseline['inputs']),indent=2)+'\n')
    sources=[Path(__file__),*(ROOT/'labenv'/n for n in ('mpm_compression.py','mpm_compression_kernels.py','mpm_solver_cases.py','mpm_solver_audit.py','mpm_coordinate_cases.py','mpm_compression_audit.py','gpu_lease.py','owned_command.py','owned_job_dependency.py'))]
    for path in sources:(out/path.name).write_bytes(path.read_bytes())
    sdk=dict(baseline['sdk_sources']);solver_path=Path(sdk['solver_implicit_mpm.py']['path']).parent/'solve_rheology.py'
    sdk['solve_rheology.py']=dict(path=str(solver_path),sha256=hashlib.sha256(solver_path.read_bytes()).hexdigest())
    (out/'baseline-sdk-sources').mkdir()
    for name,meta in sdk.items():
        path=Path(meta['path']).resolve()
        if not path.is_relative_to(ROOT/'vendor')or hashlib.sha256(path.read_bytes()).hexdigest()!=meta['sha256']:raise RuntimeError('SDK no longer matches the actual failed baseline')
        (out/'baseline-sdk-sources'/name).write_bytes(path.read_bytes())
    frozen=['original-baseline.json','base-inputs.json','case-definitions.json',*('baseline-sdk-sources/'+n for n in sdk)]
    q=dict(status='waiting_for_dependency'if a.after_owner_record else'preparing',scope=__doc__,started_utc=datetime.now(timezone.utc).isoformat(),coordinator_pid=os.getpid(),
        numerically_qualified=False,integrated_native_instrument=False,empirically_validated=False,cases=[],
        original_source=str(source.relative_to(ROOT)),original_source_sha256=hashlib.sha256(raw).hexdigest(),sdk_expected=sdk,
        source_sha256={str(path.relative_to(ROOT)):hashlib.sha256(path.read_bytes()).hexdigest()for path in sources},
        frozen_input_sha256={n:hashlib.sha256((out/n).read_bytes()).hexdigest()for n in frozen})
    def save():
        path=out/'qualification.tmp';path.write_text(json.dumps(q,indent=2,allow_nan=False)+'\n');path.replace(out/'qualification.json')
    save()
    try:
        if a.after_owner_record:
            def observed(value):q['dependency']=value;save()
            wait_for_owner(a.after_owner_record,on_observation=observed)
        for case in json.loads((out/'case-definitions.json').read_text()):
            guard(q);q.update(status='running_owned_worker',active_case=case['name']);save()
            owner_path=out/'workers'/case['name']
            owner=run_owned([sys.executable,'-X','faulthandler',str(Path(__file__).resolve()),'--worker-case',case['name'],'--output',str(out)],owner_path,cwd=ROOT)
            q['last_worker']=owner;save()
            if owner['returncode']!=0 or owner.get('interruption_signal'):raise RuntimeError('MPM solver worker failed; actual exit and stderr retained')
            guard(q);artifact=case['name']+'/process.json'
            q['cases'].append(dict(name=case['name'],artifact=artifact,sha256=hashlib.sha256((out/artifact).read_bytes()).hexdigest(),worker_owner=str((owner_path/'owner.json').relative_to(out))));save()
        q['status']='diagnostic_executed_unqualified'
    except BaseException as exc:q.update(status='failed',error=repr(exc),interruption_signal=interruptions.get('signal'),traceback=traceback.format_exc());raise
    finally:q['finished_utc']=datetime.now(timezone.utc).isoformat();save()
    from labenv.mpm_solver_audit import audit
    assessment=audit(out);(out/'independent-assessment.json').write_text(json.dumps(assessment,indent=2,allow_nan=False)+'\n')
    print('MPM SOLVER DIAGNOSTIC',assessment['status'],'passing solver controls',assessment['passing_solver_controls'],flush=True)
    return 0 if assessment['execution_integrity_passed']else 1


if __name__=='__main__':raise SystemExit(main())

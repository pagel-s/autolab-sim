"""Run predeclared single/batched/neighbor MPM isolation controls in owned workers.

Coordinate coincidence is not assumed to establish isolation. Actual single-world
and neighbor-perturbation responses are compared independently. No material,
instrument or empirical qualification is awarded by this diagnostic.
"""
import argparse
from datetime import datetime,timezone
import hashlib
import json
import os
from pathlib import Path
import sys
import traceback

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from labenv.gpu_lease import GpuLease
from labenv.mpm_coordinate_cases import coordinate_cases
from labenv.owned_command import run_owned,watch_parent
from labenv.owned_job_dependency import wait_for_owner


def main():
    watch_parent()
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--after-owner-record',type=Path);parser.add_argument('--worker-case',help=argparse.SUPPRESS);args=parser.parse_args();out=args.output.resolve()
    if args.worker_case:
        q=json.loads((out/'qualification.json').read_text())
        for name,digest in q['source_sha256'].items():
            source=Path(__file__)if name==Path(__file__).name else ROOT/'labenv'/name
            if hashlib.sha256(source.read_bytes()).hexdigest()!=digest:raise RuntimeError('MPM coordinate sources changed')
        raw=(out/'case-definitions.json').read_bytes()
        if hashlib.sha256(raw).hexdigest()!=q['case_definitions_sha256']:raise RuntimeError('Declared coordinate cases changed')
        case=next(c for c in json.loads(raw)if c['name']==args.worker_case)
        with GpuLease.from_environment(ROOT/'reports/.lab-gpu-owner.lock',legacy_flock=True):
            from labenv.mpm_compression import solve
            solve(case['jobs'],out/case['name'],dt=1/240,integration_scheme='pic',collider_basis='pic8',solver_iterations=1000,coordinate_layout=case['coordinate_layout'])
        return 0
    out.mkdir(parents=True,exist_ok=False)
    original=ROOT/'reports/mpm-cyclic-matrix-004/baseline/process.json';raw=original.read_bytes();jobs=json.loads(raw)['inputs']
    (out/'original-baseline.json').write_bytes(raw)
    base=json.dumps(jobs,indent=2).encode()+b'\n';(out/'base-inputs.json').write_bytes(base)
    cases=json.dumps(coordinate_cases(jobs),indent=2).encode()+b'\n';(out/'case-definitions.json').write_bytes(cases)
    sources=[Path(__file__),*(ROOT/'labenv'/n for n in('mpm_compression.py','mpm_compression_kernels.py','mpm_coordinate_cases.py','mpm_coordinate_audit.py','mpm_compression_audit.py','gpu_lease.py','owned_command.py','owned_job_dependency.py'))]
    for source in sources:(out/source.name).write_bytes(source.read_bytes())
    q=dict(status='waiting_for_dependency'if args.after_owner_record else'preparing',scope=__doc__,coordinator_pid=os.getpid(),started_utc=datetime.now(timezone.utc).isoformat(),
        numerically_qualified=False,integrated_native_instrument=False,empirically_validated=False,cases=[],
        original_inputs_source=str(original.relative_to(ROOT)),original_inputs_source_sha256=hashlib.sha256(raw).hexdigest(),
        base_inputs_sha256=hashlib.sha256(base).hexdigest(),case_definitions_sha256=hashlib.sha256(cases).hexdigest(),source_sha256={s.name:hashlib.sha256(s.read_bytes()).hexdigest()for s in sources})
    def save():
        p=out/'qualification.tmp';p.write_text(json.dumps(q,indent=2)+'\n');p.replace(out/'qualification.json')
    def guard():
        if any(hashlib.sha256(s.read_bytes()).hexdigest()!=q['source_sha256'][s.name]for s in sources):raise RuntimeError('Coordinate diagnostic sources changed while owned')
        if hashlib.sha256((out/'case-definitions.json').read_bytes()).hexdigest()!=q['case_definitions_sha256']or hashlib.sha256((out/'base-inputs.json').read_bytes()).hexdigest()!=q['base_inputs_sha256']:raise RuntimeError('Frozen coordinate inputs changed')
        if hashlib.sha256((out/'original-baseline.json').read_bytes()).hexdigest()!=q['original_inputs_source_sha256']:raise RuntimeError('Captured baseline changed')
    save()
    try:
        if args.after_owner_record:
            def observed(value):q['dependency']=value;save()
            wait_for_owner(args.after_owner_record,on_observation=observed)
        for case in json.loads(cases):
            guard();q.update(status='running_owned_worker',active_case=case['name']);save()
            owner=run_owned([sys.executable,'-X','faulthandler',str(Path(__file__).resolve()),'--worker-case',case['name'],'--output',str(out)],out/'workers'/case['name'],cwd=ROOT)
            q['last_worker']=owner;save()
            if owner['returncode']!=0 or owner.get('interruption_signal'):raise RuntimeError('Coordinate worker failed; exact exit and stderr retained')
            guard();artifact=case['name']+'/process.json';q['cases'].append(dict(name=case['name'],artifact=artifact,sha256=hashlib.sha256((out/artifact).read_bytes()).hexdigest()));save()
        q['status']='diagnostic_executed_unqualified';save()
    except BaseException as exc:q.update(status='failed',error=repr(exc),traceback=traceback.format_exc());raise
    finally:q['finished_utc']=datetime.now(timezone.utc).isoformat();save()
    # Bind the final immutable producer report; do not mutate it after auditing.
    from labenv.mpm_coordinate_audit import audit
    assessment=audit(out);(out/'independent-assessment.json').write_text(json.dumps(assessment,indent=2)+'\n')
    print('MPM COORDINATE DIAGNOSTIC',q['status'],assessment['status'],flush=True)
    return 0


if __name__=='__main__':raise SystemExit(main())

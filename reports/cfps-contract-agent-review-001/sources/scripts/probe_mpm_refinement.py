"""Isolate the crashed refined MPM case with owned fatal-error capture.

Same saved inputs, timestep, solver settings and implementation as matrix 004.
This diagnostic does not replace a complete numerical matrix or native coupling.
"""
import argparse
from datetime import datetime,timezone
import hashlib
import json
import os
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from labenv.gpu_lease import GpuLease
from labenv.owned_command import run_owned,watch_parent
from labenv.owned_job_dependency import wait_for_owner


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--after-owner-record',type=Path);parser.add_argument('--worker',action='store_true',help=argparse.SUPPRESS);args=parser.parse_args();output=args.output.resolve()
    if args.worker:
        watch_parent();q=json.loads((output/'qualification.json').read_text())
        lease=GpuLease.from_environment(ROOT/'reports/.lab-gpu-owner.lock',legacy_flock=True)
        with lease:
            for name,digest in q['source_sha256'].items():
                path=Path(__file__)if name==Path(__file__).name else ROOT/'labenv'/name
                if hashlib.sha256(path.read_bytes()).hexdigest()!=digest:raise RuntimeError('Diagnostic source changed while queued')
            raw=(output/'inputs.json').read_bytes()
            if hashlib.sha256(raw).hexdigest()!=q['frozen_inputs_sha256']:raise RuntimeError('Refined inputs changed')
            from labenv.mpm_compression import solve
            process=solve(json.loads(raw),output/'process',dt=1/240,integration_scheme='pic',collider_basis='pic8',solver_iterations=1000)
            result=dict(status='executed_unqualified',num_worlds=process['world_count'],steps=process['steps'],
                process_sha256=hashlib.sha256((output/'process/process.json').read_bytes()).hexdigest())
            (output/'worker-result.json').write_text(json.dumps(result,indent=2)+'\n')
        return 0
    output.mkdir(parents=True,exist_ok=False)
    original=ROOT/'reports/mpm-cyclic-matrix-004/refined-particles/process.json';raw=original.read_bytes();failed=json.loads(raw)
    if any(hashlib.sha256((ROOT/'labenv'/name).read_bytes()).hexdigest()!=sha for name,sha in failed['source_sha256'].items()):
        raise RuntimeError('MPM implementation differs from the crashed refined case')
    inputs=json.dumps(failed['inputs'],indent=2).encode()+b'\n';(output/'inputs.json').write_bytes(inputs)
    sources=[Path(__file__),*(ROOT/'labenv'/n for n in('mpm_compression.py','mpm_compression_kernels.py','gpu_lease.py','owned_command.py','owned_job_dependency.py'))]
    for source in sources:(output/source.name).write_bytes(source.read_bytes())
    q=dict(status='waiting_for_dependency'if args.after_owner_record else'preparing',scope=__doc__,coordinator_pid=os.getpid(),
        started_utc=datetime.now(timezone.utc).isoformat(),numerically_qualified=False,integrated_native_instrument=False,empirically_validated=False,
        original_process=str(original.relative_to(ROOT)),original_process_sha256=hashlib.sha256(raw).hexdigest(),
        frozen_inputs_sha256=hashlib.sha256(inputs).hexdigest(),source_sha256={s.name:hashlib.sha256(s.read_bytes()).hexdigest()for s in sources})
    def save():
        path=output/'qualification.tmp';path.write_text(json.dumps(q,indent=2)+'\n');path.replace(output/'qualification.json')
    save()
    try:
        if args.after_owner_record:
            def observe(value):q['dependency']=value;save()
            wait_for_owner(args.after_owner_record,on_observation=observe)
        q['status']='running_owned_worker';save()
        owner=run_owned([sys.executable,'-X','faulthandler',str(Path(__file__).resolve()),'--worker','--output',str(output)],output/'worker',cwd=ROOT)
        q['supervision']=owner
        if owner['returncode']!=0 or owner.get('interruption_signal'):raise RuntimeError('MPM diagnostic worker failed; inspect captured stderr and exact signal')
        result=json.loads((output/'worker-result.json').read_text())
        if result['status']!='executed_unqualified'or result['num_worlds']!=3 or result['steps']!=960:raise RuntimeError('Incomplete refined diagnostic result')
        process=json.loads((output/'process/process.json').read_text())
        if (process['source_sha256']!=failed['source_sha256']or process['inputs']!=failed['inputs']or process['config']!=failed['config']
                or {k:v['sha256']for k,v in process['sdk_sources'].items()}!={k:v['sha256']for k,v in failed['sdk_sources'].items()}):
            raise RuntimeError('Standalone diagnostic source, SDK, inputs or settings differ from original case')
        q.update(status='diagnostic_executed_unqualified',result=result)
    except BaseException as exc:q.update(status='failed',error=repr(exc));raise
    finally:q['finished_utc']=datetime.now(timezone.utc).isoformat();save()
    print('REFINEMENT DIAGNOSTIC',q['status'],flush=True)
    return 0


if __name__=='__main__':raise SystemExit(main())

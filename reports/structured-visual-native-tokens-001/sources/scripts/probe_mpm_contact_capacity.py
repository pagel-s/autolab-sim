"""Own a CPU-only native quadrature/contact-basis capacity reconstruction.

No new material cycle is run. Source snapshots stay unchanged; exact basis
participation and native rasterized contact candidates are independently audited.
"""
import argparse
from datetime import datetime,timezone
import hashlib
import inspect
import json
import os
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from labenv.owned_command import watch_parent


def main():
    watch_parent();p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',type=Path,required=True)
    p.add_argument('--source',type=Path,default=ROOT/'reports/mpm-gs-refinement-001/matrix');a=p.parse_args();out=a.output.resolve();out.mkdir(parents=True,exist_ok=False)
    os.environ['CUDA_VISIBLE_DEVICES']=''
    if hasattr(os,'sched_getaffinity'):
        cpus=os.sched_getaffinity(0);selected=cpus&set(range(16,32))
        if selected:os.sched_setaffinity(0,selected)
    import warp as wp
    wp.config.kernel_cache_dir=str(out/'kernel-cache');wp.init();wp.set_device('cpu')
    from newton.solvers import SolverImplicitMPM
    from warp._src.fem.space import point_basis_space,partition,restriction
    from warp._src.fem.quadrature import pic_quadrature
    from labenv.mpm_contact_capacity import reconstruct,assess
    sdk=Path(inspect.getfile(SolverImplicitMPM)).parent
    paths=[Path(__file__),ROOT/'labenv/mpm_contact_capacity.py',ROOT/'labenv/owned_command.py',
           *sdk.glob('*.py'),*[Path(inspect.getfile(m))for m in(point_basis_space,partition,restriction,pic_quadrature)]]
    sources={}
    for path in paths:
        name=str(path.resolve().relative_to(ROOT));raw=path.read_bytes();target=out/'sources'/name;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(raw);sources[name]=hashlib.sha256(raw).hexdigest()
    q=dict(status='capturing_native_cpu_assembly',started_utc=datetime.now(timezone.utc).isoformat(),scope=__doc__,source_sha256=sources,
           numerical_fix_qualified=False,force_loss_demonstrated=False,empirically_validated=False,cases=[])
    def save():
        t=out/'run.tmp';t.write_text(json.dumps(q,indent=2,allow_nan=False)+'\n');t.replace(out/'run.json')
    def guard():
        if any(hashlib.sha256((ROOT/name).read_bytes()).hexdigest()!=sha or hashlib.sha256((out/'sources'/name).read_bytes()).hexdigest()!=sha for name,sha in sources.items()):raise ValueError('Native CPU capacity source changed')
    save()
    try:
        guard();matrix=json.loads((a.source/'qualification.json').read_text());captures=out/'frozen';captures.mkdir()
        (captures/'qualification.json').write_bytes((a.source/'qualification.json').read_bytes())
        for name in ('baseline','refined-particles'):
            entry=next(row for row in matrix['cases']if row['name']==name);process_path=a.source/entry['artifact'];raw=process_path.read_bytes()
            if hashlib.sha256(raw).hexdigest()!=entry['sha256']:raise ValueError('Native material source changed from the independently assessed matrix')
            (captures/(name+'-process.json')).write_bytes(raw);process=json.loads(raw)
            result=reconstruct(process,process_path.parent,out/name)
            (out/name/'capacity.json').write_text(json.dumps(result,indent=2,allow_nan=False)+'\n')
            audit=assess(out/name);(out/name/'qualification.json').write_text(json.dumps(audit,indent=2,allow_nan=False)+'\n')
            q['cases'].append(dict(name=name,source_process_sha256=entry['sha256'],**audit));guard();save()
        q.update(status='assembly_evidence_verified'if all(c['assembly_integrity_passed']for c in q['cases'])else'not_qualified',
            capacity_truncation_observed=any(c['capacity_truncation_observed']for c in q['cases']),
            omitted_contact_candidates_observed=any(c['omitted_contact_candidates_observed']for c in q['cases']))
    except BaseException as exc:q.update(status='failed',error=repr(exc));raise
    finally:q['finished_utc']=datetime.now(timezone.utc).isoformat();save()
    return 0 if q['status']=='assembly_evidence_verified'else 1


if __name__=='__main__':raise SystemExit(main())

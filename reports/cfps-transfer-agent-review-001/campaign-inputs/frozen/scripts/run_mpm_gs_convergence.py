"""Frozen GS convergence/refinement after the actual scientific campaign.

The sole solver passing the prior isolation controls is tested against the
already declared elastic/plastic, timestep and particle-refinement matrix.
An independent raw-state audit decides numerical qualification. This launches
no native-room MPM instrument and establishes no empirical material fidelity.
"""
import argparse
from datetime import datetime,timezone
import hashlib
import json
from pathlib import Path
import runpy
import sys

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from labenv.owned_command import run_owned,watch_parent
from labenv.owned_job_dependency import wait_for_owner


def main():
    watch_parent();p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',type=Path,required=True);p.add_argument('--after-owner-record',type=Path);p.add_argument('--worker',action='store_true',help=argparse.SUPPRESS);a=p.parse_args();out=a.output.resolve()
    def guard(q):
        for name,sha in q['source_sha256'].items():
            if any(hashlib.sha256(path.read_bytes()).hexdigest()!=sha for path in(ROOT/name,out/'sources'/name)):raise ValueError('Frozen GS qualification source changed')
        for name,meta in q['sdk_expected'].items():
            if hashlib.sha256(Path(meta['path']).read_bytes()).hexdigest()!=meta['sha256']or hashlib.sha256((out/'sdk-sources'/name).read_bytes()).hexdigest()!=meta['sha256']:raise ValueError('Pinned MPM SDK changed')
        for name,sha in q['frozen_input_sha256'].items():
            if hashlib.sha256((out/name).read_bytes()).hexdigest()!=sha:raise ValueError('Predeclared GS qualification inputs changed')
    if a.worker:
        q=json.loads((out/'run.json').read_text());guard(q)
        sys.argv=[str(ROOT/'scripts/qualify_mpm_compression.py'),'--stage','matrix','--rheology-solver','gs','--integration-scheme','pic','--collider-basis','pic8','--solver-iterations','5000','--diagnostics','--output',str(out/'matrix')]
        runpy.run_path(sys.argv[0],run_name='__main__');return 0
    out.mkdir(parents=True,exist_ok=False)
    prior_path=ROOT/'reports/mpm-rheology-isolation-001';prior=json.loads((prior_path/'independent-assessment.json').read_text());execution=json.loads((prior_path/'qualification.json').read_text())
    if prior['execution_integrity_passed']is not True or prior['passing_solver_controls']!=['gs']:raise ValueError('The declared sole passing GS diagnostic is required before convergence refinement')
    names=['scripts/run_mpm_gs_convergence.py','scripts/qualify_mpm_compression.py','labenv/mpm_compression.py','labenv/mpm_compression_kernels.py','labenv/mpm_compression_audit.py','labenv/owned_command.py','labenv/owned_job_dependency.py','labenv/gpu_lease.py']
    sources={}
    for name in names:
        raw=(ROOT/name).read_bytes();target=out/'sources'/name;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(raw);sources[name]=hashlib.sha256(raw).hexdigest()
    (out/'sdk-sources').mkdir()
    for name,meta in execution['sdk_expected'].items():(out/'sdk-sources'/name).write_bytes((prior_path/'baseline-sdk-sources'/name).read_bytes())
    for name in('independent-assessment.json','qualification.json'):(out/('prior-'+name)).write_bytes((prior_path/name).read_bytes())
    design=dict(schema_version='gs-refinement-reservation-1',solver='gs',iterations=5000,integration_scheme='pic',collider_basis='pic8',
        cases=[dict(name='baseline',dt_s=1/240,particle_pitch_m=.0025),dict(name='half-timestep',dt_s=1/480,particle_pitch_m=.0025),dict(name='refined-particles',dt_s=1/240,particle_pitch_m=.005/3)],
        specimen_dimensions_m=[.035,.030,.040],mass_kg=.008,young_Pa=50000.,poisson=.3,elastic_yield_Pa=1e6,plastic_yield_Pa=1200.,worlds=3,cycle_duration_s=4.,
        numerical_limits=dict(elastic_residual_abs_lt=.03,plastic_minus_elastic_residual_gt=.05,duplicate_peak_force_relative_lt=.02,refinement_residual_abs_lt=.02,refinement_loading_work_relative_lt=.15),
        scope='Existing numerical acceptance matrix, frozen before this new run. Synthetic assumptions; no empirical or native-room qualification.')
    (out/'design.json').write_text(json.dumps(design,indent=2)+'\n')
    q=dict(status='waiting_for_dependency',scope=__doc__,started_utc=datetime.now(timezone.utc).isoformat(),source_sha256=sources,sdk_expected=execution['sdk_expected'],
        frozen_input_sha256={name:hashlib.sha256((out/name).read_bytes()).hexdigest()for name in('design.json','prior-independent-assessment.json','prior-qualification.json')},
        numerically_qualified=False,integrated_native_instrument=False,empirically_validated=False)
    def save():
        tmp=out/'run.tmp';tmp.write_text(json.dumps(q,indent=2)+'\n');tmp.replace(out/'run.json')
    save()
    try:
        guard(q)
        if a.after_owner_record:
            def observe(value):q['dependency']=value;save()
            wait_for_owner(a.after_owner_record,on_observation=observe)
        guard(q);q['status']='running_owned_matrix';save()
        command=[sys.executable,'-X','faulthandler','-u',str(Path(__file__).resolve()),'--worker','--output',str(out)]
        owner=run_owned(command,out/'matrix-worker',cwd=ROOT);guard(q)
        if owner.get('interruption_signal')or owner.get('termination_signal')or not(out/'matrix/qualification.json').is_file():raise RuntimeError('MPM matrix worker did not leave a complete unsignalled result')
        from labenv.mpm_compression_audit import audit
        result=audit(out/'matrix');(out/'independent-assessment.json').write_text(json.dumps(result,indent=2)+'\n')
        q.update(status='numerically_qualified'if result['numerically_qualified']and owner['returncode']==0 else'completed_not_numerically_qualified',
            numerically_qualified=result['numerically_qualified']and owner['returncode']==0,worker_returncode=owner['returncode'],checks=len(result['checks']))
    except BaseException as exc:q.update(status='failed',error=repr(exc));raise
    finally:q['finished_utc']=datetime.now(timezone.utc).isoformat();save()
    return 0 if q['numerically_qualified']else 1


if __name__=='__main__':raise SystemExit(main())

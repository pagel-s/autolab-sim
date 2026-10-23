"""Physically load one plate and acquire two finite recorded technical scans.

Reference motion and authored incubation; no biological prediction, new reaction
or autonomous repeat decision. Freeze sources before waiting for the GPU queue.
"""
import argparse
from datetime import datetime,timezone
import gzip
import hashlib
import json
from pathlib import Path
import sys
import traceback

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT));sys.path.insert(0,str(ROOT/'scripts'))
from labenv import LabEnvironment,load_scenario
from labenv.biology_optical import optical_sources
from labenv.gpu_lease import GpuLease
from labenv.owned_command import watch_parent,run_owned
from labenv.owned_job_dependency import wait_for_owner


def policy(env):
    def act(**action):
        response=env.step(action)[-1]
        if response['outcome']!='accepted':raise RuntimeError('Optical job action did not complete: '+str(response))
        return response
    obs=env.observe();h=obs['samples'][0]['handle'];loaded=None;act(action='inspect',sample=h)
    for step in obs['task']['steps']:
        if 'capability'in step:
            device=obs['task']['capability_bindings'][step['capability']][0]
            if loaded!=device:
                act(action='pick',sample=h);act(action='place',sample=h,destination=device);loaded=device
            job=act(action='start_job',sample=h,step=step['id'],device=device)['job_id'];act(action='await_job',job=job)
            first=act(action='read_result',job=job)['result']
            if 'groups'in first and first!=act(action='read_result',job=job)['result']:raise RuntimeError('Repeated read_result changed the completed measurement')
        elif step.get('skill')=='place':
            act(action='pick',sample=h);act(action='place',sample=h,destination=obs['samples'][0]['archive_destination'])


def execute_plate(env,out,seed,guard,completed,failed):
    """Persist the physical result before SDK close can terminate the process."""
    try:
        env.reset(seed=seed);policy(env);episode=env.evaluator_report()
        with gzip.open(out/'episode.json.gz','wt')as stream:json.dump(episode,stream,allow_nan=False)
        if not episode['success']:raise RuntimeError('Optical physical workflow incomplete')
        guard();completed()
    except BaseException as exc:
        try:
            with gzip.open(out/'failed-episode.json.gz','wt')as stream:json.dump(env.evaluator_report(),stream,allow_nan=False)
        except Exception as evidence_error:failed(exc,repr(evidence_error))
        else:failed(exc,None)
        raise
    finally:env.close()


def validate_worker(out,run,owner,command):
    if not(owner.get('status')=='exited'and owner.get('returncode')==0 and owner.get('stopped')is True
           and not owner.get('interruption_signal')and owner.get('termination_signal')is None
           and owner.get('command')==command and type(owner.get('owned_pid'))is int and type(owner.get('owned_start_ticks'))is int
           and run.get('status')=='physical_completed_unassessed'and(out/'episode.json.gz').is_file()):
        raise RuntimeError('Owned optical worker did not leave a complete pre-shutdown physical receipt')


def main():
    watch_parent();p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',type=Path,required=True)
    p.add_argument('--after-owner-record',type=Path);p.add_argument('--seed',type=int,default=1403);p.add_argument('--worker',action='store_true',help=argparse.SUPPRESS);a=p.parse_args()
    if a.seed<0:p.error('Nonnegative seed required')
    out=a.output.resolve()
    if a.worker:
        q=json.loads((out/'run.json').read_text());config=json.loads((out/'configuration.json').read_text())
        def save():
            tmp=out/'run.tmp';tmp.write_text(json.dumps(q,indent=2,allow_nan=False)+'\n');tmp.replace(out/'run.json')
        def guard():
            for name,sha in {**q['source_sha256'],**q['input_sha256']}.items():
                if any(hashlib.sha256(path.read_bytes()).hexdigest()!=sha for path in (ROOT/name,out/'frozen'/name)):raise RuntimeError('Frozen optical worker inputs changed')
            if hashlib.sha256((out/'configuration.json').read_bytes()).hexdigest()!=q['effective_configuration_sha256']:raise RuntimeError('Effective optical configuration changed')
        def completed():q.update(status='physical_completed_unassessed',physical_finished_utc=datetime.now(timezone.utc).isoformat());save()
        def failed(exc,evidence_error):q.update(status='failed',error=repr(exc),partial_evidence_error=evidence_error);save()
        try:
            guard();q['status']='waiting_for_gpu';save()
            with GpuLease.from_environment(ROOT/'reports/.lab-gpu-owner.lock')as lease:
                guard();q.update(status='running_physical',gpu_lease=lease.metadata(),physical_worker_pid=__import__('os').getpid());save()
                from labenv.biology_backend import BiologyBackend
                env=LabEnvironment(config,BiologyBackend(render_dir=out/'frames'))
                execute_plate(env,out,q['seed'],guard,completed,failed)
        except BaseException as exc:
            if q['status']!='physical_completed_unassessed':failed(exc,q.get('partial_evidence_error'))
            raise
        return 0
    config=load_scenario(ROOT/'configs/biology.optical.environment.json');optical_sources(config['providers'])
    out.mkdir(parents=True,exist_ok=False)
    (out/'configuration.json').write_text(json.dumps(config,indent=2)+'\n')
    names=['scripts/qualify_biology_optical_jobs.py','labenv/biology_optical.py','labenv/biology_optical_audit.py','labenv/biology_acquisition.py',
        'labenv/biology_source_panel.py','labenv/biology_matched_audit.py','labenv/biology_repeat_validation.py','labenv/isaac_backend.py',
        'labenv/biology_backend.py','labenv/environment.py','labenv/scenario.py','scripts/workflow_runtime.py','scripts/recorded_biology.py',
        'scripts/recorded_biology_controls.py','scripts/recorded_materials.py','labenv/gpu_lease.py','labenv/owned_command.py','labenv/owned_job_dependency.py']
    paths=[ROOT/name for name in names]
    inputs=[ROOT/'configs'/name for name in ('biology.optical.environment.json','biology.matched-panels.json','biology.layout.json','devices.json','biology.motion.json')]
    inputs.extend((ROOT/'assets').glob('*.usda'))
    catalog=json.loads((ROOT/'configs/biology.matched-panels.json').read_text())
    panel_name=config['providers']['read_first']['panel'];selected=next(s for c in catalog['cohorts']for s in [c['conditioning'],*c['comparisons']]if s['panel']==panel_name)
    inputs.extend(ROOT/'.cache/active_learning_cell_free'/s['member']for s in (selected,catalog['acquisitions'][selected['source_plate']],catalog['role_source']))
    def snapshot(path):
        name=str(path.relative_to(ROOT));dest=out/'frozen'/name;dest.parent.mkdir(parents=True,exist_ok=True);raw=path.read_bytes();dest.write_bytes(raw)
        return name,hashlib.sha256(raw).hexdigest()
    q=dict(status='frozen',scope=__doc__,started_utc=datetime.now(timezone.utc).isoformat(),coordinator_pid=__import__('os').getpid(),seed=a.seed,
           empirically_validated=False,new_biological_experiments=0,source_sha256=dict(snapshot(path)for path in paths),input_sha256=dict(snapshot(path)for path in inputs),
           effective_configuration_sha256=hashlib.sha256((out/'configuration.json').read_bytes()).hexdigest())
    def save():
        path=out/'run.tmp';path.write_text(json.dumps(q,indent=2,allow_nan=False)+'\n');path.replace(out/'run.json')
    def guard():
        for name,sha in {**q['source_sha256'],**q['input_sha256']}.items():
            if any(hashlib.sha256(path.read_bytes()).hexdigest()!=sha for path in (ROOT/name,out/'frozen'/name)):raise RuntimeError('Optical job sources or frozen inputs changed')
        if hashlib.sha256((out/'configuration.json').read_bytes()).hexdigest()!=q['effective_configuration_sha256']:raise RuntimeError('Effective optical configuration changed')
    save()
    try:
        if a.after_owner_record:
            q['status']='waiting_for_dependency';save()
            def observe(value):q['dependency']=value;save()
            wait_for_owner(a.after_owner_record,on_observation=observe)
        guard();q['status']='starting_owned_physical_worker';save()
        command=[sys.executable,'-X','faulthandler','-u',str(Path(__file__).resolve()),'--worker','--output',str(out)]
        owner=run_owned(command,out/'physical-worker',cwd=ROOT)
        q=json.loads((out/'run.json').read_text());validate_worker(out,q,owner,command);guard()
        q.update(finished_utc=datetime.now(timezone.utc).isoformat(),physical_worker_owner='physical-worker/owner.json');save()
    except BaseException as exc:
        q.update(status='failed',error=repr(exc),traceback=traceback.format_exc(),finished_utc=datetime.now(timezone.utc).isoformat());save();raise
    from labenv.biology_optical_audit import audit_run
    result=audit_run(out);(out/'qualification.json').write_text(json.dumps(result,indent=2,allow_nan=False)+'\n')
    print('BIOLOGY OPTICAL JOBS',result['status'],result.get('units'),flush=True)
    return 0 if result['status']=='passed'else 1


if __name__=='__main__':raise SystemExit(main())

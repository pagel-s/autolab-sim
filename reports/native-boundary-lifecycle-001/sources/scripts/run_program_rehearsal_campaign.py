"""Actual local-model conditional-program rehearsal, revision and held-out transfer.

All cases, scenes and sources are frozen before inference. Only an explicit agent
tool choice starts a fresh physical rehearsal. Final evaluation is separate and
never returns observations or scores to the planning agent. No fallback policy,
model replacement, forced rehearsal or comparative-benefit claim is permitted.
"""
import argparse
from datetime import datetime,timezone
import hashlib
import json
import os
from pathlib import Path
import shutil
import sys
from urllib.request import urlopen

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from labenv.owned_command import watch_parent
from labenv.owned_job_dependency import wait_for_owner
from labenv.program_rehearsal_reservation import validate_reservation,public_profiles
from labenv.program_rehearsal_agent import ProgramRehearsalAgent,digest
from labenv.cpu_inference_recording import RecordedCPUModel
from labenv.remote_model import RemoteTextModel
from labenv.scientific_program_assessment import author_bound
from labenv.scientific_program_author import program_task
from labenv.scientific_program_session import execute
from labenv.scientific_program_physical_audit import audit_run
from labenv.room_scientific import public_room_evidence
from labenv.room_worlds import load_bundle

MODEL='qwen3-4b-instruct-cpu-fp32';REVISION='cdbee75f17c01a7cc42f958dc650907174af0554'


def main():
    watch_parent();p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--output',type=Path,required=True)
    p.add_argument('--reservation',type=Path,default=ROOT/'configs/experiments/program-rehearsal-reservation-v2.json')
    p.add_argument('--initial-author-review',type=Path,default=ROOT/'reports/scientific-program-author-review-005')
    p.add_argument('--world-bundle',type=Path,default=ROOT/'reports/native-room-spatial-heterogeneous-001/session/frozen-worlds/worlds.json')
    p.add_argument('--model-owner',type=Path,default=ROOT/'reports/development-owned-cpu-model-002')
    p.add_argument('--model-service',type=Path,default=ROOT/'reports/local-cpu-agent-002')
    p.add_argument('--endpoint',default='http://127.0.0.1:8796/v1')
    p.add_argument('--after-owner-record',type=Path,default=ROOT/'reports/development-owned-qualification-038/launch.json')
    p.add_argument('--predecessor-run',type=Path,default=ROOT/'reports/native-room-model-program-001')
    a=p.parse_args();out=a.output.resolve();out.mkdir(parents=True,exist_ok=False);frozen=out/'frozen';frozen.mkdir()
    reservation=validate_reservation(json.loads(a.reservation.read_text()))
    for old in sorted((ROOT/'configs/experiments').glob('*.json')):
        data=json.loads(old.read_text())
        if data.get('schema_version')=='native-physical-cases-1':validate_reservation(reservation,data)
    initial_review=json.loads((a.initial_author_review/'audit.json').read_text())
    if not author_bound(ROOT,a.initial_author_review,initial_review):raise ValueError('An independently verified actual-model initial program is required')
    initial=json.loads((a.initial_author_review/'author/program.json').read_text())
    shutil.copytree(a.initial_author_review,frozen/'initial-author-review')
    (frozen/'reservation.json').write_bytes(a.reservation.read_bytes())
    bank=frozen/'cases';bank.mkdir()
    for row in reservation['profiles']:
        (bank/(row['public']['id']+'.json')).write_text(json.dumps(row['cases'],indent=2)+'\n')
    (bank/'evaluation.json').write_text(json.dumps(reservation['evaluation']['cases'],indent=2)+'\n')
    bundle=load_bundle(a.world_bundle,4);shutil.copytree(a.world_bundle.resolve().parent,frozen/'worlds')
    task=program_task(bundle['networks'][0]);(frozen/'task.json').write_text(json.dumps(task,indent=2)+'\n')
    model_record=json.loads((a.model_owner/'launch.json').read_text());model_job=model_record['jobs'][0]
    child_record=json.loads((a.model_owner/'command/owner.json').read_text())
    def identity(pid,ticks,command):
        proc=Path('/proc')/str(pid);fields=(proc/'stat').read_text().rsplit(')',1)[1].split();argv=[v.decode()for v in(proc/'cmdline').read_bytes().split(b'\0')if v]
        if int(fields[19])!=ticks or argv!=command or fields[0]=='Z':raise RuntimeError('CPU model owner generation changed')
    def verify_model():
        identity(model_job['pid'],model_job['start_ticks'],model_job['command'])
        identity(child_record['owned_pid'],child_record['owned_start_ticks'],child_record['command'])
    verify_model()
    with urlopen(a.endpoint.removesuffix('/v1')+'/health',timeout=10)as response:health=json.load(response)
    if(health.get('status')!='ready'or health.get('model')!=MODEL or health.get('revision')!=REVISION
        or health.get('tensor_devices')!=['cpu']or health.get('parameter_dtypes')!=['torch.float32']
        or health.get('pid')!=child_record['owned_pid']or health.get('cuda_initialized')is not False):raise ValueError('Exact owned CPU FP32 deployment required')
    for name,raw in [('model-health.json',json.dumps(health,indent=2).encode()),('model-launch.json',(a.model_owner/'launch.json').read_bytes()),('model-child.json',(a.model_owner/'command/owner.json').read_bytes())]:
        (frozen/name).write_bytes(raw)
    shutil.copytree(a.model_service/'sources',frozen/'model-service-sources')
    source_names=['program_rehearsal_reservation.py','program_rehearsal_agent.py','cpu_inference_recording.py',
        'scientific_program.py','scientific_program_session.py','scientific_program_client.py','scientific_program_audit.py','scientific_program_physical_audit.py',
        'scientific_program_assessment.py','scientific_program_author_audit.py','scientific_program_author.py','scientific_program_format.py',
        'room_revision_context.py','room_revision_split.py','room_plan_audit.py','room_agent.py','room_device_contracts.py','room_planning.py',
        'native_session_client.py','native_session_control.py','native_control.py','native_control_audit.py','native_support_audit.py',
        'room_worlds.py','room_scientific.py','native_scientific_plan.py','remote_model.py','model_choice.py','gpu_lease.py','owned_command.py','owned_job_dependency.py']
    native=json.loads((ROOT/'reports/native-room-probe-transfer-003/execution/session/physical/qualification.json').read_text())
    paths={Path(__file__),*(ROOT/'labenv'/name for name in source_names)}
    for name in native['source_sha256']:
        candidates=[path for path in(ROOT/name,ROOT/'labenv'/name,ROOT/'scripts'/name)if path.is_file()]
        if len(candidates)!=1:raise ValueError('Ambiguous native execution source path')
        paths.add(candidates[0])
    sources={}
    for path in sorted(paths):
        rel=str(path.relative_to(ROOT));target=out/'sources'/rel;target.parent.mkdir(parents=True,exist_ok=True);raw=path.read_bytes();target.write_bytes(raw);sources[rel]=hashlib.sha256(raw).hexdigest()
    files={str(path.relative_to(out)):hashlib.sha256(path.read_bytes()).hexdigest()for path in frozen.rglob('*')if path.is_file()}
    report=dict(status='frozen_before_inference',schema_version='program-rehearsal-campaign-1',scope=__doc__,started_utc=datetime.now(timezone.utc).isoformat(),
        coordinator_pid=os.getpid(),model=MODEL,model_revision=REVISION,local_models_only=True,source_sha256=sources,frozen_input_sha256=files,
        phases=[],evaluation_cases_passed_to_model=False,scientific_scores_passed_to_model=False,comparative_rehearsal_benefit_established=False,
        physical_qualification=False,empirically_validated=False)
    def save():
        temp=out/'campaign.tmp';temp.write_text(json.dumps(report,indent=2,allow_nan=False)+'\n');temp.replace(out/'campaign.json')
    def guard():
        verify_model()
        if any(hashlib.sha256((ROOT/name).read_bytes()).hexdigest()!=sha for name,sha in sources.items()):raise RuntimeError('Queued/running campaign source changed')
        if any(hashlib.sha256((out/name).read_bytes()).hexdigest()!=sha for name,sha in files.items()):raise RuntimeError('Frozen campaign scene/case/input changed')
    queued=False
    def await_queue():
        nonlocal queued
        if queued:return
        report['status']='waiting_for_physical_queue';save()
        def observe(value):report['dependency']=value;save()
        wait_for_owner(a.after_owner_record,on_observation=observe)
        previous=json.loads((a.predecessor_run/'run.json').read_text())
        if previous.get('status')!='executed'or previous.get('physical_qualification')is not True:
            raise ValueError('Predecessor native program execution integrity must pass; scientific success is separate')
        assessment=audit_run(a.predecessor_run/'execution')
        (out/'predecessor-program-audit.json').write_text(json.dumps(assessment,indent=2)+'\n')
        if not assessment['execution_integrity_passed']:raise ValueError('Predecessor physical/causal evidence no longer passes independent assessment')
        guard();queued=True
    def physical(program,case_path,name,role):
        guard();row=dict(name=name,role=role,status='waiting',program_sha256=digest(program),cases_sha256=hashlib.sha256(case_path.read_bytes()).hexdigest())
        report['phases'].append(row);save();await_queue();row['status']='executing';report['status']='physical_execution';save()
        execute(out/name,program,case_path,frozen/'worlds'/a.world_bundle.name,origin='model_authored',cameras=True)
        guard();assessment=audit_run(out/name);(out/name/'program-audit.json').write_text(json.dumps(assessment,indent=2)+'\n')
        if not assessment['execution_integrity_passed']:raise RuntimeError('Independent native physical/causal qualification failed; no repaired execution is substituted')
        body=json.loads((out/name/'session/physical/qualification.json').read_text());public=public_room_evidence(body)
        (out/name/'public-observations.json').write_text(json.dumps(public,indent=2)+'\n')
        row.update(status='completed',physical_execution_qualified=True,physics_steps=body['steps'],
            scientific_valid_episodes=assessment['scientific_valid_episodes'],scientific_invalid_episodes=assessment['scientific_invalid_episodes'],scientific_unscored_episodes=assessment['scientific_unscored_episodes'])
        report['status']='planning';save();return public
    def rehearse(program,profile,iteration):
        if profile not in{r['public']['id']for r in reservation['profiles']}:raise ValueError('Unknown frozen rehearsal profile')
        return physical(program,bank/(profile+'.json'),f'rehearsal-{iteration:03d}','development_rehearsal')
    save()
    try:
        guard();model=RecordedCPUModel(RemoteTextModel(a.endpoint,MODEL,key_environment='AUTOLAB_LOCAL_NO_KEY',timeout=1800),a.model_service,out/'model-wire',guard)
        agent=ProgramRehearsalAgent(model,out/'agent.json',task,initial,public_profiles(reservation),rehearse)
        report['status']='planning';save();final=agent.run();(out/'final-program.json').write_text(json.dumps(final,indent=2)+'\n')
        # Evaluation happens after the planning agent has ended. Its public record
        # is retained for operators, and never re-enters this agent's context.
        physical(final,bank/'evaluation.json','final-execution','evaluation')
        guard();report.update(status='completed',physical_phases_qualified=True,rehearsals_requested=len(agent.report['rehearsals']),program_changed=final!=initial,
            final_program_sha256=digest(final),model_calls=len(model.records),evaluation_finished_after_agent_finalization=True)
    except BaseException as exc:report.update(status='failed',error=repr(exc));raise
    finally:report['finished_utc']=datetime.now(timezone.utc).isoformat();save()


if __name__=='__main__':main()

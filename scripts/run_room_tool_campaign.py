"""Actual local-model procedure tools, optional full-room rehearsal and transfer.

The model authors every procedure command, chooses whether to rehearse and may
request individual public development-room records before authoring its revision.
Final frozen cases, scores and simulator truth never enter model prompts.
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
from labenv.gpu_lease import GpuLease,watch_owning_parent
from labenv.native_scientific_plan import validate_physical_cases
from labenv.owned_job_dependency import wait_for_owner
from labenv.owned_local_model import OwnedLocalModel
from labenv.remote_model import RemoteTextModel
from labenv.room_agent_audit import task_outcomes
from labenv.room_rehearsal_author import RoomProcedureAuthor,planning_task
from labenv.room_rehearsal_session import execute
from labenv.room_worlds import freeze_bundle,load_bundle
from scripts.run_native_session_agents import CHECKPOINTS
from scripts.run_room_session_agents import qualified_bundle
from labenv.room_decision_workspace import PRESENTATIONS


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',type=Path,required=True);p.add_argument('--bundle',type=Path,required=True)
    p.add_argument('--require-episode-qualification',type=Path,default=ROOT/'reports/native-room-episodes-001')
    p.add_argument('--after-owner-record',type=Path);p.add_argument('--checkpoint',choices=CHECKPOINTS,default='14b');p.add_argument('--model-port',type=int,default=8790)
    p.add_argument('--development-cases',type=Path,default=ROOT/'configs/experiments/room-tools-development.json')
    p.add_argument('--public-presentation',choices=PRESENTATIONS,default='structured-json-1')
    p.add_argument('--thinking',action='store_true',help='Explicit cached local reasoning mode with declared expanded authoring token budgets')
    p.add_argument('--evaluation-cases',type=Path,default=ROOT/'configs/experiments/room-tools-evaluation.json');a=p.parse_args()
    if not 1<=a.model_port<=65535:p.error('Valid local model port required')
    bundle=load_bundle(a.bundle);count=len(bundle['networks']);task=planning_task(bundle['networks'][0],presentation=a.public_presentation)
    if not all(planning_task(n,presentation=a.public_presentation)==task for n in bundle['networks']):p.error('Common public device capability contract required')
    cases={label:json.loads(path.read_text()) for label,path in [('development',a.development_cases),('evaluation',a.evaluation_cases)]}
    for label,data in cases.items():
        validate_physical_cases(data,count)
        if data['split']!=label:p.error('Correct independent development/evaluation split required')
    if {c['id'] for c in cases['development']['cases']}&{c['id'] for c in cases['evaluation']['cases']}:p.error('Disjoint physical case identities required')
    out=a.output.resolve();out.mkdir(parents=True,exist_ok=False);freeze_bundle(a.bundle,out/'frozen-worlds')
    (out/'public-task.json').write_text(json.dumps(task,indent=2)+'\n')
    for label,data in cases.items():(out/f'frozen-{label}-cases.json').write_text(json.dumps(data,indent=2)+'\n')
    frozen=[out/'frozen-worlds/worlds.json',*(out/'frozen-worlds'/n for n in bundle['manifest']['files_sha256']),*(out/f'frozen-{label}-cases.json' for label in cases)]
    names=('room_rehearsal_author.py','room_rehearsal_session.py','room_decision_workspace.py','room_rehearsal_tool_audit.py','room_plan_session.py','room_agent_audit.py','room_agent.py','native_agent.py','room_planning.py','room_plan_audit.py','room_episode_audit.py','room_scientific.py','room_worlds.py','native_control_audit.py','native_scientific_plan.py','native_support_audit.py','spatial_fem.py','architected_geometry.py','owned_local_model.py','remote_model.py','owned_job_dependency.py','model_choice.py','choice_reasoning.py','gpu_lease.py')
    names=(*names,'room_draft_contract.py','room_draft_revision.py','room_device_contracts.py')
    sources=[Path(__file__),*(ROOT/'labenv'/n for n in names),*(ROOT/'scripts'/n for n in ('run_room_session_agents.py','run_native_session_agents.py','serve_local_quantized_agent.py','audit_room_world_scene.py'))]
    for s in sources:(out/s.name).write_bytes(s.read_bytes())
    model,_,revision=CHECKPOINTS[a.checkpoint]
    report=dict(status='waiting_for_dependency' if a.after_owner_record else 'validating_physical_gate',profile='room_tool_campaign',initial_proposal_model_authored=True,coordinator_pid=os.getpid(),started_utc=datetime.now(timezone.utc).isoformat(),
        model=model,model_revision=revision,local_models_only=True,bundle_sha256=bundle['sha256'],phases=[],scope=__doc__,public_presentation=a.public_presentation,thinking=a.thinking,
        frozen_inputs_sha256={str(f.relative_to(out)):hashlib.sha256(f.read_bytes()).hexdigest() for f in frozen},
        source_sha256={s.name:hashlib.sha256(s.read_bytes()).hexdigest() for s in sources})
    def save():
        temp=out/'campaign.tmp';temp.write_text(json.dumps(report,indent=2)+'\n');temp.replace(out/'campaign.json')
    def interrupted(signum,_frame):report['interruption_signal']=signum;raise KeyboardInterrupt('Owned room tool campaign interrupted')
    signal.signal(signal.SIGINT,interrupted);signal.signal(signal.SIGTERM,interrupted);watch_owning_parent();save()
    lease=GpuLease.from_environment(ROOT/'reports/.lab-gpu-owner.lock',legacy_flock=True)
    def guard():
        if any(hashlib.sha256(s.read_bytes()).hexdigest()!=report['source_sha256'][s.name] for s in sources):raise RuntimeError('Campaign sources changed while queued or executing')
        if any(hashlib.sha256((out/name).read_bytes()).hexdigest()!=digest for name,digest in report['frozen_inputs_sha256'].items()):raise RuntimeError('Frozen campaign scenes or cases changed')
        _,digest=qualified_bundle(out/'frozen-worlds/worlds.json',a.require_episode_qualification)
        if digest!=report['qualification_gate_sha256']:raise RuntimeError('Physical qualification changed after campaign freeze')
    def phase(name):
        guard();row=dict(name=name,started_utc=datetime.now(timezone.utc).isoformat());report['phases'].append(row);save();return row
    def end(row):row.update(status='completed',finished_utc=datetime.now(timezone.utc).isoformat());save()
    def planning(name,previous=None,public=None):
        row=phase(name);folder=out/name;folder.mkdir()
        with OwnedLocalModel(out/(name+'-model'),lease,checkpoint=a.checkpoint,port=a.model_port,thinking=a.thinking) as owned:
            row['owned_model_pid']=owned.process.pid;save()
            author=RoomProcedureAuthor(RemoteTextModel(f'http://127.0.0.1:{a.model_port}/v1',model,key_environment='AUTOLAB_LOCAL_NO_KEY'),folder/'author.json',task,previous=previous,rehearsal=public,presentation=a.public_presentation,inference_budget='reasoned'if a.thinking else'standard')
            plan=author.run();requested=author.request_rehearsal(plan) if previous is None else False
        end(row);return plan,requested
    def physical(name,plan,split):
        row=phase(name);result=execute(out/name,plan,out/f'frozen-{split}-cases.json',out/'frozen-worlds/worlds.json')
        row['science_summary']={k:result[k] for k in ('scientific_valid_episodes','scientific_invalid_episodes','scientific_unscored_episodes')};end(row);return result
    try:
        if a.after_owner_record:
            def observed(value):report['dependency']=value;save()
            wait_for_owner(a.after_owner_record,on_observation=observed)
        report['status']='validating_physical_gate';save()
        _,digest=qualified_bundle(out/'frozen-worlds/worlds.json',a.require_episode_qualification)
        gate=(a.require_episode_qualification/'room-episode-audit.json').read_bytes()
        if hashlib.sha256(gate).hexdigest()!=digest:raise RuntimeError('Physical gate changed before snapshot')
        (out/'frozen-qualification-gate.json').write_bytes(gate);report['qualification_gate_sha256']=digest
        report['status']='waiting_for_gpu_lease';save();lease.acquire();guard();report.update(status='running',gpu_lease=lease.metadata());save()
        initial,requested=planning('initial-planning');chosen=initial;report['rehearsal_requested']=requested;save()
        if requested:
            physical('development-rehearsal',chosen,'development');public=json.loads((out/'development-rehearsal/public-observations.json').read_text())
            chosen,_=planning('revised-planning',initial,public)
        final=physical('final-execution',chosen,'evaluation');guard()
        report.update(status='completed',procedure_changed=chosen!=initial,task_outcomes=task_outcomes(json.loads((out/'final-execution/session/physical/qualification.json').read_text())),
            final_summary={k:final[k] for k in ('scientific_valid_episodes','scientific_invalid_episodes','scientific_unscored_episodes')})
    except BaseException as exc:report.update(status='failed',error=repr(exc),traceback=traceback.format_exc());save();raise
    finally:report['finished_utc']=datetime.now(timezone.utc).isoformat();save();lease.close()
    from labenv.room_rehearsal_tool_audit import write_audit
    result=write_audit(out);print('ROOM TOOL CAMPAIGN',result['status'],result['task_valid_episodes'],'task-valid final experiments',flush=True)
    if not result['execution_integrity_passed']:raise RuntimeError('Independent room tool campaign audit failed')


if __name__=='__main__':main()

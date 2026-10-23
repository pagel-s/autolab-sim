"""Run a cached local model on the new public workspace without physical rollout.

This is developmental interface evidence. Actor observations are fixed records
from earlier unsuccessful episodes, not new interactive trajectories or held-out
agent-performance evaluation. No SDK import or license acceptance is performed.
"""
import argparse
from collections import Counter
from copy import deepcopy
from datetime import datetime,timezone
import hashlib
import json
import os
from pathlib import Path
import signal
import sys

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from labenv.gpu_lease import GpuLease
from labenv.owned_local_model import OwnedLocalModel
from labenv.remote_model import RemoteTextModel
from labenv.room_agent import NativeRoomScientificAgent,command_menu,public_messages,room_task
from labenv.room_agent_audit import request_identity
from labenv.room_rehearsal_author import RoomProcedureAuthor,planning_task
from labenv.room_rehearsal_tool_audit import assess_author
from scripts.run_native_session_agents import CHECKPOINTS
from labenv.room_decision_workspace import PRESENTATIONS
from labenv.room_revision_context import load_revision_context
from labenv.native_scientific_plan import validate_physical_cases
from labenv.room_revision_split import ROLES,validate_origin,validate_transfer
from labenv.owned_command import watch_parent
from labenv.owned_job_dependency import wait_for_owner


def main():
    watch_parent()
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',type=Path,required=True)
    p.add_argument('--checkpoint',choices=CHECKPOINTS,default='14b');p.add_argument('--model-port',type=int,default=8790)
    p.add_argument('--public-presentation',choices=PRESENTATIONS[1:],default='evidence-ledger-2')
    p.add_argument('--revision-from',type=Path,help='Completed audited physical phase supplying its original plan and fixed public records; no new physical execution')
    p.add_argument('--reserve-evaluation-cases',type=Path,help='Freeze separate cases before inference for subsequent unchanged-plan transfer; never supplied to the model')
    p.add_argument('--revision-evidence-role',choices=ROLES,default='development',help='Explicitly disclose reuse of a revealed earlier evaluation as developmental evidence; its original split is preserved')
    p.add_argument('--after-owner-record',type=Path,help='Wait for this exact prior process generation before taking the GPU lease')
    p.add_argument('--thinking',action='store_true',help='Explicit local reasoning mode and larger declared authoring token budgets; costs remain recorded')
    a=p.parse_args()
    if not 1<=a.model_port<=65535:p.error('Valid localhost port required')
    if a.revision_evidence_role!='development'and not a.revision_from:p.error('Revealed evaluation role needs an explicit stopped revision phase')
    out=a.output.resolve();out.mkdir(parents=True,exist_ok=False)
    names=('room_decision_workspace.py','room_rehearsal_author.py','room_rehearsal_tool_audit.py','room_agent.py','room_agent_audit.py','native_agent.py','room_planning.py','room_scientific.py','native_control_audit.py','model_choice.py','remote_model.py','owned_local_model.py','choice_reasoning.py','gpu_lease.py')
    names=(*names,'room_draft_contract.py','room_draft_revision.py','room_revision_context.py','room_device_contracts.py','native_scientific_plan.py','room_worlds.py','room_architectures.py','architected_geometry.py')
    names=(*names,'room_revision_split.py','owned_command.py','owned_job_dependency.py')
    sources=[Path(__file__),*(ROOT/'labenv'/n for n in names),ROOT/'scripts/serve_local_quantized_agent.py',ROOT/'scripts/run_native_session_agents.py']
    for source in sources:(out/source.name).write_bytes(source.read_bytes())
    model,_,revision=CHECKPOINTS[a.checkpoint]
    report=dict(status='preparing',scope=__doc__,started_utc=datetime.now(timezone.utc).isoformat(),model=model,model_revision=revision,
        local_models_only=True,public_presentation=a.public_presentation,physical_execution=False,scientific_task_completion_evaluated=False,
        coordinator_pid=os.getpid(),thinking=a.thinking,source_sha256={s.name:hashlib.sha256(s.read_bytes()).hexdigest() for s in sources},input_sha256={},replay_cases=[],frozen_probe_inputs_sha256={})
    def save():
        tmp=out/'probe.tmp';tmp.write_text(json.dumps(report,indent=2)+'\n');tmp.replace(out/'probe.json')
    def guard():
        if any(hashlib.sha256(s.read_bytes()).hexdigest()!=report['source_sha256'][s.name] for s in sources):raise RuntimeError('Probe sources changed')
        if any(hashlib.sha256((ROOT/name).read_bytes()).hexdigest()!=sha for name,sha in report['input_sha256'].items()):raise RuntimeError('Original probe inputs changed while queued or executing')
        if any(hashlib.sha256((out/name).read_bytes()).hexdigest()!=sha for name,sha in report['frozen_probe_inputs_sha256'].items()):raise RuntimeError('Frozen revision inputs changed')
    def stop(signum,_frame):raise KeyboardInterrupt(f'Owned workspace probe interrupted {signum}')
    signal.signal(signal.SIGINT,stop);signal.signal(signal.SIGTERM,stop)
    base=ROOT/'reports/native-room-model-episodes-001'
    network_base=base/'session/frozen-worlds'
    # Fixed before inference: initial placement, after first refusal, repeated
    # refusal and the final decision in each other world. Never select by response.
    for world,index in [(0,0),(0,3),(0,11),(1,11),(2,11),(3,11)]:
        source=base/f'agent-world-{world}-epoch-0.json';network=network_base/f'world-{world}/station-network.json'
        original=json.loads(source.read_text());row=original['decisions'][index]
        case=dict(id=f'world-{world}-decision-{index}',observation=deepcopy(row['observation']),
            public_task=room_task(json.loads(network.read_text())),historical_command=deepcopy(row['command']))
        report['replay_cases'].append(case)
        for f in (source,network):report['input_sha256'][str(f.relative_to(ROOT))]=hashlib.sha256(f.read_bytes()).hexdigest()
    network=json.loads((network_base/'world-0/station-network.json').read_text())
    context=None;source_cases=None
    if a.revision_from:
        try:
            context=load_revision_context(a.revision_from,ROOT);network=context['network'];report['input_sha256'].update(context['input_sha256'])
            source_cases=json.loads((ROOT/context['source_phase']/'session/physical/qualification.json').read_text())['physical_cases']
            validate_origin(source_cases,a.revision_evidence_role)
            names=dict(previous_plan='frozen-revision-plan.json',public_rehearsal='frozen-revision-public.json',network='frozen-author-network.json')
            for key,value in (('previous_plan',context['previous']),('public_rehearsal',context['rehearsal']),('network',network)):
                target=out/names[key];target.write_text(json.dumps(value,indent=2)+'\n');report['frozen_probe_inputs_sha256'][names[key]]=hashlib.sha256(target.read_bytes()).hexdigest()
            report['revision_context']=dict(source_phase=context['source_phase'],evidence_role=a.revision_evidence_role,preserved_source_split=source_cases['split'],**names)
        except BaseException as exc:report.update(status='failed',error=repr(exc));save();raise
    if a.reserve_evaluation_cases:
        try:
            source=a.reserve_evaluation_cases.resolve()
            if not source.is_relative_to(ROOT):raise ValueError('Reserved evaluation cases must belong to the repository')
            raw=source.read_bytes();reserved=json.loads(raw)
            count=len(context['rehearsal']['worlds'])if context else 1+max(case['observation']['id']for case in report['replay_cases'])
            validate_physical_cases(reserved,count)
            if reserved['split']!='evaluation':raise ValueError('Reserved cases must use the evaluation split')
            if context:
                report['case_lineage']=validate_transfer(source_cases,reserved,a.revision_evidence_role)
            name='frozen-reserved-evaluation-cases.json';(out/name).write_bytes(raw)
            report['input_sha256'][str(source.relative_to(ROOT))]=hashlib.sha256(raw).hexdigest()
            report['frozen_probe_inputs_sha256'][name]=hashlib.sha256(raw).hexdigest()
            report['reserved_evaluation']=dict(source=str(source.relative_to(ROOT)),snapshot=name,passed_to_model=False)
        except BaseException as exc:report.update(status='failed',error=repr(exc));save();raise
    save();expected=[];checks=[]
    lease=GpuLease(ROOT/'reports/.lab-gpu-owner.lock')
    try:
        if a.after_owner_record:
            report['status']='waiting_for_dependency';save()
            def observed(value):report['dependency']=value;save()
            wait_for_owner(a.after_owner_record,on_observation=observed)
        report['status']='waiting_for_gpu';save();lease.acquire();guard();report.update(status='running',gpu_lease=lease.metadata());save()
        with OwnedLocalModel(out/'model',lease,checkpoint=a.checkpoint,port=a.model_port,thinking=a.thinking) as owned:
            report['owned_model_pid']=owned.process.pid;save()
            remote=RemoteTextModel(f'http://127.0.0.1:{a.model_port}/v1',model,key_environment='AUTOLAB_LOCAL_NO_KEY')
            author=RoomProcedureAuthor(remote,out/'author.json',planning_task(network,presentation=a.public_presentation),presentation=a.public_presentation,inference_budget='reasoned'if a.thinking else'standard',
                **(dict(previous=context['previous'],rehearsal=context['rehearsal'])if context else {}))
            try:
                plan=author.run();requested=author.request_rehearsal(plan)if context is None else False
                report.update(authorship_status='authored',plan=plan,rehearsal_requested=requested)
            except ValueError as exc:report.update(authorship_status='failed',authorship_error=repr(exc))
            author_record=json.loads((out/'author.json').read_text())
            if report['authorship_status']=='authored':
                rows,_=assess_author(author_record,planning_task(network,presentation=a.public_presentation),model,
                    **(dict(previous=context['previous'],rehearsal=context['rehearsal'])if context else {}));checks.extend(rows)
            for row in [*author_record['decisions'],*([author_record['rehearsal_choice']] if 'rehearsal_choice'in author_record else [])]:
                expected.extend(request_identity(call,model) for call in row.get('calls',[]) if call.get('status')=='completed')
            save()
            for case in report['replay_cases']:
                world=case['observation']['id'];path=out/(case['id']+'.json')
                agent=NativeRoomScientificAgent(remote,revision,world,path,network=json.loads((network_base/f'world-{world}/station-network.json').read_text()),presentation=a.public_presentation)
                case['selected_command']=agent.act(deepcopy(case['observation']))
                record=json.loads(path.read_text());row=record['decisions'][0]
                menu=command_menu(case['public_task'],world,case['observation']['revision'])
                messages=public_messages(case['observation'],case['public_task'],menu,[],presentation=a.public_presentation)
                # Check the actual base context; the full wire identity below binds
                # appended explanation and syntax requests as actually served.
                checks.append(dict(name=case['id']+'_exact_released_context_and_unmasked_choices',passed=row['observation']==case['observation'] and row['choices']==menu and row['calls'][0]['messages'][:len(messages)]==messages))
                expected.extend(request_identity(call,model) for call in row['calls']);save()
            guard()
        runtime=json.loads((out/'model/service/runtime.json').read_text());owner=json.loads((out/'model/owner.json').read_text())
        served=[json.loads(line) for line in (out/'model/service/calls.jsonl').read_text().splitlines()]
        actual=[(c['request_sha256'],c['request_messages_sha256'],c['response'],c['usage']['prompt_tokens'],c['usage']['completion_tokens']) for c in served]
        checks.append(dict(name='every_actual_wire_call_response_and_usage_bound',passed=Counter(actual)==Counter(expected) and len(actual)==runtime['calls']>0))
        checks.append(dict(name='pinned_local_model_owned_and_stopped',passed=owner['status']=='stopped' and owner['shutdown']['stopped']is True and runtime['status']=='stopped' and runtime['model']==model and runtime['revision']==revision))
        checks.append(dict(name='original_replay_inputs_unchanged',passed=all(hashlib.sha256((ROOT/name).read_bytes()).hexdigest()==sha for name,sha in report['input_sha256'].items())))
        report.update(status='executed' if all(c['passed'] for c in checks) else 'integrity_failed',checks=checks,
            cost=dict(calls=len(served),input_tokens=sum(c['usage']['prompt_tokens'] for c in served),output_tokens=sum(c['usage']['completion_tokens'] for c in served),generation_seconds=sum(c['seconds'] for c in served)),
            limits=['Historical public-record probes do not establish interactive recovery or new physical task success.','Authored procedures must still be physically rehearsed and independently evaluated.','Developmental prompt revision is not a matched or held-out comparison.'])
    except BaseException as exc:report.update(status='failed',error=repr(exc));raise
    finally:report['finished_utc']=datetime.now(timezone.utc).isoformat();save();lease.close()
    print('PUBLIC WORKSPACE',report['status'],report['authorship_status'],report['cost'],flush=True)
    if report['status']!='executed':raise RuntimeError('Interface probe integrity failed')


if __name__=='__main__':main()

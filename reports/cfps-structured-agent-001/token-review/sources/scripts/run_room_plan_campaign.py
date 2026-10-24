"""Local-model planning and optional rehearsal in furnished 3D-material labs.

One shared model-authored procedure, independent native worlds, bounded reference
robot skills. Rehearsal is the model's choice; only public development observations
reach revision. No retry, repaired commands, score feedback or fallback model.
"""
import argparse
from datetime import datetime,timezone
import hashlib
import json
import os
from pathlib import Path
import signal
import sys

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from labenv.gpu_lease import GpuLease
from labenv.native_scientific_plan import validate_physical_cases
from labenv.owned_local_model import OwnedLocalModel
from labenv.remote_model import RemoteTextModel
from labenv.room_plan_session import execute
from labenv.room_planning import public_task,planning_messages,query_plan
from labenv.room_scientific import validate_room_network
from labenv.room_plan_campaign_audit import task_outcomes
from scripts.run_native_session_agents import CHECKPOINTS


def qualified_room(room,qualification):
    """The selected scene must be the scene that actually completed its audit."""
    room=Path(room).resolve();qualification=Path(qualification).resolve()
    audit=json.loads((qualification/'spatial-room-audit.json').read_text())
    if audit.get('status')!='passed' or not audit.get('checks') or not all(c['passed'] for c in audit['checks']):raise ValueError('Passed complete native room qualification required')
    for name,digest in audit.get('input_sha256',{}).items():
        path=(qualification/name).resolve()
        if not path.is_relative_to(qualification) or hashlib.sha256(path.read_bytes()).hexdigest()!=digest:raise ValueError('Changed room qualification evidence')
    owner=json.loads((qualification/'session/session.json').read_text())
    if audit.get('requested_stage')!='workflow' or audit.get('scientific_valid_episodes',0)<2:raise ValueError('Complete two-room workflow qualification required')
    for source,frozen in [('native-room.usdc','frozen-template.usdc'),('station-network.json','frozen-station-network.json')]:
        if hashlib.sha256((room/source).read_bytes()).hexdigest()!=owner['scene_input_sha256'][frozen]:raise ValueError('Selected room differs from physically qualified scene')
    return validate_room_network(json.loads((room/'station-network.json').read_text()))


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',type=Path,required=True)
    p.add_argument('--checkpoint',choices=CHECKPOINTS,default='4b');p.add_argument('--model-port',type=int,default=8790)
    p.add_argument('--development-room',type=Path,default=ROOT/'reports/native-detailed-room-template-003')
    p.add_argument('--final-room',type=Path,default=ROOT/'reports/native-room-variant-distributed-template-004')
    p.add_argument('--development-qualification',type=Path,default=ROOT/'reports/native-room-spatial-detailed-001')
    p.add_argument('--final-qualification',type=Path,default=ROOT/'reports/native-room-spatial-variant-distributed-001')
    p.add_argument('--development-cases',type=Path,default=ROOT/'configs/experiments/room-plan-development.json')
    p.add_argument('--final-cases',type=Path,default=ROOT/'configs/experiments/room-plan-evaluation.json')
    args=p.parse_args()
    if not 1<=args.model_port<=65535:p.error('Valid local model port required')
    networks={label:qualified_room(room,qualification) for label,room,qualification in [('development',args.development_room,args.development_qualification),('final',args.final_room,args.final_qualification)]}
    if public_task(networks['development'])!=public_task(networks['final']):p.error('Common public task/capabilities required across layouts')
    cases={}
    for label,path in [('development',args.development_cases),('final',args.final_cases)]:
        cases[label]=json.loads(path.read_text());validate_physical_cases(cases[label],len(cases[label]['cases']))
        if cases[label]['split']!=('evaluation' if label=='final' else label) or len(cases[label]['cases'])!=len(networks[label]['spatial_architectures']):p.error('One correctly split case per declared specimen required')
    if set(c['id'] for c in cases['development']['cases']) & set(c['id'] for c in cases['final']['cases']):p.error('Independent development/evaluation identities required')
    output=args.output.resolve();output.mkdir(parents=True,exist_ok=False)
    sources=[Path(__file__),*(ROOT/'labenv'/name for name in ('room_planning.py','room_plan_session.py','room_plan_audit.py','room_plan_campaign_audit.py','room_scientific.py','owned_local_model.py','remote_model.py','gpu_lease.py')),ROOT/'scripts/run_native_session_agents.py']
    for source in sources:(output/source.name).write_bytes(source.read_bytes())
    frozen={}
    for label,room in [('development',args.development_room),('final',args.final_room)]:
        dest=output/f'frozen-{label}-room';dest.mkdir()
        for name in ('native-room.usdc','station-network.json'):(dest/name).write_bytes((room/name).read_bytes())
        (output/f'frozen-{label}-cases.json').write_text(json.dumps(cases[label],indent=2)+'\n')
        frozen.update({str(path.relative_to(output)):hashlib.sha256(path.read_bytes()).hexdigest() for path in [dest/'native-room.usdc',dest/'station-network.json',output/f'frozen-{label}-cases.json']})
    task=public_task(networks['development']);(output/'public-task.json').write_text(json.dumps(task,indent=2)+'\n')
    model,_,revision=CHECKPOINTS[args.checkpoint]
    report=dict(status='waiting_for_gpu_lease',started_utc=datetime.now(timezone.utc).isoformat(),coordinator_pid=os.getpid(),
        model=model,model_revision=revision,local_models_only=True,initial_proposal_model_authored=True,profile='spatial_room_plan',
        frozen_inputs_sha256=frozen,source_sha256={s.name:hashlib.sha256(s.read_bytes()).hexdigest() for s in sources},phases=[],scope=__doc__)
    def save():
        tmp=output/'campaign.tmp';tmp.write_text(json.dumps(report,indent=2)+'\n');tmp.replace(output/'campaign.json')
    def interrupted(signum,frame):raise KeyboardInterrupt('Owned furnished-room campaign interrupted')
    signal.signal(signal.SIGTERM,interrupted)
    lease=GpuLease.from_environment(ROOT/'reports/.lab-gpu-owner.lock',legacy_flock=True)
    def phase(name):
        row=dict(name=name,started_utc=datetime.now(timezone.utc).isoformat());report['phases'].append(row);save();return row
    def end(row):row.update(status='completed',finished_utc=datetime.now(timezone.utc).isoformat());save()
    def planning(name,public=None,previous=None):
        row=phase(name);folder=output/name;folder.mkdir();messages=planning_messages(task,public,previous)
        (folder/'messages.json').write_text(json.dumps(messages,indent=2)+'\n')
        result=dict(status='requesting',model=model,model_revision=revision,review_rounds=0)
        def record(calls):result['calls']=calls;(folder/'planning.json').write_text(json.dumps(result,indent=2)+'\n')
        try:
            with OwnedLocalModel(output/(name+'-model'),lease,checkpoint=args.checkpoint,port=args.model_port) as owned:
                row['owned_model_pid']=owned.process.pid;save()
                decision,calls=query_plan(RemoteTextModel(f'http://127.0.0.1:{args.model_port}/v1',model,key_environment='AUTOLAB_LOCAL_NO_KEY'),messages,on_call=record)
                if public is not None and decision['request_rehearsal']:raise ValueError('No rehearsal credit remains')
                result.update(status='planned',decision=decision);record(calls)
                (folder/'plan.json').write_text(json.dumps(decision['plan'],indent=2)+'\n')
        except BaseException as exc:result.update(status='failed',error=repr(exc));(folder/'planning.json').write_text(json.dumps(result,indent=2)+'\n');raise
        end(row);return decision
    def physical(name,plan,split):
        row=phase(name);result=execute(output/name,plan,output/f'frozen-{split}-cases.json',output/f'frozen-{split}-room',cameras=True)
        row['audit_summary']={k:result[k] for k in ('status','scientific_valid_episodes','scientific_invalid_episodes','scientific_unscored_episodes')};end(row);return result
    try:
        save();lease.acquire();report.update(status='running',gpu_lease=lease.metadata());save()
        initial=planning('initial-planning');chosen=initial['plan'];report['rehearsal_requested']=initial['request_rehearsal'];save()
        if initial['request_rehearsal']:
            physical('development-rehearsal',chosen,'development')
            public=json.loads((output/'development-rehearsal/public-observations.json').read_text())
            chosen=planning('revised-planning',public,chosen)['plan']
        final=physical('final-execution',chosen,'final')
        report.update(status='completed',procedure_changed=chosen!=initial['plan'],final_summary={k:final[k] for k in ('status','scientific_valid_episodes','scientific_invalid_episodes','scientific_unscored_episodes')},
            task_outcomes=task_outcomes(json.loads((output/'final-execution/session/physical/qualification.json').read_text()),task['target_strain']))
    except BaseException as exc:report.update(status='failed',error=repr(exc));raise
    finally:report['finished_utc']=datetime.now(timezone.utc).isoformat();save();lease.close()
    from labenv.room_plan_campaign_audit import write_audit
    result=write_audit(output);print('ROOM PLAN CAMPAIGN',result['status'],str(output),flush=True)
    if not result['execution_integrity_passed']:raise RuntimeError('Independent room campaign audit failed')


if __name__=='__main__':main()

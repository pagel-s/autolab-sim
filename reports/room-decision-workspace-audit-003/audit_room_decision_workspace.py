"""Assess actual local workspace inference; never qualify physical recovery."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from labenv.model_choice import parse_model_choice,selected_command
from labenv.room_agent import public_messages,command_menu,room_task
from labenv.room_agent_audit import request_identity
from labenv.room_rehearsal_author import planning_task
from labenv.room_rehearsal_tool_audit import assess_author


def audit_run(folder):
    folder=Path(folder).resolve();checks=[];files={};expected=[];error=None
    def check(name,value):checks.append(dict(name=name,passed=bool(value)))
    def read(path,lines=False):
        path=Path(path).resolve()
        if not path.is_relative_to(ROOT):raise ValueError('Workspace evidence escaped repository')
        raw=path.read_bytes();files[str(path.relative_to(ROOT))]=hashlib.sha256(raw).hexdigest()
        return [json.loads(line) for line in raw.splitlines() if line] if lines else json.loads(raw)
    try:
        probe=read(folder/'probe.json')
        presentation=probe['public_presentation']
        check('executed_inference_only_without_physical_success_claim',probe['status']=='executed' and probe['physical_execution']is False and probe['scientific_task_completion_evaluated']is False and presentation in ('evidence-ledger-2','evidence-ledger-3'))
        for name,sha in probe['source_sha256'].items():
            path=folder/name
            check('preserved_source_'+name,hashlib.sha256(path.read_bytes()).hexdigest()==sha)
            files[str(path.relative_to(ROOT))]=hashlib.sha256(path.read_bytes()).hexdigest()
        original=ROOT/'reports/native-room-model-episodes-001';worlds=original/'session/frozen-worlds'
        check('predeclared_developmental_case_set',[r['id'] for r in probe['replay_cases']]==[f'world-{w}-decision-{i}' for w,i in [(0,0),(0,3),(0,11),(1,11),(2,11),(3,11)]])
        for name,sha in probe['input_sha256'].items():
            path=(ROOT/name).resolve();read(path);check('original_input_'+name,files[str(path.relative_to(ROOT))]==sha)
        author=read(folder/'author.json');network=read(worlds/'world-0/station-network.json')
        rows,calls=assess_author(author,planning_task(network,presentation=presentation),probe['model']);checks.extend(rows);expected.extend(calls)
        check('reported_authorship_and_rehearsal_choice_are_actual',probe.get('authorship_status')=='authored' and probe.get('plan')==author['plan'] and probe.get('rehearsal_requested')is author['rehearsal_requested'])
        for case in probe['replay_cases']:
            world=case['observation']['id'];index=int(case['id'].rsplit('-',1)[1]);historical=read(original/f'agent-world-{world}-epoch-0.json')['decisions'][index]
            task=room_task(read(worlds/f'world-{world}/station-network.json'))
            check(case['id']+'_exact_original_public_record',case['observation']==historical['observation'] and case['historical_command']==historical['command'] and case['public_task']==task)
            agent=read(folder/(case['id']+'.json'));row=agent['decisions'][0];menu=command_menu(task,world,case['observation']['revision'])
            messages=public_messages(case['observation'],task,menu,[],presentation=presentation)
            calls=row['calls'];explanation=messages+[dict(role='user',content='In at most two sentences, state what the current evidence means for trusting the result and the next operation you propose. This is a public decision explanation, not an execution command.')]
            prompt=messages+[dict(role='assistant',content=row['explanation']),dict(role='user',content='Select one operation from the numbered choices above. Return only {"choice": <integer>}. Your actual selected operation will be executed; no automatic correction is added.')]
            check(case['id']+'_exact_public_context_and_both_complete_requests',len(agent['decisions'])==1 and agent['public_presentation']==presentation and agent['world']==world and agent['public_task']==task
                and row['observation']==case['observation'] and row['choices']==menu and len(calls)==2 and calls[0]['messages']==explanation and calls[1]['messages']==prompt
                and row['explanation']==calls[0]['inference']['text'] and calls[0]['request_settings']==dict(max_tokens=192)
                and calls[1]['request_settings']==dict(max_tokens=64,allowed_outputs=[json.dumps(dict(choice=i)) for i in range(len(menu))]))
            decoded=selected_command(parse_model_choice(calls[-1]['inference']['text'],range(len(menu))),menu)
            check(case['id']+'_unchanged_model_selection_without_execution_claim',row['command']==decoded==case['selected_command'])
            for call in calls:expected.append(request_identity(call,probe['model']))
        runtime=read(folder/'model/service/runtime.json');owner=read(folder/'model/owner.json');served=read(folder/'model/service/calls.jsonl',True)
        actual=[(c['request_sha256'],c['request_messages_sha256'],c['response'],c['usage']['prompt_tokens'],c['usage']['completion_tokens']) for c in served]
        check('every_wire_request_response_and_token_count_matches',Counter(actual)==Counter(expected) and runtime['calls']==len(actual)>0)
        check('cached_pinned_owned_model_exited',owner['status']=='stopped' and owner['owned_pid']==probe['owned_model_pid']==owner['shutdown']['pid'] and owner['shutdown']['stopped']is True
            and runtime['status']=='stopped' and runtime['model']==probe['model'] and runtime['revision']==probe['model_revision'] and runtime['thinking']is False and runtime['gpu_lease']['inherited']is True)
        check('reported_costs_match_service',probe['cost']==dict(calls=len(served),input_tokens=sum(c['usage']['prompt_tokens'] for c in served),output_tokens=sum(c['usage']['completion_tokens'] for c in served),generation_seconds=sum(c['seconds'] for c in served)))
    except (OSError,ValueError,KeyError,TypeError,IndexError,StopIteration) as exc:error=repr(exc);check('complete_readable_workspace_probe',False)
    return dict(status='passed' if checks and all(c['passed'] for c in checks) else 'failed',scope=__doc__,physical_recovery_qualified=False,scientific_success_qualified=False,checks=checks,error=error,input_sha256=files)


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--probe',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    out=a.output.resolve();out.mkdir(parents=True,exist_ok=False);source=Path(__file__).read_bytes();(out/Path(__file__).name).write_bytes(source)
    result=audit_run(a.probe);result['audit_source_sha256']=hashlib.sha256(source).hexdigest()
    helpers=('room_decision_workspace.py','room_draft_contract.py','room_agent.py','room_agent_audit.py','room_rehearsal_author.py','room_rehearsal_tool_audit.py','model_choice.py','room_planning.py','native_control_audit.py')
    result['audit_sources_sha256']={}
    for name in helpers:
        raw=(ROOT/'labenv'/name).read_bytes();(out/name).write_bytes(raw);result['audit_sources_sha256'][name]=hashlib.sha256(raw).hexdigest()
    (out/'qualification.json').write_text(json.dumps(result,indent=2,allow_nan=False)+'\n');print('WORKSPACE AUDIT',result['status'],len(result['checks']))
    if result['status']!='passed':raise RuntimeError('Independent public workspace audit failed')


if __name__=='__main__':main()

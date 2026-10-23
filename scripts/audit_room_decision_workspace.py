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
from labenv.room_scientific import public_room_evidence
from labenv.room_worlds import load_bundle
from labenv.native_scientific_plan import validate_physical_cases
from labenv.room_revision_split import validate_origin,validate_transfer


def audit_run(folder):
    folder=Path(folder).resolve();checks=[];files={};expected=[];error=None
    def check(name,value):checks.append(dict(name=name,passed=bool(value)))
    def bind(path):
        path=Path(path).resolve()
        if not path.is_relative_to(ROOT):raise ValueError('Workspace evidence escaped repository')
        raw=path.read_bytes();files[str(path.relative_to(ROOT))]=hashlib.sha256(raw).hexdigest()
        return raw
    def read(path,lines=False):
        raw=bind(path)
        return [json.loads(line) for line in raw.splitlines() if line] if lines else json.loads(raw)
    try:
        probe=read(folder/'probe.json')
        presentation=probe['public_presentation']
        check('executed_inference_only_without_physical_success_claim',probe['status']=='executed' and probe['physical_execution']is False and probe['scientific_task_completion_evaluated']is False and presentation in ('evidence-ledger-2','evidence-ledger-3','evidence-ledger-4','evidence-ledger-5','evidence-ledger-6'))
        for name,sha in probe['source_sha256'].items():
            path=folder/name
            check('preserved_source_'+name,hashlib.sha256(path.read_bytes()).hexdigest()==sha)
            files[str(path.relative_to(ROOT))]=hashlib.sha256(path.read_bytes()).hexdigest()
        original=ROOT/'reports/native-room-model-episodes-001';worlds=original/'session/frozen-worlds'
        check('predeclared_developmental_case_set',[r['id'] for r in probe['replay_cases']]==[f'world-{w}-decision-{i}' for w,i in [(0,0),(0,3),(0,11),(1,11),(2,11),(3,11)]])
        for name,sha in probe['input_sha256'].items():
            path=(ROOT/name).resolve();bind(path);check('original_input_'+name,files[str(path.relative_to(ROOT))]==sha)
        author=read(folder/'author.json');network=read(worlds/'world-0/station-network.json')
        check('declared_author_budget_matches_thinking_mode',author.get('inference_budget','standard')==('reasoned'if probe.get('thinking',False)else'standard'))
        previous=None;rehearsal=None
        for name,sha in probe.get('frozen_probe_inputs_sha256',{}).items():check('frozen_probe_input_'+name,hashlib.sha256(bind(folder/name)).hexdigest()==sha)
        if probe.get('revision_context'):
            context=probe['revision_context'];phase=(ROOT/context['source_phase']).resolve()
            if not phase.is_relative_to(ROOT/'reports'):raise ValueError('Revision phase escaped reports')
            physical=read(phase/'session/physical/qualification.json');owner=read(phase/'session/session.json');audit=read(phase/'room-plan-audit.json');execution=read(phase/'qualification.json')
            if context.get('evidence_role')=='revealed_evaluation':
                check('revealed_evaluation_requires_preinference_reservation',bool(probe.get('reserved_evaluation')))
            if 'evidence_role'in context or 'room_revision_split.py'in probe['source_sha256']:
                validate_origin(physical['physical_cases'],context.get('evidence_role'))
                check('revealed_revision_origin_split_preserved',context['preserved_source_split']==physical['physical_cases']['split'])
            check('revision_uses_audited_terminal_physics_not_live_or_unscoped_records',audit['execution_integrity_passed']is True and audit['checks'] and all(c['passed']for c in audit['checks']) and audit['status']in('passed','qualified_with_truncations','invalid_science')
                and physical['status']=='evaluated' and physical['all_episodes_terminal']is True and physical.get('error')is None and owner['status']=='completed' and owner['returncode']==0 and owner['shutdown']['stopped']is True and execution['status']=='executed')
            for name,sha in audit['input_sha256'].items():
                path=(phase/name).resolve()
                if not path.is_relative_to(phase):raise ValueError('Audited revision evidence escaped owning phase')
                check('revision_audited_'+name,hashlib.sha256(bind(path)).hexdigest()==sha)
            previous=read(folder/context['previous_plan']);rehearsal=read(folder/context['public_rehearsal']);network=read(folder/context['network'])
            source_plan=read(phase/'plan.json');source_public=read(phase/'public-observations.json');bundle=load_bundle(phase/'session/frozen-worlds/worlds.json',physical['num_envs'])
            check('exact_original_plan_and_public_only_revision_observations',previous==source_plan and hashlib.sha256((phase/'plan.json').read_bytes()).hexdigest()==execution['plan_sha256'] and rehearsal==source_public==public_room_evidence(physical) and network==bundle['networks'][0])
        if probe.get('reserved_evaluation'):
            reserve=probe['reserved_evaluation'];reserved=read(folder/reserve['snapshot']);original_reserved=read(ROOT/reserve['source'])
            validate_physical_cases(reserved,len(rehearsal['worlds'])if rehearsal else 4)
            check('reserved_evaluation_frozen_without_model_access',reserve['passed_to_model']is False and reserved==original_reserved and reserved['split']=='evaluation'
                and reserve['source']in probe['input_sha256']and reserve['snapshot']in probe['frozen_probe_inputs_sha256'])
            if rehearsal:
                check('reserved_case_identities_disjoint_from_development',not({c['id']for c in reserved['cases']}&{c['id']for c in physical['physical_cases']['cases']}))
                if 'evidence_role'in context or 'room_revision_split.py'in probe['source_sha256']:
                    check('explicit_revealed_evaluation_lineage_and_fresh_parameter_cases',probe.get('case_lineage')==validate_transfer(physical['physical_cases'],reserved,context['evidence_role']))
        rows,calls=assess_author(author,planning_task(network,presentation=presentation),probe['model'],previous=previous,rehearsal=rehearsal);checks.extend(rows);expected.extend(calls)
        check('reported_authorship_and_rehearsal_choice_are_actual',probe.get('authorship_status')=='authored' and probe.get('plan')==author['plan'] and
            (probe.get('rehearsal_requested')is author['rehearsal_requested']if previous is None else probe.get('rehearsal_requested')is False and 'rehearsal_requested'not in author))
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
            and runtime['status']=='stopped' and runtime['model']==probe['model'] and runtime['revision']==probe['model_revision'] and runtime['thinking']is probe.get('thinking',False) and runtime['gpu_lease']['inherited']is True)
        if probe.get('thinking',False):check('explicit_bounded_local_reasoning_deployment',runtime['thought_token_cap']==512 and runtime['max_output_tokens']==2048)
        check('reported_costs_match_service',probe['cost']==dict(calls=len(served),input_tokens=sum(c['usage']['prompt_tokens'] for c in served),output_tokens=sum(c['usage']['completion_tokens'] for c in served),generation_seconds=sum(c['seconds'] for c in served)))
    except (OSError,ValueError,KeyError,TypeError,IndexError,StopIteration) as exc:error=repr(exc);check('complete_readable_workspace_probe',False)
    return dict(status='passed' if checks and all(c['passed'] for c in checks) else 'failed',scope=__doc__,physical_recovery_qualified=False,scientific_success_qualified=False,checks=checks,error=error,input_sha256=files)


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--probe',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    out=a.output.resolve();out.mkdir(parents=True,exist_ok=False);source=Path(__file__).read_bytes();(out/Path(__file__).name).write_bytes(source)
    result=audit_run(a.probe);result['audit_source_sha256']=hashlib.sha256(source).hexdigest()
    helpers=('room_decision_workspace.py','room_draft_contract.py','room_draft_revision.py','room_revision_context.py','room_revision_split.py','room_device_contracts.py','room_worlds.py','room_architectures.py','architected_geometry.py','room_agent.py','room_agent_audit.py','room_rehearsal_author.py','room_rehearsal_tool_audit.py','room_scientific.py','model_choice.py','room_planning.py','native_control_audit.py','native_scientific_plan.py')
    result['audit_sources_sha256']={}
    for name in helpers:
        raw=(ROOT/'labenv'/name).read_bytes();(out/name).write_bytes(raw);result['audit_sources_sha256'][name]=hashlib.sha256(raw).hexdigest()
    (out/'qualification.json').write_text(json.dumps(result,indent=2,allow_nan=False)+'\n');print('WORKSPACE AUDIT',result['status'],len(result['checks']))
    if result['status']!='passed':raise RuntimeError('Independent public workspace audit failed')


if __name__=='__main__':main()

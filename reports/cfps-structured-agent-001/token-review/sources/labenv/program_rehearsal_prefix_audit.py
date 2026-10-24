"""Independently reconstruct a frozen prefix of actual rehearsal-tool requests.

A verified request is not a completed physical rehearsal. Only already completed
native phases are assessed as physical evidence; no comparative scientific benefit
or whole-campaign qualification follows from an inference prefix.
"""
from copy import deepcopy
import hashlib
import json
from pathlib import Path

from .model_choice import parse_model_choice
from .native_control_audit import contains_private_fields
from .program_rehearsal_reservation import validate_reservation,public_profiles
from .scientific_program import validate_program,program_contract
from .scientific_program_format import program_json_schema
from .scientific_program_physical_audit import audit_run
from .scientific_program_assessment import author_bound
from .room_scientific import public_room_evidence


def digest(value):return hashlib.sha256(json.dumps(value,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()


def audit(folder,root):
    folder=Path(folder).resolve();root=Path(root).resolve();checks=[];inputs={};error=None;requests=[];completed=[];calls=[];finalized=False
    def check(name,value):checks.append(dict(name=name,passed=bool(value)))
    def read(path,raw=False):
        path=Path(path).resolve()
        if not path.is_relative_to(root):raise ValueError('Escaping rehearsal-prefix evidence')
        data=path.read_bytes();inputs[str(path.relative_to(root))]=hashlib.sha256(data).hexdigest();return data if raw else json.loads(data)
    try:
        snapshot=read(folder/'snapshot.json');campaign=read(folder/'campaign.json');agent=read(folder/'agent.json')
        parent=(root/snapshot['parent_campaign']).resolve()
        if not parent.is_relative_to(root/'reports'):raise ValueError('Owned parent campaign required')
        for name,sha in campaign['source_sha256'].items():
            check('source_'+name,hashlib.sha256(read(root/name,True)).hexdigest()==sha and hashlib.sha256(read(parent/'sources'/name,True)).hexdigest()==sha)
        for name,sha in campaign['frozen_input_sha256'].items():check('frozen_'+name,hashlib.sha256(read(parent/name,True)).hexdigest()==sha)
        reservation=validate_reservation(read(parent/'frozen/reservation.json'));profiles=public_profiles(reservation)
        initial_review=parent/'frozen/initial-author-review'
        check('initial_graph_has_actual_model_wire_authorship',author_bound(root,initial_review,read(initial_review/'audit.json')))
        validate_reservation(reservation,read(initial_review/'author/reserved-evaluation-cases.json'))
        initial=read(parent/'frozen/initial-author-review/author/program.json');validate_program(initial)
        task=read(parent/'frozen/task.json');keys=('goal','apparatus','ports','routes','balance_port','compression_port','archive_port','target_strain','supported_strain','syntax','operation_contracts');task={k:task[k]for k in keys if k in task}
        check('exact_public_task_initial_program_and_budgets',agent['task']==task and agent['initial_program']==initial and agent['public_profiles']==profiles
            and agent['max_decisions']==8 and agent['max_rehearsals']==2 and agent['max_proposals']==3)
        health=read(parent/'frozen/model-health.json')
        launch=read(folder/'owner/launch.json');owner=read(folder/'owner/command/owner.json')
        model_launch=read(parent/'frozen/model-launch.json');model_child=read(parent/'frozen/model-child.json')
        expected_processes=[launch['jobs'][0],dict(pid=owner['owned_pid'],start_ticks=owner['owned_start_ticks'],command=owner['command']),
            model_launch['jobs'][0],dict(pid=model_child['owned_pid'],start_ticks=model_child['owned_start_ticks'],command=model_child['command'])]
        observed=snapshot['owned_processes'];identities=len(observed)==len(expected_processes)==4
        for actual,want in zip(observed,expected_processes):
            identities=identities and actual['pid']==want['pid']and actual['actual_start_ticks']==want['start_ticks']and actual['actual_command']==want['command']and actual['state']!='Z'
        check('observed_generations_bind_actor_and_cpu_deployment',identities and owner['owned_pid']==campaign['coordinator_pid']
            and model_child['owned_pid']==health['pid'])
        check('pinned_cpu_model_and_point_in_time_ownership',campaign['model']==health['model']=='qwen3-4b-instruct-cpu-fp32'
            and campaign['model_revision']==health['revision']=='cdbee75f17c01a7cc42f958dc650907174af0554'
            and health['tensor_devices']==['cpu']and health['parameter_dtypes']==['torch.float32']and health['cuda_initialized']is False
            and snapshot['model_identity_verified']is True and snapshot['campaign_identity_verified']is True)
        check('no_prefix_success_upgrade',campaign['evaluation_cases_passed_to_model']is False and campaign['scientific_scores_passed_to_model']is False
            and campaign['comparative_rehearsal_benefit_established']is False and agent['physical_qualification']is False
            and campaign['physical_qualification']is False and campaign['empirically_validated']is False
            and snapshot['physical_execution_qualified']is False and snapshot['scientific_success_qualified']is False
            and agent['scientific_validity_evaluated']is False and agent['comparative_rehearsal_benefit_established']is False)
        wire=[json.loads(line)for line in read(folder/'model-wire/calls.jsonl',True).decode().splitlines()if line.strip()]
        used=set();program=deepcopy(initial);versions=[dict(program=deepcopy(program),sha256=digest(program),origin='previous_actual_model')]
        history=[];rehearsals=[];receipts=[];view=None;proposal_count=0;pending=False
        for index,row in enumerate(agent['decisions']):
            menu=[dict(tool='revise_program'),*[dict(tool='rehearse_program',profile=p['id'])for p in profiles],
                *[dict(tool='read_rehearsal_record',rehearsal=r,world=i)for r in range(max(1,len(rehearsals)))for i in range(4)],dict(tool='execute_final')]
            offset=index%len(menu);menu=menu[offset:]+menu[:offset];context=row['context']
            expected_catalog=[dict(rehearsal=i,profile=r['profile'],program_sha256=r['program_sha256'],world_count=4,measurement_source='new_native_physical_execution')for i,r in enumerate(rehearsals)]
            check(f'decision_{index}_public_state_and_unmasked_tools',context['stage']=='PLAN_REHEARSE_REVISE'and context['public_device_contract']==task
                and context['current_program']==program and context['current_program_sha256']==digest(program)and context['program_contract']==program_contract()
                and context['output_json_schema']==program_json_schema()and context['uncertainty_profiles']==profiles
                and context['remaining']==dict(decisions=8-index,rehearsals=2-len(rehearsals),proposals=max(0,3-proposal_count))
                and context['rehearsal_catalog']==expected_catalog and context['last_requested_public_record']==view
                and context['inspection_receipts']==receipts and context['history']==history and row['choices']==menu
                and context['choices']=={str(i):v for i,v in enumerate(menu)}and not contains_private_fields(context))
            known_keys={'stage','public_device_contract','current_program','current_program_sha256','program_contract','output_json_schema','uncertainty_profiles','remaining','rehearsal_catalog','last_requested_public_record','inspection_receipts','history','choices','tool_contracts','scope'}
            check(f'decision_{index}_no_additional_context_channels',set(context)==known_keys)
            contracts=dict(revise_program='Submit a complete replacement graph as JSON. A syntax refusal consumes a proposal; no repair or replacement is inserted.',
                rehearse_program='Spend a credit to execute the current graph in four NEW native laboratories sampled from the selected declared uncertainty profile. This may wait for the physical queue. It returns an index of fresh public records, never scientific scores.',
                read_rehearsal_record='Read the exact public observations of the selected world and completed rehearsal. Earlier rehearsals remain readable. This is a reread, not another physical experiment. Before any rehearsal it is explicitly refused.',
                execute_final='Finalize the unchanged current graph for separate hidden evaluation. No evaluation observations or scores return to this planning stage.')
            check(f'decision_{index}_literal_public_contracts',context['tool_contracts']==contracts
                and context['scope']=='Choose what to test and how to revise. Scientific validity is evaluated independently after execution. Operational freshness alone does not certify measurement accuracy. Seeds, realized configurations, true masses and final evaluation cases/scores are excluded.')
            base=[dict(role='system',content='Develop a scientific experimental program through explicit tools. Decide what physical uncertainty to test and how to respond to public evidence. Protect the scientific conclusion. No diagnostic policy is supplied or executed for you.'),dict(role='user',content=json.dumps(context))]
            expected=[base+[dict(role='user',content='In one or two sentences explain your next planning, fresh-rehearsal, record-reading or finalization choice.')]]
            settings=[dict(max_tokens=128)]
            complete_calls=[c for c in row['calls']if c['status']=='completed']
            check(f'decision_{index}_ordered_completed_call_prefix',[c['status']=='completed'for c in row['calls']]==[True]*len(complete_calls)+[False]*(len(row['calls'])-len(complete_calls)))
            if complete_calls:
                explanation=complete_calls[0]['inference']['text'];expected.append(base+[dict(role='assistant',content=explanation),dict(role='user',content='Select one numbered tool. Return only {"choice": <integer>}. The selected tool is used unchanged.')]);settings.append(dict(max_tokens=64,allowed_outputs=[json.dumps(dict(choice=i))for i in range(len(menu))]))
            if len(complete_calls)>=2:
                choice=parse_model_choice(complete_calls[1]['inference']['text'],range(len(menu)))
                if set(choice)!={'choice'}:raise ValueError('Exact actual model tool selection required')
                selected=menu[choice['choice']]
                check(f'decision_{index}_unchanged_actual_tool_selection',row['selected']==selected and row['explanation']==explanation)
                if selected['tool']=='revise_program'and proposal_count<3:
                    expected.append(base+[dict(role='assistant',content=explanation),dict(role='user',content='Return exactly one complete scientific-program-1 JSON object following output_json_schema. nodes is an object of named string IDs; command/condition are nested objects and comparisons have exact units. Choose your own program. No markdown or Python. This is a replacement graph for fresh rooms, not an appended patch.')]);settings.append(dict(max_tokens=2048))
            for position,call in enumerate(complete_calls):
                check(f'decision_{index}_call_{position}_exact_public_prompt',position<len(expected)and call['messages']==expected[position]and call['settings']==settings[position])
                message_hash=hashlib.sha256(json.dumps(call['messages'],sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode()).hexdigest()
                matches=[(i,w)for i,w in enumerate(wire)if i not in used and w['request_messages_sha256']==message_hash and w['response']==call['inference']['text']
                    and w['usage']==dict(prompt_tokens=call['inference']['input_tokens'],completion_tokens=call['inference']['output_tokens'])]
                if len(matches)!=1:raise ValueError('Missing or ambiguous actual CPU wire call')
                wi,served=matches[0];used.add(wi);request=read(folder/'model-wire'/served['request']);raw_request=read(folder/'model-wire'/served['request'],True)
                payload=dict(model=campaign['model'],messages=call['messages'],temperature=0,max_tokens=call['settings']['max_tokens'])
                if'allowed_outputs'in call['settings']:
                    choices=[json.loads(v)['choice']for v in call['settings']['allowed_outputs']]
                    payload['response_format']=dict(type='json_schema',json_schema=dict(name='command_choice',strict=True,schema=dict(type='object',properties=dict(choice=dict(type='integer',enum=choices)),required=['choice'],additionalProperties=False)))
                check(f'wire_{served["call"]}_exact_cpu_request_reply',request==payload and hashlib.sha256(raw_request).hexdigest()==served['request_sha256']
                    and served['compute_device']=='cpu'and served['thinking']is False and len(served['generated_token_ids'])==served['usage']['completion_tokens']
                    and call['inference']['transport']=='openai_compatible_http'and call['inference']['requested_temperature']==0)
                calls.append(served)
            if len(complete_calls)<2:pending=True;check('incomplete_choice_is_only_last_prefix_row',index==len(agent['decisions'])-1);break
            tool=selected['tool'];result=None
            if tool=='execute_final':
                finalized=True;check('explicit_model_finalization',agent['status']=='finalized'and agent['final_program']==program and agent['final_program_sha256']==digest(program)and index==len(agent['decisions'])-1)
            elif tool=='revise_program':
                proposal_count+=1
                if proposal_count>3:result=dict(status='refused',reason='proposal_budget_exhausted')
                elif len(complete_calls)<3:pending=True;check('unfinished_proposal_is_only_last_prefix_row',index==len(agent['decisions'])-1);break
                else:
                    try:candidate=json.loads(complete_calls[2]['inference']['text']);validate_program(candidate)
                    except (ValueError,TypeError,KeyError)as exc:result=dict(status='refused',reason='program_syntax',detail=str(exc))
                    else:
                        program=deepcopy(candidate);versions.append(dict(program=deepcopy(program),sha256=digest(program),origin='actual_model_revision',decision=index));result=dict(status='replaced',program_sha256=digest(program))
            elif tool=='rehearse_program':
                if len(rehearsals)>=2:result=dict(status='refused',reason='rehearsal_budget_exhausted')
                elif any(r['profile']==selected['profile']for r in rehearsals):result=dict(status='refused',reason='frozen_profile_already_consumed')
                else:
                    iteration=len(rehearsals);phase_name=f'rehearsal-{iteration:03d}';phases=[p for p in campaign['phases']if p['name']==phase_name]
                    if len(phases)!=1:raise ValueError('Exact agent-requested physical phase required')
                    phase=phases[0];case_path=parent/'frozen/cases'/(selected['profile']+'.json')
                    check(f'decision_{index}_exact_selected_rehearsal_program_and_cases',row['requested_program_sha256']==digest(program)==phase['program_sha256']
                        and phase['role']=='development_rehearsal'and phase['cases_sha256']==hashlib.sha256(read(case_path,True)).hexdigest())
                    requests.append(dict(decision=index,profile=selected['profile'],program_sha256=digest(program),phase=phase_name))
                    if phase['status']!='completed':pending=True;check('pending_physical_request_is_only_last_prefix_row',index==len(agent['decisions'])-1 and row['status']=='waiting_for_physical_rehearsal');break
                    physical=audit_run(parent/phase_name)
                    check(phase_name+'_independent_native_physics',physical['execution_integrity_passed'])
                    body=read(parent/phase_name/'session/physical/qualification.json');public=public_room_evidence(body)
                    check(phase_name+'_exact_new_released_observations',public==read(parent/phase_name/'public-observations.json'))
                    rehearsals.append(dict(profile=selected['profile'],program_sha256=digest(program),public=public,public_sha256=digest(public),decision=index));completed.append(phase_name)
                    view=None;result=dict(status='new_physical_records_available',rehearsal=iteration,world_count=4,program_sha256=digest(program))
            else:
                if not rehearsals:result=dict(status='refused',reason='no_completed_rehearsal')
                else:
                    rehearsal=selected['rehearsal'];world=selected['world'];view=deepcopy(rehearsals[rehearsal]['public']['worlds'][world])
                    receipt=dict(rehearsal=rehearsal,world=world,record_sha256=digest(view),new_physical_execution=False,previous_reads=sum(r['rehearsal']==rehearsal and r['world']==world for r in receipts));receipts.append(receipt);result=dict(status='public_record_read',**receipt)
            if not finalized:check(f'decision_{index}_literal_tool_result',row.get('public_result')==result)
            history.append(dict(selected=selected,explanation=explanation,result=result))
        check('all_and_only_completed_actor_calls',len(used)==len(wire)==len(calls)>0)
        check('exact_versions_and_released_records',agent['versions']==versions and agent['rehearsals']==rehearsals and agent['inspection_receipts']==receipts)
        if finalized:check('no_hidden_fallback_final_program',agent['final_program']==program)
    except (OSError,ValueError,KeyError,TypeError,IndexError)as exc:error=repr(exc);check('complete_reconstructible_prefix',False)
    passed=bool(checks)and all(c['passed']for c in checks)
    return dict(status='model_request_prefix_verified'if passed else'failed',execution_integrity_passed=passed,checks=checks,error=error,
        actual_model_calls=len(calls),fresh_physical_rehearsal_requests=requests,completed_rehearsals_verified=completed,finalization_requested=finalized,
        physical_qualification=False,scientific_validity_evaluated=False,comparative_rehearsal_benefit_established=False,
        input_sha256=inputs,audit_source_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),scope=__doc__)

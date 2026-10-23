"""Reconstruct actual CPU-model authoring from immutable wire/evidence snapshots.

Provenance is separate from producing a valid program, useful record inspection,
physical execution, scientific correctness or rehearsal benefit.
"""
from collections import Counter
import hashlib
import json
from pathlib import Path

from .model_choice import parse_model_choice
from .native_control_audit import contains_private_fields
from .scientific_program import validate_program,program_contract
from .scientific_program_format import program_json_schema
from .room_revision_context import load_revision_context
from .scientific_program_author import program_task
from .room_revision_split import validate_transfer


def audit(folder):
    folder=Path(folder).resolve();checks=[];inputs={};error=None;valid=False;costs={}
    def check(name,value):checks.append(dict(name=name,passed=bool(value)))
    def read(name,raw=False):
        path=(folder/name).resolve()
        if not path.is_relative_to(folder):raise ValueError('Escaping author review evidence')
        data=path.read_bytes();inputs[name]=hashlib.sha256(data).hexdigest();return data if raw else json.loads(data)
    try:
        snapshot=read('snapshot.json');run=read('author/run.json');author=read('author/author.json');task=read('author/task.json');previous=read('author/previous-plan.json');evidence=read('author/public-evidence.json')
        health=read('service/runtime.json');check('actual_offline_fp32_cpu_deployment',health['model']==run['model']=='qwen3-4b-instruct-cpu-fp32'
            and health['revision']==run['model_revision']=='cdbee75f17c01a7cc42f958dc650907174af0554'
            and health['tensor_devices']==['cpu']and health['parameter_dtypes']==['torch.float32']and health['cuda_initialized']is False
            and health['cuda_visible_devices']==''and health['offline_only']is True and health['model_footprint_bytes']>10**9)
        check('point_in_time_owned_model_identity',snapshot['live_model_owner_identity_verified']is True and snapshot['live_model_child_identity_verified']is True
            and snapshot['model_pid']==health['pid']and snapshot['actor_owner_terminal']is True)
        for label in ('actor','model'):
            launch=read(label+'-owner/launch.json');owner=read(label+'-owner/command/owner.json')
            expected=[*launch['jobs'],dict(pid=owner['owned_pid'],start_ticks=owner['owned_start_ticks'],command=owner['command'])]
            observed=snapshot[label+'_process_observations']
            identity_ok=len(expected)==len(observed)
            for row,want in zip(observed,expected):
                identity_ok=identity_ok and row['pid']==want['pid']
                if label=='model':identity_ok=identity_ok and row.get('same_generation')is True and row.get('state')!='Z'and row.get('actual_start_ticks')==want['start_ticks']and row.get('actual_command')==want['command']
                else:identity_ok=identity_ok and(row.get('absent')is True or row.get('same_generation')is False or row.get('state')=='Z')
            check(label+'_owner_bound_to_actual_generation_observations',identity_ok and(owner['status']=='exited'and type(owner['returncode'])is int if label=='actor'else owner['status']=='running'and owner['owned_pid']==health['pid']))
        for name,digest in run['source_sha256'].items():check('source_'+name,hashlib.sha256(read('author/sources/'+name,raw=True)).hexdigest()==digest)
        for name,digest in run['frozen_input_sha256'].items():check('frozen_'+name,hashlib.sha256(read('author/'+name,raw=True)).hexdigest()==digest)
        for name,digest in health['source_sha256'].items():check('cpu_service_source_'+name,hashlib.sha256(read('service/sources/'+name,raw=True)).hexdigest()==digest)
        check('authoring_never_claims_physical_or_scientific_success',all(run[k]is False for k in('evaluation_cases_passed_to_model','physical_execution','new_physical_rehearsal','scientific_validity_evaluated','comparative_rehearsal_benefit_established'))
            and all(author[k]is False for k in('physical_execution','scientific_validity_evaluated','comparative_rehearsal_benefit_established'))
            and all(snapshot[k]is False for k in('physical_execution_qualified','scientific_success_qualified')))
        repository=Path(__file__).resolve().parents[1]
        phases=[str(Path(name).parent)for name in run['input_sha256']if name.endswith('/room-plan-audit.json')]
        if len(phases)!=1:raise ValueError('One source physical phase required')
        parent=load_revision_context(repository/phases[0],repository)
        physical=json.loads((repository/phases[0]/'session/physical/qualification.json').read_text())
        reserved=read('author/reserved-evaluation-cases.json');lineage=validate_transfer(physical['physical_cases'],reserved,'revealed_evaluation')
        check('exact_released_parent_evidence_and_fresh_case_reservation',parent['input_sha256']==run['input_sha256']
            and parent['rehearsal']==evidence and parent['previous']==previous and program_task(parent['network'])==task
            and read('author/case-lineage.json')==lineage)
        wire=[json.loads(s)for s in read('service/calls.jsonl',raw=True).decode().splitlines()if s.strip()];used=[];calls=[];history=[];receipts=[];view=None
        presentation=author.get('public_presentation','workspace-1')
        if presentation not in('workspace-1','workspace-2','workspace-3'):raise ValueError('Unknown author workspace')
        archival=presentation in('workspace-2','workspace-3');read_tool='read_archived_record'if archival else'inspect_released_world';submit='submit_complete_program'if archival else'propose_program'
        for index,row in enumerate(author['decisions']):
            menu=[dict(tool=read_tool,world=i)for i in range(len(evidence['worlds']))]+[dict(tool=submit)];offset=index%len(menu);menu=menu[offset:]+menu[:offset]
            context=row['context'];check(f'decision_{index}_all_tools_and_public_language',row['choices']==menu and context['choices']=={str(i):v for i,v in enumerate(menu)}and context['program_contract']==program_contract()and not contains_private_fields(context))
            if presentation=='workspace-1':
                check(f'decision_{index}_exact_requested_record_and_history',context['task']==task and context['previous_executed_plan']==previous
                    and context['last_requested_public_record']==view and context['history']==history and context['decisions_remaining']==author['max_decisions']-index)
            else:
                expected_device={k:task[k]for k in('goal','apparatus','ports','routes','balance_port','compression_port','archive_port','target_strain','supported_strain','syntax','operation_contracts')if k in task}
                counts={str(i):sum(r['world']==i for r in receipts)for i in range(len(evidence['worlds']))}
                latest={k:v for k,v in receipts[-1].items()if k!='record'}if receipts else None
                check(f'decision_{index}_explicit_workspace_and_immutable_history',context['workspace']['stage']=='AUTHORING_A_PROGRAM'
                    and context['workspace']['program_submitted']is False and context['workspace']['lab_commands_executed_here']==context['workspace']['new_measurements_acquired_here']==0
                    and context['public_device_contract']==expected_device and context['previous_executed_plan']==previous
                    and context['archived_record_read_counts']==counts and context['last_read_receipt']==latest and context['last_requested_archived_record']==view
                    and context['tool_history']==history and context['decisions_remaining']==author['max_decisions']-index)
                if presentation=='workspace-3':check(f'decision_{index}_task_neutral_typed_output_format',context['output_json_schema']==program_json_schema()
                    and context['json_structure']=='nodes is an OBJECT keyed by named string IDs, never a list. entry, next, if_true and if_false are string IDs of existing nodes. command and condition are nested JSON OBJECTS, never quoted JSON strings. Comparisons include the exact declared unit; availability conditions omit value/unit. Choose the sequence, branches, thresholds and budgets yourself.')
            row_calls=row['calls'];selection=parse_model_choice(row_calls[1]['inference']['text'],range(len(menu)))
            selected=menu[selection['choice']];check(f'decision_{index}_unchanged_model_tool_choice',set(selection)=={'choice'}and row['selected']==selected and row['explanation']==row_calls[0]['inference']['text'])
            base=[dict(role='system',content='Author a bounded scientific device program using public observations and device contracts. Choose your own diagnostics, conditions and operations. Inspect available evidence if useful. No action is inserted or repaired for you. Give only brief public explanations when requested.'),dict(role='user',content=json.dumps(context))]
            explain=('In one or two sentences, explain whether you need to read an OLD archived record or submit the PROGRAM you are writing. You are not operating a robot or acquiring a new sensor reading now.'if archival else'In one or two sentences, explain your next tool choice and the public evidence you need. This is a public explanation, not a device command.')
            expected_messages=[base+[dict(role='user',content=explain)],base+[dict(role='assistant',content=row['explanation']),dict(role='user',content='Choose one numbered tool. Return only {"choice": <integer>}. Your choice is used unchanged.')]]
            expected_settings=[dict(max_tokens=128),dict(max_tokens=64,allowed_outputs=[json.dumps(dict(choice=i))for i in range(len(menu))])]
            if selected['tool']==submit:
                reminder=' Follow output_json_schema: named nodes OBJECT, string references, nested command/condition OBJECTS and exact units. Write compact JSON.'if presentation=='workspace-3'else''
                expected_messages.append(base+[dict(role='assistant',content=row['explanation']),dict(role='user',content='You selected '+submit+'. Return exactly one JSON scientific-program-1 object with entry, max_steps, max_commands and nodes as specified in program_contract. Use the public device-command syntax and choose your own branching procedure. No markdown, additional fields, Python, fallback, repair or second proposal. This entire program replaces the previous procedure for a fresh laboratory.'+reminder)])
                expected_settings.append(dict(max_tokens=2048))
            check(f'decision_{index}_exact_prompts_and_choice_grammar',len(row_calls)==(3 if selected['tool']==submit else 2)
                and [c['messages']for c in row_calls]==expected_messages and [c['settings']for c in row_calls]==expected_settings)
            for call in row_calls:
                messages=call['messages'];digest=hashlib.sha256(json.dumps(messages,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode()).hexdigest()
                matches=[(i,w)for i,w in enumerate(wire)if i not in used and w['request_messages_sha256']==digest and w['response']==call['inference']['text']
                    and w['usage']['prompt_tokens']==call['inference']['input_tokens']and w['usage']['completion_tokens']==call['inference']['output_tokens']]
                if len(matches)!=1:raise ValueError('Actual CPU request/reply is missing or ambiguous')
                wi,served=matches[0];used.append(wi);request=read('service/'+served['request'])
                expected=dict(model=run['model'],messages=messages,temperature=0,max_tokens=call['settings']['max_tokens'])
                if 'allowed_outputs'in call['settings']:
                    choices=[json.loads(v)['choice']for v in call['settings']['allowed_outputs']]
                    expected['response_format']=dict(type='json_schema',json_schema=dict(name='command_choice',strict=True,schema=dict(type='object',properties=dict(choice=dict(type='integer',enum=choices)),required=['choice'],additionalProperties=False)))
                check('wire_request_'+str(served['call']),request==expected and hashlib.sha256(read('service/'+served['request'],raw=True)).hexdigest()==served['request_sha256']
                    and served['compute_device']=='cpu'and served['thinking']is False and len(served['generated_token_ids'])==served['usage']['completion_tokens']
                    and call['status']=='completed'and call['inference']['transport']=='openai_compatible_http'and call['inference']['requested_temperature']==0)
                calls.append(served)
            history.append(dict(selected=selected,explanation=row['explanation']))
            if selected['tool']==read_tool:
                view=evidence['worlds'][selected['world']];receipt=dict(decision=index,world=selected['world'],record=view)
                if archival:receipt.update(record_sha256=hashlib.sha256(json.dumps(view,sort_keys=True,separators=(',',':')).encode()).hexdigest(),immutable_archived_record=True,new_lab_measurement=False,previous_reads=sum(r['world']==selected['world']for r in receipts))
                receipts.append(receipt)
            else:
                try:program=json.loads(row_calls[-1]['inference']['text']);validate_program(program);valid=True
                except (ValueError,TypeError,KeyError):valid=False
                check('proposal_is_the_actual_final_model_response',index==len(author['decisions'])-1)
                if valid:check('unchanged_valid_program_artifact',author['status']=='authored'and run['status']=='authored'and author['program']==program==read('author/program.json')
                    and run['program_sha256']==hashlib.sha256(read('author/program.json',raw=True)).hexdigest())
        check('actual_selected_inspection_receipts',author['inspection_receipts']==receipts)
        check('all_and_only_this_actors_completed_calls',len(used)==len(wire)==snapshot['selected_actor_calls'])
        if not valid:
            check('failed_author_not_replaced_by_a_program',author['status']=='failed'and run['status']=='failed'and 'program'not in author and not(folder/'author/program.json').exists())
            if all(r['selected']['tool']==read_tool for r in author['decisions']):
                check('declared_inspection_budget_exhaustion',len(author['decisions'])==author['max_decisions']and 'exhausted'in author['error'])
        costs=dict(calls=len(calls),input_tokens=sum(c['usage']['prompt_tokens']for c in calls),output_tokens=sum(c['usage']['completion_tokens']for c in calls),inference_seconds=sum(c['seconds']for c in calls))
    except (OSError,ValueError,KeyError,TypeError,IndexError)as exc:error=repr(exc);check('complete_readable_authoring_wire_evidence',False)
    passed=bool(checks)and all(c['passed']for c in checks)
    return dict(status='authorship_reconstructed'if passed else'failed',execution_integrity_passed=passed,program_authored=passed and valid,
        physical_execution_qualified=False,scientific_success_qualified=False,comparative_rehearsal_benefit_established=False,
        checks=checks,error=error,costs=costs,input_sha256=inputs,
        parent_input_sha256=run.get('input_sha256',{})if 'run'in locals()else{},
        audit_source_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),scope=__doc__)

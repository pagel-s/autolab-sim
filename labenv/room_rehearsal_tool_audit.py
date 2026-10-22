"""Audit tool-authored plans, requested public inspection and physical transfer.

Authentic inference/transfer is separate from useful rehearsal and successful
science. A model may decline rehearsal, repeat a plan or fail every final task.
"""
from collections import Counter
from copy import deepcopy
from datetime import datetime
import hashlib
import json
import math
from pathlib import Path

from .model_choice import parse_model_choice,selected_command
from .native_control_audit import source_snapshots_intact
from .native_scientific_plan import validate_physical_cases
from .room_agent_audit import request_identity,task_outcomes
from .room_plan_audit import audit_run as audit_physical
from .room_rehearsal_author import authoring_menu,messages_for_authoring,planning_task,rehearsal_choice_messages,proposal_messages,MAX_COMMANDS,MAX_DECISIONS,INFERENCE_BUDGETS
from .room_scientific import compile_room_plan,public_room_evidence
from .room_worlds import load_bundle
from .room_decision_workspace import PRESENTATIONS
from .room_draft_contract import inspect_draft


def assess_author(author,task,model,*,previous=None,rehearsal=None):
    checks=[];expected=[];commands=[];history=[];view=None;draft_view=None;last_edit=None;receipts=[];count=len(rehearsal['worlds']) if rehearsal is not None else 0
    presentation=author.get('presentation','structured-json-1')
    if presentation not in PRESENTATIONS:raise ValueError('Unknown declared public presentation')
    budget=INFERENCE_BUDGETS[author.get('inference_budget','standard')]
    def check(name,value):checks.append(dict(name=name,passed=bool(value)))
    def record_call(call,label):
        inf=call['inference'];check(label+'_http_and_cost_'+str(len(expected)),call.get('status')=='completed'
            and inf.get('transport')=='openai_compatible_http' and inf.get('requested_temperature')==0
            and all(type(inf.get(k))is int and inf[k]>=0 for k in ('input_tokens','output_tokens'))
            and type(call.get('wall_seconds'))in(int,float) and math.isfinite(call['wall_seconds']) and call['wall_seconds']>=0)
        expected.append(request_identity(call,model))
    def choice(row,messages,menu,label):
        calls=row.get('calls',[])
        count=3 if presentation=='evidence-ledger-6'and row.get('selected')==dict(tool='propose_complete_plan')else 2
        check(label+'_exact_unmasked_choices',row.get('messages')==messages and row.get('choices')==menu and len(calls)==count and row.get('status')=='selected')
        explanation=messages+[dict(role='user',content='In at most two sentences, explain the evidence and the next planning or inspection choice. No commands have been executed by this authorship call.')]
        prompt=messages+[dict(role='assistant',content=row.get('explanation')),dict(role='user',content='Select one numbered choice. Return only {"choice": <integer>}. Your choice will be used unchanged; no automatic correction is added.')]
        check(label+'_exact_public_calls',len(calls)==count and calls[0]['messages']==explanation and row.get('explanation')==calls[0]['inference']['text']
            and calls[0]['request_settings']==dict(max_tokens=budget['explanation']) and calls[1]['messages']==prompt
            and calls[1]['request_settings']==dict(max_tokens=budget['selection'],allowed_outputs=[json.dumps(dict(choice=i)) for i in range(len(menu))]))
        selected=selected_command(parse_model_choice(calls[1]['inference']['text'],range(len(menu))),menu)
        check(label+'_selected_without_repair',selected==row.get('selected'))
        for call in calls[:2]:record_call(call,label)
        return selected
    try:
        check('authored_public_task_and_previous_plan',author.get('status')=='authored' and author.get('interface')=='room-procedure-tools-1'
            and author.get('task')==task and author.get('previous_plan')==previous)
        decisions=author['decisions'];check('bounded_authoring_decisions',0<len(decisions)<=MAX_DECISIONS)
        for k,row in enumerate(decisions):
            menu=authoring_menu(task,k,count,presentation=presentation);messages=messages_for_authoring(task,commands,history,menu,previous=previous,world_count=count,view=view,presentation=presentation,draft_view=draft_view,
                last_edit=last_edit,inspection_receipts=receipts)
            selection=choice(row,messages,menu,'decision-'+str(k));history.append(dict(selected=selection,explanation=row['explanation']))
            if selection['tool']=='propose_complete_plan':
                call=row['calls'][2];plan=json.loads(call['inference']['text']);compile_room_plan(plan)
                check('decision-'+str(k)+'_complete_proposal_exact_public_request',presentation=='evidence-ledger-6'and len(row['calls'])==3 and call['messages']==proposal_messages(messages,row['explanation'])and call['request_settings']==dict(max_tokens=budget['proposal']))
                record_call(call,'decision-'+str(k)+'-proposal')
                before=deepcopy(commands);commands=deepcopy(plan['commands'])
                check('decision-'+str(k)+'_exact_model_proposal_replaces_draft_without_repair',row.get('draft_replacement')==dict(tool='propose_complete_plan',commands_before=before,commands_after=commands,execution='not_executed')and k==len(decisions)-1)
            elif selection['tool']=='inspect_rehearsal_world':
                view=deepcopy(rehearsal['worlds'][selection['world']])
                if presentation in ('evidence-ledger-4','evidence-ledger-5','evidence-ledger-6'):
                    digest=hashlib.sha256(json.dumps(view,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()).hexdigest()
                    own=[r for r in receipts if r['world']==view['id']]
                    receipt=dict(world=view['id'],request_number_for_world=len(own)+1,record_sha256=digest,
                        identical_to_previous_read=any(r['record_sha256']==digest for r in own),source_kind='frozen_post_execution_record',advances_execution=False,
                        completion_flag_meaning='completed reports whether the recorded workflow operations completed; false does not mean this read is waiting for a running experiment.')
                    check('decision-'+str(k)+'_exact_frozen_record_and_repeat_receipt',row.get('rehearsal_inspection_receipt')==receipt);receipts.append(receipt)
            elif selection['tool']=='inspect_draft':
                draft_view=inspect_draft(task,commands)
                check('decision-'+str(k)+'_exact_requested_unexecuted_draft_inspection',row.get('draft_inspection')==draft_view)
            elif presentation in ('evidence-ledger-4','evidence-ledger-5','evidence-ledger-6') and selection['tool']in('undo_last_draft_command','clear_draft'):
                before=deepcopy(commands);commands=commands[:-1] if selection['tool']=='undo_last_draft_command' else []
                last_edit=dict(tool=selection['tool'],status='applied' if before!=commands else 'no_effect',commands_before=before,commands_after=deepcopy(commands),execution='not_executed')
                check('decision-'+str(k)+'_exact_model_requested_edit_without_inserted_commands',row.get('draft_edit')==last_edit)
            else:
                if presentation in ('evidence-ledger-4','evidence-ledger-5','evidence-ledger-6'):
                    before=deepcopy(commands);full=len(commands)>=MAX_COMMANDS
                    if not full:commands.append(selection['command'])
                    result=dict(tool='append_command',requested_command=deepcopy(selection['command']),status='refused' if full else 'appended',reason='draft_command_capacity' if full else None,
                        commands_before=before,commands_after=deepcopy(commands),execution='not_executed')
                    check('decision-'+str(k)+'_exact_append_or_capacity_refusal_without_repair',row.get('draft_append_result')==result)
                    if full:continue
                else:commands.append(selection['command'])
                check('decision-'+str(k)+'_terminal_only_at_authored_end',selection['command']['action']!='accept_result' or k==len(decisions)-1)
        plan=dict(schema_version='native-scientific-plan-1',commands=commands);compile_room_plan(plan)
        check('exact_authored_plan_with_no_inserted_commands',author['plan']==plan and len(commands)<=MAX_COMMANDS)
        if presentation in ('evidence-ledger-4','evidence-ledger-5','evidence-ledger-6'):check('reported_final_unexecuted_draft_matches_explicit_edits',author.get('draft_commands')==commands)
        if previous is None:
            selected=choice(author['rehearsal_choice'],rehearsal_choice_messages(task,plan),[dict(tool='execute_final'),dict(tool='rehearse_plan')],'rehearsal')
            check('actual_model_rehearsal_choice',author.get('rehearsal_requested')is (selected['tool']=='rehearse_plan'))
        else:check('no_extra_rehearsal_credit','rehearsal_choice' not in author and 'rehearsal_requested' not in author)
    except (KeyError,ValueError,TypeError,IndexError) as exc:check('readable_complete_authorship_'+repr(exc),False)
    return checks,expected


def audit_campaign(folder):
    folder=Path(folder).resolve();checks=[];files={};error=None;outcomes=[];used=None;counts={};development_counts=None;inspected=[];model_calls=[];cost=None
    def check(name,value):checks.append(dict(name=name,passed=bool(value)))
    def bind(path):
        path=Path(path).resolve()
        if not path.is_relative_to(folder):raise ValueError('Tool campaign evidence escaped owning directory')
        files[str(path.relative_to(folder))]=hashlib.sha256(path.read_bytes()).hexdigest();return path.read_bytes()
    def read(name):return json.loads(bind(folder/name))
    try:
        root=read('campaign.json');task=read('public-task.json');bundle=load_bundle(folder/'frozen-worlds/worlds.json')
        check('completed_local_tool_campaign',root['status']=='completed' and root['profile']=='room_tool_campaign' and root['local_models_only']is True)
        check('actual_sources_preserved',source_snapshots_intact(folder,root['source_sha256']))
        for name in root['source_sha256']:bind(folder/name)
        check('public_task_contains_only_common_device_capabilities',all(planning_task(n,presentation=root.get('public_presentation','structured-json-1'))==task for n in bundle['networks']))
        required={'frozen-worlds/worlds.json',*('frozen-worlds/'+n for n in bundle['manifest']['files_sha256']),'frozen-development-cases.json','frozen-evaluation-cases.json'}
        check('exact_frozen_bundle_and_case_set',set(root['frozen_inputs_sha256'])==required and root['bundle_sha256']==bundle['sha256'])
        for name,digest in root['frozen_inputs_sha256'].items():check('frozen_'+name,hashlib.sha256(bind(folder/name)).hexdigest()==digest)
        gate=read('frozen-qualification-gate.json')
        check('physical_room_reset_prerequisite',hashlib.sha256((folder/'frozen-qualification-gate.json').read_bytes()).hexdigest()==root['qualification_gate_sha256']
            and gate.get('execution_integrity_passed')is True and gate.get('scientific_valid_episodes')==7 and gate.get('scientific_unscored_episodes')==1)
        def planning(name,previous=None,rehearsal=None):
            author=read(name+'/author.json');rows,expected=assess_author(author,task,root['model'],previous=previous,rehearsal=rehearsal)
            check(name+'_declared_authoring_budget',author.get('inference_budget','standard')==('reasoned'if root.get('thinking',False)else'standard'))
            checks.extend(dict(name=name+'_'+c['name'],passed=c['passed']) for c in rows)
            runtime=read(name+'-model/service/runtime.json');owner=read(name+'-model/owner.json')
            check(name+'_explicit_local_reasoning_configuration',runtime.get('thinking')is root.get('thinking',False)
                and(not root.get('thinking',False)or runtime.get('thought_token_cap')==512 and runtime.get('max_output_tokens')==2048))
            served=[json.loads(line) for line in bind(folder/(name+'-model/service/calls.jsonl')).splitlines() if line.strip()]
            model_calls.extend(served)
            actual=[(c['request_sha256'],c['request_messages_sha256'],c['response'],c['usage']['prompt_tokens'],c['usage']['completion_tokens']) for c in served]
            check(name+'_actual_delivered_prompts_responses_and_tokens',runtime.get('message_digest_schema')=='json-utf8-sorted-compact-1'
                and len(expected)==runtime['calls']==len(actual)>0 and Counter(expected)==Counter(actual))
            check(name+'_actual_model_generation_costs_finite',all(type(c.get('seconds'))in(int,float) and math.isfinite(c['seconds']) and c['seconds']>=0 for c in served))
            check(name+'_pinned_owned_checkpoint_stopped',owner['status']=='stopped' and owner['shutdown']['stopped']is True and owner['owned_pid']==owner['shutdown']['pid']
                and runtime['status']=='stopped' and runtime['allocated_bytes']>0 and runtime['gpu_lease']['inherited']is True
                and runtime['model']==root['model'] and runtime['revision']==root['model_revision'])
            check(name+'_actual_phase_owner',owner['owned_pid']==next(p['owned_model_pid'] for p in root['phases'] if p['name']==name))
            manifest={'source.py':runtime['source_sha256'],'gpu_lease.py':runtime['gpu_lease_source_sha256'],'choice_reasoning.py':runtime['reasoning_helper_sha256']}
            check(name+'_actual_model_sources_preserved',source_snapshots_intact(folder/(name+'-model/service'),manifest))
            for n in manifest:bind(folder/(name+'-model/service')/n)
            inspected.extend(dict(phase=name,world=d['selected']['world']) for d in author['decisions'] if d.get('selected',{}).get('tool')=='inspect_rehearsal_world')
            return author
        def physical(name,plan,split):
            result=audit_physical(folder/name);checks.extend(dict(name=name+'_'+c['name'],passed=c['passed']) for c in result['checks'])
            for n in result['input_sha256']:bind(folder/name/n)
            data=read(name+'/session/physical/qualification.json');session=read(name+'/session/session.json')
            check(name+'_exact_model_plan_and_frozen_cases',read(name+'/plan.json')==plan and data['physical_cases']==read('frozen-'+split+'-cases.json')
                and session['scene_input_sha256']['frozen-worlds/worlds.json']==root['bundle_sha256'])
            return data,result
        initial=planning('initial-planning');chosen=initial['plan'];used=initial['rehearsal_requested'];phases=['initial-planning']
        if used:
            development,development_result=physical('development-rehearsal',chosen,'development');public=read('development-rehearsal/public-observations.json')
            development_counts={k:development_result[k] for k in ('scientific_valid_episodes','scientific_invalid_episodes','scientific_unscored_episodes')}
            check('exact_public_rehearsal_without_scores',public==public_room_evidence(development) and public.get('execution_error')is None)
            chosen=planning('revised-planning',chosen,public)['plan'];phases+=['development-rehearsal','revised-planning']
        data,result=physical('final-execution',chosen,'evaluation');phases+=['final-execution']
        outcomes=task_outcomes(data);counts={k:result[k] for k in ('scientific_valid_episodes','scientific_invalid_episodes','scientific_unscored_episodes')}
        check('only_agent_selected_phases_in_order',[p['name'] for p in root['phases']]==phases and all(p.get('status')=='completed' for p in root['phases']))
        check('physical_and_model_phases_do_not_overlap',all(datetime.fromisoformat(a['finished_utc'])<=datetime.fromisoformat(b['started_utc']) for a,b in zip(root['phases'],root['phases'][1:])))
        check('reported_choice_revision_and_task_outcomes',root['rehearsal_requested']is used and root['procedure_changed']is (chosen!=initial['plan']) and root['task_outcomes']==outcomes)
        check('reported_scientific_counts_match_physical_final',root['final_summary']==counts)
        dev=read('frozen-development-cases.json');evaluation=read('frozen-evaluation-cases.json')
        validate_physical_cases(dev,len(bundle['networks']));validate_physical_cases(evaluation,len(bundle['networks']))
        check('disjoint_development_evaluation_cases',dev['split']=='development' and evaluation['split']=='evaluation' and not ({c['id'] for c in dev['cases']}&{c['id'] for c in evaluation['cases']}))
        cost=dict(calls=len(model_calls),input_tokens=sum(c['usage']['prompt_tokens'] for c in model_calls),output_tokens=sum(c['usage']['completion_tokens'] for c in model_calls),
            generation_wall_seconds=sum(c['seconds'] for c in model_calls),scope='Actual serialized local-model generation; excludes loading, HTTP queue/transport and physical simulation. Not a throughput or rehearsal-benefit measurement.')
    except (OSError,KeyError,ValueError,TypeError,IndexError,StopIteration) as exc:error=repr(exc);check('complete_readable_tool_campaign',False)
    passed=bool(checks) and all(c['passed'] for c in checks)
    return dict(schema_version='room-tool-campaign-audit-1',status='failed' if not passed else 'qualified_with_truncations' if counts.get('scientific_unscored_episodes') else 'invalid_science' if counts.get('scientific_invalid_episodes') else 'passed',
        execution_integrity_passed=passed,rehearsal_requested=used,requested_public_inspections=inspected,task_outcomes=outcomes,task_valid_episodes=sum(o['task_valid'] for o in outcomes),
        checks=checks,error=error,input_sha256=files,inference_cost=cost,development_summary=development_counts,**counts,scope=__doc__)


def write_audit(folder):
    folder=Path(folder).resolve();result=audit_campaign(folder);dest=folder/'tool-campaign-auditor';dest.mkdir(exist_ok=True)
    names=('room_rehearsal_tool_audit.py','room_rehearsal_author.py','room_decision_workspace.py','room_device_contracts.py','room_draft_contract.py','room_draft_revision.py','room_agent_audit.py','room_agent.py','room_episode_audit.py','room_plan_audit.py','room_planning.py','room_scientific.py','room_worlds.py','model_choice.py','native_control_audit.py','native_scientific_plan.py','native_support_audit.py','spatial_fem.py','architected_geometry.py')
    sources=[Path(__file__).with_name(n) for n in names]
    for s in sources:
        target=dest/s.name;target.write_bytes(s.read_bytes());result['input_sha256'][str(target.relative_to(folder))]=hashlib.sha256(target.read_bytes()).hexdigest()
    result['audit_sources_sha256']={s.name:hashlib.sha256(s.read_bytes()).hexdigest() for s in sources}
    (folder/'campaign-audit.json').write_text(json.dumps(result,indent=2)+'\n');return result

"""Bind real local planning, public-only optional rehearsal and native room science.

An authentic model may decline rehearsal, produce an invalid conclusion or exhaust
its commands. Integrity does not turn those outcomes into successful autonomy.
"""
from collections import Counter
from datetime import datetime
import hashlib
import json
from pathlib import Path

from .native_control_audit import contains_private_fields,source_snapshots_intact
from .native_scientific_plan import validate_physical_cases
from .room_planning import public_task,planning_messages,parse_decision
from .room_scientific import public_room_evidence
from .room_plan_audit import audit_run


def task_outcomes(physical,target_strain):
    """A valid measurement at the wrong strain does not satisfy the stated task."""
    rows=[]
    for episode in physical.get('completed_episodes',[]):
        jobs={e['job_id']:e['parameters'] for e in episode['events'] if e.get('outcome')=='assay_submitted'}
        assays=[e for e in episode['events'] if e.get('outcome')=='assay']
        matched=bool(assays) and jobs.get(assays[-1]['job_id'],{}).get('max_strain')==target_strain
        valid=episode['terminal_evaluation']['scientifically_valid']is True
        rows.append(dict(world=episode['id'],measurement_valid=valid,target_strain_matched=matched,task_valid=valid and matched))
    return rows


def audit_campaign(folder):
    folder=Path(folder).resolve();files=set();checks=[];counts={};requested=None;error=None
    def read(name,lines=False):
        path=(folder/name).resolve()
        if not path.is_relative_to(folder):raise ValueError('Campaign evidence escaped owning directory')
        files.add(path);raw=path.read_text()
        return [json.loads(line) for line in raw.splitlines() if line.strip()] if lines else json.loads(raw)
    def check(name,value):checks.append(dict(name=name,passed=bool(value)))
    def snapshots(directory,manifest):
        files.update(folder/directory/name for name in manifest)
        return source_snapshots_intact(folder/directory,manifest)
    try:
        root=read('campaign.json');task=read('public-task.json')
        check('local_model_authored_room_campaign_completed',root['status']=='completed' and root['local_models_only']is True and root['initial_proposal_model_authored']is True and root['profile']=='spatial_room_plan')
        check('campaign_executed_sources_intact',snapshots(Path('.'),root['source_sha256']))
        frozen=root['frozen_inputs_sha256']
        check('exact_frozen_input_set',set(frozen)=={f'frozen-{split}-'+name for split in ('development','final') for name in ('cases.json','room/native-room.usdc','room/station-network.json')})
        intact=True
        for name,digest in frozen.items():
            path=(folder/name).resolve();files.add(path)
            intact=intact and path.is_relative_to(folder) and hashlib.sha256(path.read_bytes()).hexdigest()==digest
        check('scenes_and_cases_frozen_before_model_phases',intact)
        networks={split:read(f'frozen-{split}-room/station-network.json') for split in ('development','final')}
        check('only_common_public_device_task',task==public_task(networks['development'])==public_task(networks['final']) and not contains_private_fields(task))
        def planning(name,public=None,previous=None):
            result=read(name+'/planning.json');messages=read(name+'/messages.json');calls=result.get('calls',[])
            decision,normalization=parse_decision(calls[0]['inference']['text'])
            check(name+'_one_unchanged_actual_model_reply',result['status']=='planned' and len(calls)==1 and result['review_rounds']==0 and result['decision']==decision and read(name+'/plan.json')==decision['plan'] and calls[0].get('format_normalization')==normalization)
            check(name+'_exact_public_only_prompts',messages==planning_messages(task,public,previous) and calls[0]['messages']==messages and all(not contains_private_fields(json.loads(m['content'])) for m in messages if m['role']=='user'))
            runtime=read(name+'-model/service/runtime.json');owner=read(name+'-model/owner.json');served=read(name+'-model/service/calls.jsonl',True)
            check(name+'_pinned_native_local_checkpoint',runtime['status']=='stopped' and runtime['model']==result['model']==root['model'] and runtime['revision']==result['model_revision']==root['model_revision'] and runtime['allocated_bytes']>0 and runtime['gpu_lease']['inherited']is True)
            check(name+'_model_service_sources_intact',snapshots(Path(name+'-model/service'),{'source.py':runtime['source_sha256'],'gpu_lease.py':runtime['gpu_lease_source_sha256'],'choice_reasoning.py':runtime['reasoning_helper_sha256']}))
            expected=Counter((c['inference']['text'],c['inference']['input_tokens'],c['inference']['output_tokens']) for c in calls)
            actual=Counter((c['response'],c['usage']['prompt_tokens'],c['usage']['completion_tokens']) for c in served)
            check(name+'_actual_service_calls_and_tokens',expected==actual and runtime['calls']==len(served)==1
                and calls[0]['inference'].get('transport')=='openai_compatible_http' and calls[0]['inference'].get('requested_temperature')==0)
            row=next(p for p in root['phases'] if p['name']==name)
            check(name+'_owned_model_clean_shutdown',owner['status']=='stopped' and owner['owned_pid']==row['owned_model_pid']==owner['shutdown']['pid'] and owner['shutdown']['stopped']is True)
            return decision
        def physical(name,plan,split):
            result=audit_run(folder/name)
            checks.extend(dict(name=name+'_'+c['name'],passed=c['passed']) for c in result['checks'])
            files.update(folder/name/path for path in result['input_sha256'])
            data=read(name+'/session/physical/qualification.json');owner=read(name+'/session/session.json');submitted=read(name+'/plan.json')
            check(name+'_exact_model_plan_without_replacement',submitted==plan and data['command_budget']==len(plan['commands']) and all(e['requested_commands']==plan['commands'] for e in data['completed_episodes']))
            check(name+'_frozen_cases_and_scene_are_actual_native_inputs',data['physical_cases']==read(f'frozen-{split}-cases.json')
                and owner['scene_input_sha256']['frozen-template.usdc']==frozen[f'frozen-{split}-room/native-room.usdc']
                and owner['scene_input_sha256']['frozen-station-network.json']==frozen[f'frozen-{split}-room/station-network.json'])
            return data,result
        initial=planning('initial-planning');requested=initial['request_rehearsal'];chosen=initial['plan'];expected=['initial-planning']
        check('model_chose_rehearsal_budget',root['rehearsal_requested']is requested)
        if requested:
            development,_=physical('development-rehearsal',chosen,'development');public=read('development-rehearsal/public-observations.json')
            check('feedback_is_exact_public_development_observation',public==public_room_evidence(development) and not contains_private_fields(public) and public.get('execution_error')is None)
            revision=planning('revised-planning',public,chosen);check('no_extra_rehearsal_credit',revision['request_rehearsal']is False);chosen=revision['plan'];expected+=['development-rehearsal','revised-planning']
        final_data,final=physical('final-execution',chosen,'final');expected+=['final-execution']
        counts={k:final[k] for k in ('scientific_valid_episodes','scientific_invalid_episodes','scientific_unscored_episodes')}
        development=read('frozen-development-cases.json');evaluation=read('frozen-final-cases.json')
        validate_physical_cases(development,len(development['cases']));validate_physical_cases(evaluation,len(evaluation['cases']))
        check('independent_development_and_evaluation_cases',development['split']=='development' and evaluation['split']=='evaluation' and not(set(c['id'] for c in development['cases'])&set(c['id'] for c in evaluation['cases'])))
        check('only_agent_selected_phases_in_order',[p['name'] for p in root['phases']]==expected and all(p.get('status')=='completed' for p in root['phases']))
        check('physical_and_model_phases_do_not_overlap',all(datetime.fromisoformat(a['finished_utc'])<=datetime.fromisoformat(b['started_utc']) for a,b in zip(root['phases'],root['phases'][1:])))
        check('procedure_change_and_final_science_reported_exactly',root['procedure_changed']is (chosen!=initial['plan']) and root['final_summary']=={k:final[k] for k in ('status',*counts)})
        outcomes=task_outcomes(final_data,task['target_strain'])
        check('task_objective_scored_separately_from_measurement_validity',root.get('task_outcomes')==outcomes)
    except (OSError,KeyError,ValueError,TypeError,IndexError,StopIteration) as exc:error=repr(exc);check('complete_readable_evidence',False)
    integrity=bool(checks) and all(c['passed'] for c in checks)
    status='failed' if not integrity else 'qualified_with_truncations' if counts.get('scientific_unscored_episodes') else 'invalid_science' if counts.get('scientific_invalid_episodes') else 'passed'
    return dict(status=status,execution_integrity_passed=integrity,rehearsal_requested=requested,checks=checks,**counts,error=error,scope=__doc__,input_sha256={str(p.relative_to(folder)):hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(files) if p.is_file()})


def write_audit(folder):
    folder=Path(folder).resolve();result=audit_campaign(folder);dest=folder/'campaign-auditor';dest.mkdir(exist_ok=True)
    sources=[Path(__file__),*(Path(__file__).with_name(name) for name in ('room_planning.py','room_plan_audit.py','room_scientific.py','native_scientific_plan.py','native_control_audit.py','spatial_fem.py','architected_geometry.py'))]
    for source in sources:(dest/source.name).write_bytes(source.read_bytes())
    result['audit_sources_sha256']={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in sources}
    (folder/'campaign-audit.json').write_text(json.dumps(result,indent=2)+'\n');return result

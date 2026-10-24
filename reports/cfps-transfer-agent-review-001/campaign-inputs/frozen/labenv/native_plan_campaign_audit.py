"""Independent authorship, public-feedback and execution audit for plan sessions.

Model rehearsal is optional. A correct integration may yield invalid or unscored
science; neither is hidden or repaired. Evaluation cases never enter planning.
"""
from collections import Counter
from datetime import datetime
import hashlib
import json
from pathlib import Path

from .native_campaign_audit import check_planner_reply
from .native_control_audit import contains_private_fields,source_snapshots_intact
from .native_scientific_plan import compile_plan,public_rehearsal_evidence
from .native_session_audit import audit_run


def plan_matches_session(plan,physical):
    compile_plan(plan)
    episodes=physical.get('completed_episodes',[])
    return (bool(episodes) and physical.get('command_budget')==len(plan['commands'])
        and all(e.get('requested_commands')==plan['commands'] for e in episodes))


def audit_campaign(folder):
    from scripts.plan_native_experiment import planning_messages
    folder=Path(folder).resolve();files=set();checks=[]
    def read(name,lines=False):
        path=folder/name;files.add(path);raw=path.read_text()
        return [json.loads(line) for line in raw.splitlines() if line.strip()] if lines else json.loads(raw)
    def check(name,value):checks.append(dict(name=name,passed=bool(value)))
    def snapshots(path,manifest):
        files.update(folder/path/name for name in manifest)
        return source_snapshots_intact(folder/path,manifest)
    counts={};request=None
    try:
        campaign=read('campaign.json')
        check('campaign_completed_with_local_models_only',campaign.get('status')=='completed' and campaign.get('local_models_only') is True and campaign.get('initial_proposal_model_authored') is True)
        check('campaign_executed_sources_intact',snapshots(Path('.'),campaign.get('source_sha256',{})))
        def planning(name,public=None,previous=None):
            result=read(name+'/planning.json');messages=read(name+'/messages.json')
            runtime=read(name+'-model/runtime.json');served=read(name+'-model/calls.jsonl',lines=True)
            check(name+'_model_authored_reply',check_planner_reply(result) and read(name+'/plan.json')==result['decision']['plan'])
            check(name+'_exact_public_prompts',messages==planning_messages(public,previous) and all(c['messages']==messages for c in result['calls']) and not any(contains_private_fields(json.loads(m['content'])) for m in messages if m['role']=='user'))
            check(name+'_model_and_sources',result.get('model')==campaign['model']==runtime.get('model') and result.get('model_revision')==campaign['model_revision']==runtime.get('revision') and runtime.get('status')=='stopped' and runtime.get('allocated_bytes',0)>0 and runtime.get('gpu_lease',{}).get('inherited') is True and snapshots(Path(name),result['source_sha256']) and snapshots(Path(name+'-model'),{'source.py':runtime['source_sha256'],'gpu_lease.py':runtime['gpu_lease_source_sha256'],'choice_reasoning.py':runtime['reasoning_helper_sha256']}))
            expected=Counter((c['inference']['text'],c['inference'].get('input_tokens'),c['inference'].get('output_tokens')) for c in result['calls'])
            actual=Counter((c['response'],c['usage'].get('prompt_tokens'),c['usage'].get('completion_tokens')) for c in served)
            check(name+'_actual_service_calls_and_usage',bool(served) and expected==actual and runtime.get('calls')==len(served))
            return result['decision']
        def physical(name,plan,split):
            root=read(name+'/qualification.json');physical=read(name+'/session/physical/qualification.json')
            result=audit_run(folder/name)
            for entry in result['checks']:checks.append(dict(name=name+'_'+entry['name'],passed=entry['passed']))
            files.update(folder/name/file for file in result['input_sha256'])
            frozen=read('frozen-'+split+'-cases.json')
            check(name+'_frozen_independent_cases',frozen.get('split')==('evaluation' if split=='final' else 'development') and physical.get('physical_cases')==frozen)
            check(name+'_exact_plan_without_replacement',read(name+'/plan.json')==plan and plan_matches_session(plan,physical) and root.get('plan_sha256')==hashlib.sha256((folder/name/'plan.json').read_bytes()).hexdigest())
            return physical,result
        initial=planning('initial-planning');request=initial['request_rehearsal'];chosen=initial['plan']
        check('model_chose_rehearsal_budget',campaign.get('rehearsal_requested') is request)
        expected=['initial-planning']
        if request:
            development,_=physical('development-rehearsal',chosen,'development')
            public=read('development-rehearsal/public-observations.json')
            check('feedback_is_exact_sensor_projection',public==public_rehearsal_evidence(development) and not contains_private_fields(public))
            revised=planning('revised-planning',public,chosen)
            check('no_extra_rehearsal_credit',revised['request_rehearsal'] is False)
            chosen=revised['plan'];expected+=['development-rehearsal','revised-planning']
        final,final_audit=physical('final-execution',chosen,'final');expected+=['final-execution']
        counts={key:final_audit[key] for key in ('scientific_valid_episodes','scientific_invalid_episodes','scientific_unscored_episodes')}
        development_cases=read('frozen-development-cases.json');final_cases=read('frozen-final-cases.json')
        check('different_development_evaluation_identities',not(set(c['id'] for c in development_cases['cases']) & set(c['id'] for c in final_cases['cases'])))
        check('procedure_change_reported_exactly',campaign.get('procedure_changed') is (chosen!=initial['plan']))
        phases=campaign.get('phases',[])
        check('only_agent_selected_phases_in_order',[p['name'] for p in phases]==expected and all(p.get('status')=='completed' for p in phases))
        check('sequential_phase_times',all(datetime.fromisoformat(a['finished_utc'])<=datetime.fromisoformat(b['started_utc']) for a,b in zip(phases,phases[1:])))
        pids=[p['owned_model_pid'] for p in phases if 'owned_model_pid' in p]
        shutdowns=campaign.get('owned_model_shutdowns',[])
        check('all_owned_model_services_stopped',bool(pids) and Counter(pids)==Counter(s['pid'] for s in shutdowns) and all(s.get('stopped') is True for s in shutdowns))
        check('final_summary_matches_independent_scoring',campaign.get('final_summary')=={k:final_audit[k] for k in ('status',*counts)})
    except (OSError,KeyError,ValueError,TypeError,IndexError) as exc:
        check('complete_readable_evidence',False)
        error=repr(exc)
    else:error=None
    integrity=all(c['passed'] for c in checks)
    status='failed' if not integrity else 'qualified_with_truncations' if counts.get('scientific_unscored_episodes') else 'invalid_science' if counts.get('scientific_invalid_episodes') else 'passed'
    return dict(status=status,execution_integrity_passed=integrity,initial_proposal_model_authored=True,
        rehearsal_requested=request,checks=checks,**counts,error=error,scope=__doc__,
        input_sha256={str(p.relative_to(folder)):hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(files) if p.is_file()})


def write_audit(folder):
    folder=Path(folder).resolve();result=audit_campaign(folder);root=Path(__file__).resolve().parents[1]
    sources=[Path(__file__),*(root/'labenv'/name for name in ('native_campaign_audit.py','native_control_audit.py','native_session_audit.py','native_scientific_plan.py','native_numeric_audit.py','native_experiment_audit.py','native_specimens.py','native_recorded_audit.py','native_placement.py','native_placement_audit.py')),root/'scripts/plan_native_experiment.py',root/'scripts/recorded_materials.py']
    directory=folder/'campaign-auditor';directory.mkdir(exist_ok=True)
    result['audit_sources_sha256']={source.name:hashlib.sha256(source.read_bytes()).hexdigest() for source in sources}
    for source in sources:
        file=directory/source.name;file.write_bytes(source.read_bytes());result['input_sha256'][str(file.relative_to(folder))]=hashlib.sha256(file.read_bytes()).hexdigest()
    (folder/'campaign-audit.json').write_text(json.dumps(result,indent=2)+'\n');return result

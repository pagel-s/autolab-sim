"""Bind independent room-agent decisions to actual transport and physical epochs.

Execution integrity, a valid measurement and completion of the requested 8%
experiment are separate results. Prompt/response hashes must match the actual
local model service; one agent context cannot supply another world's commands.
"""
from collections import Counter
import hashlib
import json
import math
from pathlib import Path
from .model_choice import parse_model_choice,selected_command
from .native_control_audit import contains_private_fields,source_snapshots_intact
from .room_agent import command_menu,public_messages,room_task
from .room_episode_audit import audit_run as audit_room_run
from .room_worlds import load_bundle
from .room_decision_workspace import PRESENTATIONS


def request_identity(call,model):
    messages=call['messages'];settings=call['request_settings']
    payload=dict(model=model,messages=messages,temperature=0,max_tokens=settings['max_tokens'])
    if settings.get('allowed_outputs')is not None:
        choices=[json.loads(v)['choice'] for v in settings['allowed_outputs']]
        payload['response_format']=dict(type='json_schema',json_schema=dict(name='command_choice',strict=True,schema=dict(type='object',properties=dict(choice=dict(type='integer',enum=choices)),required=['choice'],additionalProperties=False)))
    wire=hashlib.sha256(json.dumps(payload).encode()).hexdigest()
    semantic=hashlib.sha256(json.dumps(messages,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode()).hexdigest()
    inference=call['inference']
    return wire,semantic,inference['text'],inference['input_tokens'],inference['output_tokens']


def assess_decisions(agent,actions,task,model):
    decisions=agent.get('decisions',[]);world=agent['world'];checks=[];expected=[];history=[]
    presentation=agent.get('public_presentation','structured-json-1')
    if presentation not in PRESENTATIONS:raise ValueError('Unknown declared public presentation')
    def check(name,value):checks.append(dict(name=name,passed=bool(value)))
    check('actual_selected_commands_match_native_delivery',len(decisions)==len(actions)>0 and all(
        d.get('status')=='selected' and d.get('observation')==a.get('observation') and d.get('command')==a.get('command') for d,a in zip(decisions,actions)))
    check('public_task_is_only_own_device_capabilities',agent.get('public_task')==task and agent.get('agent_interface')=='native-room-agent-1')
    for k,d in enumerate(decisions):
        obs=d['observation'];menu=command_menu(task,world,obs['revision']);messages=public_messages(obs,task,menu,history,presentation=presentation)
        calls=d.get('calls',[]);explain=agent.get('public_explanation_call')is True
        prompts=d.get('choices')==menu and len(calls)==(2 if explain else 1) and obs['id']==world and not contains_private_fields(obs)
        if explain and calls:
            explanation=messages+[dict(role='user',content='In at most two sentences, state what the current evidence means for trusting the result and the next operation you propose. This is a public decision explanation, not an execution command.')]
            prompts=prompts and calls[0].get('messages')==explanation and d.get('explanation')==calls[0].get('inference',{}).get('text')
            messages+=[dict(role='assistant',content=d.get('explanation'))]
        messages+=[dict(role='user',content='Select one operation from the numbered choices above. Return only {"choice": <integer>}. Your actual selected operation will be executed; no automatic correction is added.')]
        prompts=prompts and bool(calls) and calls[-1].get('messages')==messages and calls[-1].get('request_settings',{}).get('allowed_outputs')==[json.dumps(dict(choice=i)) for i in range(len(menu))]
        check(f'decision-{k}-exact_own_public_context_and_unmasked_menu',prompts)
        decoded=False
        if calls:
            try:decoded=selected_command(parse_model_choice(calls[-1]['inference']['text'],range(len(menu))),menu)==d.get('command')
            except (KeyError,ValueError):pass
        check(f'decision-{k}-actual_choice_delivered_without_repair',decoded)
        for call in calls:
            inf=call.get('inference',{})
            check(f'decision-{k}-actual_http_greedy_inference_call-{len(expected)}',call.get('status')=='completed'
                and inf.get('transport')=='openai_compatible_http' and inf.get('requested_temperature')==0
                and type(inf.get('input_tokens'))is int and type(inf.get('output_tokens'))is int)
            expected.append(request_identity(call,model))
        history.append(dict(command=d.get('command'),explanation=d.get('explanation')))
    calls=[c for d in decisions for c in d.get('calls',[])]
    reported=agent.get('cost',{})
    check('reported_request_cost_matches_original_calls',reported.get('calls')==len(calls)
        and reported.get('input_tokens')==sum(c['inference']['input_tokens'] for c in calls)
        and reported.get('output_tokens')==sum(c['inference']['output_tokens'] for c in calls)
        and all(type(c.get('wall_seconds'))in(int,float) and math.isfinite(c['wall_seconds']) and c['wall_seconds']>=0 for c in calls)
        and math.isclose(reported.get('wall_seconds',-1),sum(c['wall_seconds'] for c in calls),rel_tol=0,abs_tol=1e-9))
    return checks,expected


def task_outcomes(physical,target_strain=.08):
    outcomes=[];cost={}
    for episode in physical['completed_episodes']:
        events=episode['events'];terminal=episode['terminal_evaluation']
        jobs={e['job_id']:e['parameters'] for e in events if e.get('outcome')=='assay_submitted'}
        assays=[e for e in events if e.get('outcome')=='assay']
        matched=bool(assays) and jobs.get(assays[-1]['job_id'],{}).get('max_strain')==target_strain
        complete=terminal['status']=='archived' and terminal['operational_success']is True
        valid=terminal['scientifically_valid']
        outcomes.append(dict(world=episode['id'],epoch=episode['epoch'],status=terminal['status'],
            operational_success=complete,measurement_valid=valid,target_strain_matched=matched,task_valid=complete and valid is True and matched))
    return outcomes


def audit_run(folder):
    folder=Path(folder).resolve();result=audit_room_run(folder);checks=result['checks'];inputs=result['input_sha256'];error=None
    def bind(path):
        path=Path(path).resolve()
        if not path.is_relative_to(folder):raise ValueError('Agent evidence escaped its owned run')
        inputs[str(path.relative_to(folder))]=hashlib.sha256(path.read_bytes()).hexdigest()
    def read(path,lines=False):
        bind(path);raw=Path(path).read_text();return [json.loads(line) for line in raw.splitlines() if line.strip()] if lines else json.loads(raw)
    def check(name,value):checks.append(dict(name=name,passed=bool(value)))
    outcomes=[]
    try:
        root=read(folder/'qualification.json');physical=read(folder/'session/physical/qualification.json')
        gate=read(folder/'frozen-qualification-gate.json')
        check('frozen_physical_episode_qualification_gate',hashlib.sha256((folder/'frozen-qualification-gate.json').read_bytes()).hexdigest()==root['qualification_gate_sha256']
            and gate.get('execution_integrity_passed')is True and gate.get('scientific_valid_episodes')==7 and gate.get('scientific_unscored_episodes')==1)
        bundle=load_bundle(folder/'session/frozen-worlds/worlds.json',physical['num_envs'])
        check('independent_model_room_controller_declared',root['controller']=='local_model_room' and root['local_models_only']is True and root['episode_profile']=='model')
        owner=read(folder/'model/owner.json');runtime=read(folder/'model/service/runtime.json')
        check('pinned_owned_local_model_stopped',owner['status']=='stopped' and owner['owned_pid']==root['owned_model_pid']==owner['shutdown']['pid']
            and owner['shutdown']['stopped']is True and runtime['status']=='stopped' and runtime['model']==root['model']
            and runtime['revision']==root['model_revision'] and runtime['allocated_bytes']>0 and runtime['gpu_lease']['inherited']is True)
        manifest={'source.py':runtime['source_sha256'],'gpu_lease.py':runtime['gpu_lease_source_sha256'],'choice_reasoning.py':runtime['reasoning_helper_sha256']}
        check('actual_service_sources_preserved',source_snapshots_intact(folder/'model/service',manifest))
        for name in manifest:bind(folder/'model/service'/name)
        expected=[]
        for episode in physical['completed_episodes']:
            i=episode['id'];epoch=episode['epoch'];agent=read(folder/f'agent-world-{i}-epoch-{epoch}.json')
            trace=read(folder/f'session/client-world-{i}.json');actions=[r for r in trace['events'] if r.get('kind')=='action' and r.get('epoch')==epoch]
            task=room_task(bundle['networks'][i]);rows,calls=assess_decisions(agent,actions,task,root['model'])
            checks.extend(dict(name=f'world-{i}-epoch-{epoch}-'+c['name'],passed=c['passed']) for c in rows);expected.extend(calls)
            check(f'world-{i}-epoch-{epoch}-pinned_agent_revision',agent['model_revision']==root['model_revision'])
        served=read(folder/'model/service/calls.jsonl',True)
        actual=[(c['request_sha256'],c['request_messages_sha256'],c['response'],c['usage']['prompt_tokens'],c['usage']['completion_tokens']) for c in served]
        check('actual_service_wire_prompts_responses_and_usage_match_every_call',runtime.get('message_digest_schema')=='json-utf8-sorted-compact-1'
            and len(expected)==runtime['calls']==len(served)>0 and Counter(expected)==Counter(actual))
        check('actual_service_generation_times_are_finite',all(type(c.get('seconds'))in(int,float) and math.isfinite(c['seconds']) and c['seconds']>=0 for c in served))
        cost=dict(calls=len(served),input_tokens=sum(c['usage']['prompt_tokens'] for c in served),
            output_tokens=sum(c['usage']['completion_tokens'] for c in served),generation_wall_seconds=sum(c['seconds'] for c in served),
            scope='Sum of serialized actual model generation durations; excludes model loading, physics and HTTP queue/transport time. Not a laboratory throughput measurement.')
        outcomes=task_outcomes(physical)
        check('target_task_scored_separately_from_measurement_validity',root.get('task_outcomes')==outcomes)
    except (OSError,KeyError,ValueError,TypeError,IndexError,StopIteration) as exc:error=repr(exc);check('complete_agent_evidence',False)
    passed=bool(checks) and all(c['passed'] for c in checks)
    result.update(status='failed' if not passed else 'qualified_with_truncations' if result.get('scientific_unscored_episodes') else 'invalid_science' if result.get('scientific_invalid_episodes') else 'passed',
        execution_integrity_passed=passed,agent_evidence_error=error,scope=__doc__,task_outcomes=outcomes,
        task_valid_episodes=sum(o['task_valid'] for o in outcomes),independent_model_contexts=len(outcomes),inference_cost=cost)
    return result


def write_audit(folder):
    folder=Path(folder).resolve();result=audit_run(folder);dest=folder/'room-episode-auditor';dest.mkdir(exist_ok=True);root=Path(__file__).resolve().parents[1]
    names=('room_agent_audit.py','room_agent.py','room_decision_workspace.py','native_agent.py','room_planning.py','room_episode_audit.py','room_plan_audit.py','room_scientific.py','native_scientific_plan.py','native_support_audit.py','native_control_audit.py','spatial_fem.py','architected_geometry.py','room_worlds.py','model_choice.py')
    sources=[*(root/'labenv'/name for name in names),root/'scripts/audit_room_world_scene.py']
    for source in sources:
        target=dest/source.name;target.write_bytes(source.read_bytes());result['input_sha256'][str(target.relative_to(folder))]=hashlib.sha256(target.read_bytes()).hexdigest()
    result['audit_sources_sha256']={s.name:hashlib.sha256(s.read_bytes()).hexdigest() for s in sources}
    (folder/'room-episode-audit.json').write_text(json.dumps(result,indent=2)+'\n');return result

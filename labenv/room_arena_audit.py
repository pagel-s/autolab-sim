"""Bind external Arena rollout to native full-room journals and episode science.

This qualifies a stock policy-runner bridge, not Arena action-manager registration
or a learned/LLM policy. Native custody, contacts, jobs and resets are independently
assessed by the furnished-room episode auditor before this delivery assessment.
"""
from collections import Counter
import hashlib
import json
from pathlib import Path

from .room_episode_audit import audit_run as audit_episodes
from .room_gym_policy import reference_action
from .room_gym import action_contract,room_observation


def assess_delivery(batch,policy,traces,ports,*,refusal_control):
    checks=[];contract=action_contract(ports)
    def check(name,value):checks.append(dict(name=name,passed=bool(value)))
    check('explicit_public_action_contract',batch.get('schema_version')=='native-room-batch-1' and batch.get('contract')==contract)
    events=batch['events'];actual=[e for e in events if e['kind']=='action'];wanted=[]
    for i,trace in traces.items():
        for row in trace['events']:
            if row.get('kind')=='action':wanted.append(dict(world=i,epoch=row['epoch'],command=row['command'],before_public_observation=row['observation'],public_observation=row['next_observation']))
    def identity(row):return json.dumps({k:row[k] for k in ('world','epoch','command','before_public_observation','public_observation')},sort_keys=True)
    check('every_batch_action_is_exact_native_own_world_delivery',len(actual)==len(wanted)>0 and Counter(map(identity,actual))==Counter(map(identity,wanted)))
    numeric=True
    for row in actual:
        action=row.get('action');obs=row['before_public_observation'];expected=contract['actions'].index(dict(action='accept_result')) if refusal_control and row['world']==0 and row['epoch']==0 else reference_action(room_observation(obs,contract),contract)
        numeric=numeric and type(action)is int and 0<=action<len(contract['actions']) and contract['actions'][action]==row['command'] and action==expected
    check('public_numeric_reference_actions_without_hidden_state_or_repair',numeric)
    selected=[r for group in policy['decisions'] for r in group]
    short=lambda r:json.dumps({k:r[k] for k in ('world','epoch','action','command')},sort_keys=True)
    check('actual_upstream_policy_selections_match_batch_commands',Counter(map(short,selected))==Counter(map(short,actual)))
    returns=[e for e in events if e['kind']=='batch_return'];resets=[e['reset_world_ids'] for e in returns if e['reset_world_ids']]
    check('runner_notifies_only_actual_replacement_policy_resets',policy['reset_events']==[None,*resets])
    check('one_policy_call_per_actual_batch_step',len(policy['decisions'])==len(returns) and [r['step'] for r in returns]==list(range(1,len(returns)+1)))
    closed=[v for trace in traces.values() for e in trace['events'] if (v:=e.get('terminal_evaluation'))is not None]
    check('native_terminal_evaluations_preserved_without_relabeling',Counter(json.dumps(v,sort_keys=True) for v in batch['terminal_evaluations'])==Counter(json.dumps(v,sort_keys=True) for v in closed))
    return checks


def audit_run(folder):
    folder=Path(folder).resolve();result=audit_episodes(folder);checks=result['checks'];inputs=result['input_sha256'];error=None
    def check(name,value):checks.append(dict(name=name,passed=bool(value)))
    def read(name):
        p=(folder/name).resolve()
        if not p.is_relative_to(folder):raise ValueError('Arena evidence escaped owning run')
        inputs[name]=hashlib.sha256(p.read_bytes()).hexdigest();return json.loads(p.read_text())
    try:
        root=read('qualification.json');batch=read('batch.json');policy=read('policy.json');physical=read('session/physical/qualification.json')
        if root.get('policy_trace_checkpointing')is True:
            from .policy_trace import SCOPE
            check('policy_selections_explicitly_separate_from_native_delivery',policy.get('schema_version')=='native-policy-selection-trace-1'
                and policy.get('scope')==SCOPE and policy.get('selections_establish_delivery')is False)
        traces={i:read(f'session/client-world-{i}.json') for i in range(physical['num_envs'])}
        ports=[s['id'] for s in physical['world_networks'][0]['stations']]
        checks.extend(assess_delivery(batch,policy,traces,ports,refusal_control=root['episode_profile']=='reset'))
        upstream=root['upstream_sources_sha256']
        check('actual_upstream_runner_and_policy_sources_preserved',{'policy_runner.py','policy_base.py','metric_data.py','metric_term_cfg.py','metrics_logger.py'}<=set(upstream))
        for name,digest in upstream.items():
            path=folder/'upstream'/name;inputs[str(path.relative_to(folder))]=hashlib.sha256(path.read_bytes()).hexdigest()
            check('upstream_'+name,inputs[str(path.relative_to(folder))]==digest)
        check('stock_runner_function_actually_entered_and_returned',root['runner_function']=='isaaclab_arena.evaluation.policy_runner.rollout_policy' and root['runner_profile_events']==['call','return'])
        count=physical['num_envs']*physical['episodes_per_world'];terminal=batch['terminal_evaluations'];metrics=root['metrics']
        check('native_metrics_separate_operations_validity_and_unscored',metrics['num_episodes']==count==len(terminal)
            and metrics['success_rate']==sum(v['reward']>0 for v in terminal)/count
            and metrics['operational_success_rate']==sum(v['operational_success']is True for v in terminal)/count
            and metrics['scientific_valid_rate']==sum(v['scientifically_valid']is True for v in terminal)/count
            and metrics['scientific_invalid_rate']==sum(v['scientifically_valid']is False for v in terminal)/count
            and metrics['unscored_rate']==sum(v['scientifically_valid']is None for v in terminal)/count)
        check('external_bridge_scope_not_manager_or_learned_control',root['interface']=='arena_external_full_room_runner' and root['native_action_manager_registration']is False and root['controller']=='public_sensor_reference')
    except (OSError,KeyError,ValueError,TypeError,IndexError) as exc:error=repr(exc);check('complete_arena_bridge_evidence',False)
    passed=bool(checks) and all(c['passed'] for c in checks)
    result.update(status='failed' if not passed else 'qualified_with_truncations' if result.get('scientific_unscored_episodes') else 'invalid_science' if result.get('scientific_invalid_episodes') else 'passed',
        execution_integrity_passed=passed,arena_evidence_error=error,scope=__doc__)
    return result


def write_audit(folder):
    folder=Path(folder).resolve();result=audit_run(folder);dest=folder/'room-episode-auditor';dest.mkdir(exist_ok=True)
    names=('room_arena_audit.py','room_gym.py','room_gym_policy.py','room_episode_audit.py','room_plan_audit.py','room_scientific.py','native_scientific_plan.py','native_support_audit.py','native_control_audit.py','spatial_fem.py','architected_geometry.py','room_worlds.py','policy_trace.py')
    sources=[Path(__file__).with_name(n) for n in names]+[Path(__file__).resolve().parents[1]/'scripts/audit_room_world_scene.py']
    for s in sources:
        p=dest/s.name;p.write_bytes(s.read_bytes());result['input_sha256'][str(p.relative_to(folder))]=hashlib.sha256(p.read_bytes()).hexdigest()
    result['audit_sources_sha256']={s.name:hashlib.sha256(s.read_bytes()).hexdigest() for s in sources}
    (folder/'room-episode-audit.json').write_text(json.dumps(result,indent=2)+'\n');return result

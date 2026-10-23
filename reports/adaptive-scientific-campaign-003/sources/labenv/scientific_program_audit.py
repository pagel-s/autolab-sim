"""Independent causal replay of bounded program journals against client traffic.

This checks program delivery and public branch evidence only. Full physical and
scientific qualification additionally requires native custody/contact/job audits.
"""
from copy import deepcopy
import hashlib
import json
import math

from .scientific_program import validate_program

PUBLIC={
 'balance.mass_kg':('kg','number','mass'),
 'external_support_sensor.force_N':('N','number','support'),
 'instrument_state.mass_current':('boolean','boolean',None),
 'instrument_state.assay_current':('boolean','boolean',None),
 'instrument_state.support_revision':('dimensionless','number',None),
 'sample_location.station':('station','nullable_string',None),
 'sample_location.custody':('custody','string',None),
 'command_result.status':('status','string',None),
 'command_result.reason':('reason','nullable_string',None),
 'assay.energy_J':('J','number','assay'),
}


def independent_read(observation,field):
    unit,kind,fresh=PUBLIC[field];event_type,key=field.split('.')
    rows=[(i,r)for i,r in enumerate(observation['observations'])if r['type']==event_type]
    value=dict(field=field,unit=unit,available=False,reason='not_observed',source_index=None,value=None)
    if not rows:return value
    index,row=rows[-1];value['source_index']=index
    if key not in row:return value
    observed=row[key]
    valid=(type(observed)in(int,float)and math.isfinite(observed))if kind=='number'else type(observed)is bool if kind=='boolean'else isinstance(observed,str)and len(observed)<=256 or kind=='nullable_string'and observed is None
    if not valid:value['reason']='invalid_observed_type';return value
    value['value']=deepcopy(observed)
    if fresh:
        states=[r for r in observation['observations']if r['type']=='instrument_state']
        if not states:value['reason']='no_operational_freshness_state';return value
        state=states[-1]
        if type(state.get('support_revision'))is not int or state['support_revision']<0:value['reason']='invalid_freshness_revision';return value
        if fresh in('mass','assay')and state.get(fresh+'_current')is not True:value['reason']='measurement_not_current';return value
        if fresh in('mass','support')and(type(row.get('revision'))is not int or row['revision']!=state.get('support_revision')):
            value['reason']='support_revision_mismatch';return value
    value.update(available=True,reason=None);return value


def compare(condition,reading):
    if condition['operator']=='available':return reading['available']
    if not reading['available']:return None
    a=reading['value'];b=condition['value'];op=condition['operator']
    if op=='eq':return a==b
    if op=='ne':return a!=b
    if op=='gt':return a>b
    if op=='ge':return a>=b
    if op=='lt':return a<b
    if op=='le':return a<=b
    raise ValueError('Unknown public comparison')


def audit_trace(program,journal,client_trace,terminal_evaluation,*,require_native_abort=False):
    checks=[];error=None
    def check(name,value):checks.append(dict(name=name,passed=bool(value)))
    try:
        validate_program(program)
        expected_sha=hashlib.sha256(json.dumps(program,sort_keys=True,separators=(',',':')).encode()).hexdigest()
        check('exact_unmodified_program',journal['schema_version']=='scientific-program-run-1'and journal['program']==program and journal['program_sha256']==expected_sha)
        check('driver_does_not_claim_physics_or_science',journal['physical_qualification']is False and journal['scientific_validity_claimed']is False)
        resets=[r for r in client_trace['events']if r['kind']=='reset'];actions=[r for r in client_trace['events']if r['kind']=='action']
        aborts=[r for r in client_trace['events']if r['kind']=='program_abort']
        if require_native_abort:check('only_declared_client_event_types',all(r['kind']in('reset','action','program_abort')for r in client_trace['events']))
        if len(resets)!=1:raise ValueError('One explicit client episode reset required')
        current=resets[0]['observation'];node_id=program['entry'];delivered=0;policy_error=None
        check('own_world_initial_public_boundary',journal['initial_observation']==current and journal['world']==client_trace['world']==current['id'])
        if journal['status']=='terminal_before_action':
            check('terminal_before_action_has_no_program_delivery',not journal['nodes']and not actions and journal['commands_attempted']==0)
        else:
            for index,row in enumerate(journal['nodes']):
                node=program['nodes'][node_id]
                check(f'node_{index}_causal_public_context',row['index']==index and row['node']==node_id and row['kind']==node['kind']and row['observation']==current)
                check(f'node_{index}_nonterminal_own_episode',current['status']=='awaiting_action'
                    and [r.get('epoch')for r in current['observations']if r['type']=='episode']==[journal['epoch']])
                if current['id']!=journal['world']:raise ValueError('Cross-world branch context')
                if node['kind']=='branch':
                    reading=independent_read(current,node['condition']['field']);result=compare(node['condition'],reading)
                    if result is None:
                        check(f'node_{index}_unavailable_condition_refused',row['status']=='condition_refused'and index==len(journal['nodes'])-1);policy_error='program_condition_unavailable';break
                    successor=node['if_true']if result else node['if_false']
                    check(f'node_{index}_independent_sensor_branch',row['status']=='branched'and row['reading']==reading and row['result']is bool(result)and row['next']==successor)
                    node_id=successor;continue
                if node['kind']=='stop':
                    check(f'node_{index}_stop_adds_no_device_action',row['status']=='stopped'and index==len(journal['nodes'])-1);policy_error='program_stopped_before_terminal';break
                if delivered>=program['max_commands']:
                    check(f'node_{index}_explicit_command_budget',row['status']=='budget_exhausted'and index==len(journal['nodes'])-1);policy_error='program_command_budget_exhausted';break
                actual=actions[delivered]
                check(f'node_{index}_exact_request_and_response',row['status']=='delivered'and row['command']==node['command']==actual['command']
                    and actual['observation']==current and actual['status']=='completed'and row['next_observation']==actual['next_observation'])
                current=actual['next_observation'];delivered+=1;node_id=node['next']
            if not policy_error and journal['status']=='policy_error':
                check('explicit_step_budget_exhaustion',len(journal['nodes'])==program['max_steps']);policy_error='program_step_budget_exhausted'
            check('all_actual_commands_accounted_without_insertion',delivered==len(actions)==journal['commands_attempted']and len(journal['nodes'])<=program['max_steps'])
            if policy_error:check('program_failure_remains_explicit',journal['status']=='policy_error'and journal['reason']==policy_error)
            else:check('program_terminal_matches_last_actual_action',journal['status']=='terminal'and bool(actions)and actions[-1]['terminal_evaluation']==terminal_evaluation)
            if require_native_abort and policy_error:
                if len(aborts)!=1:raise ValueError('One actual native abort request/response required')
                row=aborts[0];terminal=row['terminal_observation'];epoch=journal['epoch'];world=journal['world']
                check('explicit_native_abort_preserves_program_failure',row['status']=='completed'and row['program_reason']==policy_error
                    and row['observation']==current and row['request']==dict(world=world,revision=current['revision'],reason='policy_error')
                    and row['response']==dict(world=world,epoch=epoch,accepted_revision=current['revision'])
                    and terminal['id']==world and terminal['status']=='aborted'and terminal['revision']>current['revision']
                    and terminal['commands']==current['commands']and row['terminal_evaluation']==terminal_evaluation
                    and row['ack_request']==dict(world=world,revision=terminal['revision'])
                    and row['ack_response']==dict(world=world,epoch=epoch,acknowledged=True)
                    and terminal_evaluation['world']==world and terminal_evaluation['epoch']==epoch
                    and terminal_evaluation['status']=='aborted'and terminal_evaluation['termination_reason']=='policy_error'
                    and terminal_evaluation['scientifically_valid']is None and terminal_evaluation['operational_success']is False
                    and terminal_evaluation['reward']==0 and terminal_evaluation['terminated']is False and terminal_evaluation['truncated']is True
                    and client_trace['events'][-1]==row)
            elif require_native_abort:check('completed_program_has_no_inserted_abort',not aborts)
        check('separate_terminal_evaluation_matches',journal['terminal_evaluation']==terminal_evaluation)
    except (OSError,ValueError,KeyError,TypeError,IndexError)as exc:error=repr(exc);check('complete_replayable_program_journal',False)
    passed=bool(checks)and all(c['passed']for c in checks)
    return dict(status='causal_trace_verified'if passed else'failed',causal_integrity_passed=passed,checks=checks,error=error,
        physical_qualification=False,scientific_validity_derived=False,scope=__doc__)

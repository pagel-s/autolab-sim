"""Bounded observation-dependent scientific procedures over public device calls.

Programs select commands/branches unchanged. No Python evaluation, private-state
lookup, recovery recipe, implicit acceptance, inference retry or reset is added.
Operational freshness never establishes scientific validity.
"""
from copy import deepcopy
import hashlib
import json
import math
from pathlib import Path
import re

from .native_control_audit import contains_private_fields
from .native_session_control import TERMINAL
from .room_scientific import compile_room_plan

# Public field, unit, value kind, freshness source. Extending biology/device
# observations requires an explicit new public field contract.
FIELDS={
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
ID=re.compile(r'[A-Za-z][A-Za-z0-9_]{0,63}')
OPS={'eq':lambda a,b:a==b,'ne':lambda a,b:a!=b,'gt':lambda a,b:a>b,
     'ge':lambda a,b:a>=b,'lt':lambda a,b:a<b,'le':lambda a,b:a<=b}


def typed(value,kind):
    if kind=='number':return type(value)in(int,float)and math.isfinite(value)
    if kind=='boolean':return type(value)is bool
    return (value is None and kind=='nullable_string')or isinstance(value,str)and len(value)<=256


def validate_program(program):
    if (not isinstance(program,dict)or set(program)!={'schema_version','entry','max_steps','max_commands','nodes'}
        or program['schema_version']!='scientific-program-1'or type(program['max_steps'])is not int or not 1<=program['max_steps']<=64
        or type(program['max_commands'])is not int or not 1<=program['max_commands']<=20
        or not isinstance(program['nodes'],dict)or not 1<=len(program['nodes'])<=32
        or any(not isinstance(key,str)or not ID.fullmatch(key)for key in program['nodes'])
        or not isinstance(program['entry'],str)or program['entry']not in program['nodes']):raise ValueError('Explicit bounded scientific-program-1 required')
    references=[]
    for node in program['nodes'].values():
        if not isinstance(node,dict):raise ValueError('Program node object required')
        kind=node.get('kind')
        if kind=='command':
            if set(node)!={'kind','command','next'}:raise ValueError('Command node needs command and next only')
            command=node['command'];action=command.get('action')if isinstance(command,dict)else None
            # The legacy compiler's synthetic terminator is syntax validation
            # only. It is not stored in this program or sent to the client.
            plan=dict(schema_version='native-scientific-plan-1',commands=[command]if action=='accept_result'else[command,dict(action='accept_result')])
            compile_room_plan(plan);references.append(node['next'])
        elif kind=='branch':
            if set(node)!={'kind','condition','if_true','if_false'}:raise ValueError('Branch condition and two explicit successors required')
            condition=node['condition']
            if not isinstance(condition,dict)or not isinstance(condition.get('field'),str)or condition['field']not in FIELDS:raise ValueError('Only declared public observation fields may be read')
            unit,value_kind,_=FIELDS[condition['field']];op=condition.get('operator')
            if op=='available':
                if set(condition)!={'field','operator'}:raise ValueError('Availability condition takes no invented value/unit')
            elif (set(condition)!={'field','operator','value','unit'}or op not in OPS or condition['unit']!=unit
                  or not typed(condition['value'],value_kind)or value_kind!='number'and op not in('eq','ne')):
                raise ValueError('Typed public-field comparison and matching SI unit required')
            references.extend([node['if_true'],node['if_false']])
        elif kind=='stop':
            if set(node)!={'kind'}:raise ValueError('Stop node has no implicit device action')
        else:raise ValueError('Unknown program node kind')
    if any(not isinstance(key,str)or key not in program['nodes']for key in references):raise ValueError('Every successor must name an existing node')
    return deepcopy(program)


def program_contract():
    return dict(schema_version='scientific-program-1',required_fields=['schema_version','entry','max_steps','max_commands','nodes'],
        limits=dict(nodes=32,max_steps=64,max_commands=20),
        command_node=dict(kind='command',command='one unchanged public device command',next='existing node id'),
        branch_node=dict(kind='branch',condition='public comparison or available condition',if_true='existing node id',if_false='existing node id'),
        stop_node=dict(kind='stop'),
        comparison=dict(field='one key in public_fields',operator=['eq','ne','gt','ge','lt','le'],value='literal matching the declared type',unit='exact unit from public_fields'),
        availability=dict(field='one key in public_fields',operator='available'),
        public_fields={key:dict(unit=unit,value_kind=kind,operational_freshness=source)for key,(unit,kind,source)in FIELDS.items()},
        semantics='Read the latest matching public event. Stale/missing comparisons fail, without a fallback action. Available tests presence, type and operational freshness. Branches consume program steps; every attempted device command consumes command budget. Stop before a terminal episode aborts it unscored. Terminal device results end execution. No recovery command is inserted.',
        scope='Author scientific control from public evidence. Reference motion executes selected device skills. No hidden mass, scoring, other-world state or Python execution is available.')


def validate_observation(observation,world=None,epoch=None):
    if (not isinstance(observation,dict)or set(observation)!={'id','revision','status','observations','commands'}
        or type(observation['id'])is not int or observation['id']<0 or type(observation['revision'])is not int or observation['revision']<0
        or not isinstance(observation['observations'],list)or not isinstance(observation['commands'],list)
        or any(not isinstance(row,dict)or not isinstance(row.get('type'),str)for row in observation['observations'])
        or contains_private_fields(observation)or world is not None and observation['id']!=world):
        raise ValueError('Own-world public observation envelope required')
    episodes=[row for row in observation['observations']if row['type']=='episode']
    if len(episodes)!=1 or type(episodes[0].get('epoch'))is not int or episodes[0]['epoch']<0 or epoch is not None and episodes[0]['epoch']!=epoch:
        raise ValueError('One unchanged public episode identity required')
    return episodes[0]['epoch']


def read_field(observation,field):
    validate_observation(observation)
    if field not in FIELDS:raise ValueError('Undeclared public field')
    unit,kind,freshness=FIELDS[field];event_type,key=field.split('.')
    rows=[(i,row)for i,row in enumerate(observation['observations'])if row['type']==event_type]
    result=dict(field=field,unit=unit,available=False,reason='not_observed',source_index=None,value=None)
    if not rows:return result
    index,row=rows[-1];result.update(source_index=index)
    if key not in row:return result
    if not typed(row[key],kind):result['reason']='invalid_observed_type';return result
    result['value']=deepcopy(row[key])
    if freshness:
        states=[s for s in observation['observations']if s['type']=='instrument_state']
        if not states:result['reason']='no_operational_freshness_state';return result
        state=states[-1]
        if type(state.get('support_revision'))is not int or state['support_revision']<0:
            result['reason']='invalid_freshness_revision';return result
        if freshness in('mass','assay')and state.get(freshness+'_current')is not True:
            result['reason']='measurement_not_current';return result
        if freshness in('mass','support')and(type(row.get('revision'))is not int or row['revision']!=state.get('support_revision')):
            result['reason']='support_revision_mismatch';return result
    result.update(available=True,reason=None)
    return result


def evaluate_condition(condition,observation):
    reading=read_field(observation,condition['field'])
    if condition['operator']=='available':return reading['available'],reading
    if not reading['available']:raise ValueError('Public condition unavailable: '+reading['reason'])
    return bool(OPS[condition['operator']](reading['value'],condition['value'])),reading


def run_program(client,program,output):
    program=validate_program(program);output=Path(output);output.parent.mkdir(parents=True,exist_ok=True)
    if output.exists():raise ValueError('Fresh program execution journal required')
    source=Path(__file__).read_bytes();source_path=output.with_suffix('.source.py')
    if source_path.exists():raise ValueError('Fresh program source snapshot required')
    source_path.write_bytes(source)
    report=dict(schema_version='scientific-program-run-1',status='starting',world=client.world,program=program,
        program_sha256=hashlib.sha256(json.dumps(program,sort_keys=True,separators=(',',':')).encode()).hexdigest(),
        source_sha256=hashlib.sha256(source).hexdigest(),nodes=[],commands_attempted=0,physical_qualification=False,scientific_validity_claimed=False)
    def save():
        temp=output.with_suffix('.tmp');temp.write_text(json.dumps(report,indent=2,allow_nan=False)+'\n');temp.replace(output)
    def abort(reason):
        report.update(status='policy_error',reason=reason,terminal_evaluation=client.abort(reason));save();return deepcopy(report)
    save()
    try:
        observation,info=client.reset();epoch=validate_observation(observation,client.world);report['epoch']=epoch;report['initial_observation']=deepcopy(observation);save()
        if observation['status']in TERMINAL:
            report.update(status='terminal_before_action',terminal_evaluation=info.get('terminal_evaluation'));save();return report
        node_id=program['entry']
        for index in range(program['max_steps']):
            if Path(__file__).read_bytes()!=source:raise RuntimeError('Executing program source changed')
            validate_observation(observation,client.world,epoch);node=program['nodes'][node_id]
            row=dict(index=index,node=node_id,kind=node['kind'],observation=deepcopy(observation),status='executing');report['nodes'].append(row);save()
            if node['kind']=='stop':row['status']='stopped';return abort('program_stopped_before_terminal')
            if node['kind']=='branch':
                try:value,reading=evaluate_condition(node['condition'],observation)
                except ValueError as exc:row.update(status='condition_refused',error=str(exc));return abort('program_condition_unavailable')
                successor=node['if_true']if value else node['if_false'];row.update(status='branched',reading=reading,result=value,next=successor);node_id=successor;save();continue
            if report['commands_attempted']>=program['max_commands']:row['status']='budget_exhausted';return abort('program_command_budget_exhausted')
            command=deepcopy(node['command']);row['command']=command;report['commands_attempted']+=1;save()
            before=observation['revision'];observation,_,terminated,truncated,info=client.step(command)
            validate_observation(observation,client.world,epoch)
            if observation['revision']<=before:raise ValueError('Device command did not produce a new own-world public boundary')
            row.update(status='delivered',next_observation=deepcopy(observation));save()
            if terminated or truncated:
                if observation['status']not in TERMINAL:raise ValueError('Terminal result lacks a public terminal boundary')
                report.update(status='terminal',terminal_evaluation=info['terminal_evaluation']);save();return deepcopy(report)
            node_id=node['next']
        return abort('program_step_budget_exhausted')
    except BaseException as exc:report.update(status='failed',error=repr(exc));save();raise

"""Flexible public scientific plans for native mobile experiment execution.

Validates syntax/budgets only. It deliberately accepts scientifically unsafe
sequences: device preconditions and independent evaluation decide their outcome.
No prescribed diagnostic recipe or evaluator state is supplied to a planner.
"""
import math
from copy import deepcopy
from .native_support_audit import invalidates_measurements


def validate_physical_cases(data,count):
    if (not isinstance(data,dict) or set(data)!={'schema_version','split','cases'}
            or data['schema_version']!='native-physical-cases-1' or data['split'] not in ('development','evaluation')
            or not isinstance(data['cases'],list) or len(data['cases'])!=count):
        raise ValueError('Expected one frozen native physical case per world')
    ids=[]
    for case in data['cases']:
        if not isinstance(case,dict) or set(case)!={'id','support_height_delta_m'} or not isinstance(case['id'],str):
            raise ValueError('Case id and support_height_delta_m required')
        height=case['support_height_delta_m']
        if type(height) not in (int,float) or not math.isfinite(height) or not -.002<=height<=.0005:
            raise ValueError('Support height variation must be finite and within -2..0.5 mm')
        ids.append(case['id'])
    if len(set(ids))!=count:raise ValueError('Case ids must be unique')


def compile_plan(plan):
    if not isinstance(plan,dict) or set(plan)!={'schema_version','commands'} or plan['schema_version']!='native-scientific-plan-1':
        raise ValueError('Expected native-scientific-plan-1 and commands only')
    commands=plan['commands']
    if not isinstance(commands,list) or not 1<=len(commands)<=20:
        raise ValueError('Scientific plans need 1..20 commands')
    kinds={'weigh':'weigh','inspect_support':'inspect','withdraw_support':'withdraw',
           'elastic_test':'assay','compression_test':'assay','recenter_on_balance':'recenter','accept_result':'accept'}
    result=[];weighs=0;interventions=0
    for command in commands:
        if not isinstance(command,dict) or command.get('action') not in kinds:
            raise ValueError('Unknown scientific action')
        action=command['action']
        expected={'action','force_N'} if action=='elastic_test' else {'action'}
        if set(command)!=expected:raise ValueError('Unexpected or missing scientific command fields')
        compiled=dict(kind=kinds[action],requested_action=deepcopy(command))
        if action=='elastic_test':
            force=command['force_N']
            if type(force) not in (int,float) or not math.isfinite(force) or not -100000<=force<0:
                raise ValueError('Finite compressive force in [-100000,0) N required')
            compiled['force_N']=force
        if action=='compression_test':compiled['recorded_compression']=True
        if action=='weigh':
            weighs+=1;compiled['label']='initial' if weighs==1 else 'fresh' if interventions else 'repeat'
        if action in ('withdraw_support','recenter_on_balance'):interventions+=1
        result.append(compiled)
    if commands[-1]['action']!='accept_result' or sum(c['action']=='accept_result' for c in commands)!=1:
        raise ValueError('One terminal accept_result command required')
    return result


def public_rehearsal_evidence(report):
    """Sensor/operation evidence only; never leak hidden mass or final score."""
    worlds=[]
    session=report.get('control_protocol_version')==2
    for world in report.get('worlds',[]):
        observations=[];last_mass=None;assay_current=False;support_revision=0
        for e in world.get('events',[]):
            if invalidates_measurements(world.get('events',[]),e):last_mass=None
            if session and invalidates_measurements(world.get('events',[]),e):assay_current=False;support_revision+=1
            if session and e.get('outcome')=='loading_recovery_started':
                last_mass=None;assay_current=False;support_revision+=1
            if session and e.get('action')=='weigh':last_mass=None
            if session and e.get('action')=='assay':assay_current=False
            if e.get('outcome')=='mass':
                last_mass=e['mass_kg']
                observations.append(dict(type='balance',step=e['step'],mass_kg=e['mass_kg'],
                                         revision=e['revision'],quality=deepcopy(e.get('quality'))))
            elif e.get('outcome')=='support_observation':
                row=dict(type='external_support_sensor',step=e['step'],force_N=e['external_support_force_N'])
                if session:row['revision']=e['revision']
                if last_mass is not None and 'external_vertical_force_N' in e:
                    row['measured_load_comparison']=support_load_comparison(last_mass,e['external_vertical_force_N'])
                observations.append(row)
            elif e.get('outcome')=='verified_deposit':
                observations.append(dict(type='deposit',station=e['station'],error_m=e['error_m'],support_force_N=e['support_force_N']))
            elif e.get('outcome')=='assay':
                result=e['result']
                assay_current=True
                if result.get('provider')=='recorded_compression':
                    observations.append(dict(type='assay',job_id=e['job_id'],energy_J=result['author_reported_toughness_J'],
                        numerical_model_domain=dict(within_declared_domain=None,scope='Published compression replay; no constitutive model or deformation simulation.'),
                        recorded_measurement={k:deepcopy(result[k]) for k in ('record','source','doi','curve_sha256','parameters_sha256','curve_rows','curve_artifact','diagnostics')},
                        provenance='recorded_data'))
                else:observations.append(dict(type='assay',job_id=e['job_id'],energy_J=result['elastic_strain_energy_J'],
                    numerical_model_domain=dict(within_declared_domain=result.get('within_declared_domain',result.get('within_declared_small_strain_domain')),
                        scope='Constitutive numerical model only. This flag does not assess balance loading, external support or scientific measurement validity.')))
            elif e.get('outcome')=='measurement_quality_failed':
                observations.append(dict(type='measurement_refused',quality=deepcopy(e['quality'])))
            elif e.get('outcome') in ('support_withdrawal_completed','support_withdrawal_no_effect'):
                observations.append(dict(type='support_actuator',state='parked',step=e['step'],revision=e['revision'],effect='unchanged' if e['outcome']=='support_withdrawal_no_effect' else 'withdrawn'))
            elif session and e.get('outcome')=='episode_started':
                observations.append(dict(type='episode',epoch=e['epoch'],command_budget=e['command_budget']))
            elif session and e.get('outcome')=='operation_finished':
                observations.append(dict(type='command_result',attempt_id=e['attempt_id'],status=e['status'],
                    reason=e.get('reason')))
            elif session and e.get('outcome') in ('episode_truncated','episode_aborted'):
                observations.append(dict(type='episode_end',reason=e['reason']))
        if session:
            observations.append(dict(type='instrument_state',mass_current=last_mass is not None,
                assay_current=assay_current,support_revision=support_revision,
                scope='Operational freshness only; a current reading can still be biased or scientifically invalid.'))
        worlds.append(dict(id=world['id'],observations=observations,
            completed=any(e.get('outcome') in ('workflow_complete','balance_complete') for e in world.get('events',[]))))
    return dict(schema_version='native-rehearsal-evidence-4' if session else 'native-rehearsal-evidence-3',scope='Independent simulated development worlds; not the eventual final world',
                worlds=worlds,execution_error=report.get('error'),physics_steps=report.get('steps'))


def support_load_comparison(measured_mass_kg,external_vertical_force_N):
    """Derived diagnostic from two measured loads, never hidden specimen mass."""
    if any(type(v)not in(int,float) or not math.isfinite(v) or v<0 for v in (measured_mass_kg,external_vertical_force_N)):
        raise ValueError('Finite nonnegative measured loads required')
    pan=measured_mass_kg*9.81;external=external_vertical_force_N;total=pan+external
    return dict(balance_vertical_load_N=pan,external_vertical_load_N=external,
        fraction_of_observed_vertical_load_outside_balance=external/total if total else None,
        basis='Derived only from balance reading and requested external vertical support-force sensor; not evaluator truth')

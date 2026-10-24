"""Public native scientific skills; no evaluator mass, scores or repair policy."""
from copy import deepcopy
import math
from .room_scientific import route_for

SKILLS = (
    ('idle', None), ('start_delivery', None), ('weigh', {'kind': 'weigh'}),
    ('inspect_support', {'kind': 'inspect'}), ('withdraw_support', {'kind': 'withdraw'}),
    ('transfer_to_balance', {'kind': 'move_sample', 'destination_role': 'balance'}),
    ('transfer_to_compression', {'kind': 'move_sample', 'destination_role': 'compression'}),
    ('compress_8_percent', {'kind': 'assay', 'strain': .08, 'spatial_compression': True}),
    ('accept_and_archive', {'kind': 'accept'}), ('stop_unresolved', {'kind': 'unresolved'}),
)


def decode_skill(value, network):
    if type(value) is not int or not 0 <= value < len(SKILLS):
        raise ValueError('Exact registered native skill integer required')
    name, command = SKILLS[value]
    command = deepcopy(command)
    if command and 'destination_role' in command:
        role = command.pop('destination_role')
        command['destination'] = network['transfer']['destination'] if role == 'balance' else network['spatial_instrument']['station']
    return name, command


def refusal(command, state, network):
    """Operational interlocks only. A current mass is not certified accurate."""
    kind = command['kind']
    port = state.get('loaded_station')
    balance = network['transfer']['destination']
    compression = network['spatial_instrument']['station']
    if kind == 'weigh' and port != balance:
        return 'balance_requires_physically_verified_balance_custody'
    if kind == 'assay' and port != compression:
        return 'compression_requires_physically_verified_instrument_loading'
    if kind == 'accept':
        mass = state.get('mass')
        if mass is None or mass['revision'] != state['support_revision'] or state.get('assay') is None:
            return 'acceptance_requires_current_mass_and_completed_assay'
        if port not in (balance, compression):
            return 'archive_route_unavailable_from_current_station'
        try:
            route_for(network,port,network['spatial_instrument']['archive_station'])
        except ValueError:
            return 'archive_route_unavailable_from_current_station'
    if kind == 'move_sample':
        try:
            route_for(network,port,command['destination'])
        except ValueError:
            return 'no_declared_route_from_current_custody'
    return None


def public_state(state, events, network):
    mass = state.get('mass')
    support = next((e for e in reversed(events) if e.get('outcome') == 'support_observation'), None)
    custody_changed=bool(support and any(e.get('outcome')in('bilateral_grasp','verified_deposit')and e['step']>support['step']for e in events))
    assay = state.get('assay')
    value = dict(schema_version='native-scientific-skill-observation-1',
                 epoch=state['epoch'], ready_to_start=bool(state['ready']),
                 awaiting_action=bool(state.get('awaiting_action', False)),
                 running=bool(state['running']), terminal=bool(state['done']),
                 physically_verified_station=state.get('loaded_station')if any(e.get('outcome')=='verified_deposit'and e.get('station')==state.get('loaded_station')for e in events)else None,
                 configured_start_station=network['transfer']['source'],
                 support_revision=state.get('support_revision', 0),
                 mass=None if mass is None else dict(value_kg=mass['kg'], current=mass['revision'] == state['support_revision'], revision=mass['revision']),
                 external_support_sensor=None if support is None else dict(value_N=support['external_support_force_N'],
                     current=support['revision'] == state['support_revision']and not custody_changed,
                     revision=support['revision'], observed_step=support['step'],
                     currentness_basis='Support revision and no subsequent custody transition'),
                 assay=None if assay is None else dict(energy_J=assay['elastic_strain_energy_J'],
                     provider=assay['provider'], scope=assay['validity']),
                 latest_action_result=None if state.get('last_action_result')is None else {
                     key:value for key,value in state['last_action_result'].items()
                     if key in ('world','epoch','step','code','action','status','reason')},
                 last_physical_completion=None if state.get('last_physical_completion')is None else {
                     key:value for key,value in state['last_physical_completion'].items()
                     if key in ('world','epoch','step','code','action','status')},
                 actions=[dict(id=i, name=name) for i, (name, _) in enumerate(SKILLS)],
                 scope='Public operation evidence. Currentness is not accuracy. Hidden mass, scientific reward and future evaluation are excluded.')
    def finite(item):
        if isinstance(item, float) and not math.isfinite(item): raise ValueError('Nonfinite public native observation')
        if isinstance(item, dict):
            for v in item.values(): finite(v)
        if isinstance(item, list):
            for v in item: finite(v)
    finite(value)
    return value


STATUS_CODES=(None,'delivery_started','refused','stopped_unresolved','skill_enqueued','physical_skill_completed','idle')
REASON_CODES=(None,'laboratory_not_ready_to_start','another_physical_skill_is_active_or_episode_is_terminal',
              'balance_requires_physically_verified_balance_custody','compression_requires_physically_verified_instrument_loading',
              'acceptance_requires_current_mass_and_completed_assay','archive_route_unavailable_from_current_station',
              'no_declared_route_from_current_custody')


def vector_schema(network):
    return dict(fields=['ready_to_start','awaiting_action','running','terminal','mass_kg','mass_current',
                        'external_support_N','external_support_current','assay_energy_J','assay_observed',
                        'verified_station_id','latest_action_id','latest_action_status','latest_refusal_reason',
                        'last_completed_action_id','epoch'],
                stations=list(dict.fromkeys([network['transfer']['source'],network['transfer']['destination'],
                    network['spatial_instrument']['station'],network['spatial_instrument']['archive_station']])),
                status_codes=list(STATUS_CODES),reason_codes=list(REASON_CODES),
                missing_station_or_action=-1,scope='Public native observations; zero placeholders require their observed/current flags.')


def vector_observation(value,network):
    mass,support,assay=(value[k]for k in ('mass','external_support_sensor','assay'))
    result=value['latest_action_result'];complete=value['last_physical_completion'];stations=vector_schema(network)['stations']
    port=value['physically_verified_station']
    return [float(v)for v in (value['ready_to_start'],value['awaiting_action'],value['running'],value['terminal'],
        mass['value_kg']if mass else 0.,bool(mass and mass['current']),support['value_N']if support else 0.,
        bool(support and support['current']),assay['energy_J']if assay else 0.,bool(assay),
        stations.index(port)if port in stations else-1,result.get('code',-1)if result else-1,
        STATUS_CODES.index(result['status'])if result else 0,REASON_CODES.index(result.get('reason'))if result else 0,
        complete['code']if complete else-1,value['epoch'])]


def validate_world(world,count):
    if type(world)is not int or not 0<=world<count:raise ValueError('Exact own-world integer required')


def acknowledge(state,row,**updates):
    row.update(updates)
    state['last_action_result']={key:row[key]for key in ('world','epoch','step','code','action','status','reason')if key in row}
    if row['status']in('skill_enqueued','delivery_started'):
        state['active_scientific_operation']=dict(state['last_action_result'])
    return dict(state['last_action_result'])


def complete_operation(state,step):
    active=state.get('active_scientific_operation')
    if active:
        complete={**active,'status':'physical_skill_completed','step':step}
        state['last_physical_completion']=complete
        if state['last_action_result']['status']in('skill_enqueued','delivery_started'):
            state['last_action_result']=dict(complete)
        state['active_scientific_operation']=None


def terminal_kind(state):
    if not state.get('done'):return None
    if state.get('unresolved'):return 'unresolved'
    return 'valid_archive'if state.get('scientific_valid')else'invalid_science'

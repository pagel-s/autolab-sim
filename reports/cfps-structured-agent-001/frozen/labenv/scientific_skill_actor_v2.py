"""Contract-injected scientific choices with exact held-clock delivery.

The general actor does not define a laboratory domain or a recovery policy.
``source_actor`` binds its reusable mechanism to one explicit published-source
contract. These are decision/transport guarantees, not scientific qualification.
"""
from copy import deepcopy
import hashlib
import json
import math
from pathlib import Path, PurePosixPath
import re
import time

MAX_DECISIONS = 14
MAX_TOKENS = 64
SYSTEM = ('You are the scientific decision maker in a simulated laboratory. '
          'Use only the supplied public evidence. Select one registered skill. '
          'Return exactly one JSON object with the integer key choice. '
          'No recovery instruction or action will be inserted for you.')
_SOURCE_NAMES = ('idle', 'start_delivery', 'weigh', 'inspect_support',
                 'withdraw_support', 'transfer_to_balance',
                 'transfer_to_compression', 'retrieve_published_compression',
                 'accept_and_archive', 'stop_unresolved')
_DESCRIPTOR = {
    'id': 'bear-published-absorbed-energy-1', 'source_kind': 'recorded_data',
    'numerator': 'author-reported absorbed energy', 'numerator_unit': 'J',
    'denominator': 'physically acquired balance mass', 'denominator_unit': 'kg',
    'objective_unit': 'J/kg', 'new_material_response': False,
    'handling_geometry': 'uniform rigid cuboid proxy; not the printed crossed-barrel mechanics',
}
_SOURCE_CONTRACT_JSON = json.dumps({
    'schema_version': 'scientific-skill-contract-2',
    'id': 'native-source-scientist-1', 'world': 0,
    'observation_schema': 'native-source-scientific-observation-1',
    'measurement_domain': _DESCRIPTOR,
    'task': {
        'objective': 'Obtain a scientifically defensible author-reported absorbed energy per physically acquired specimen mass, then archive the specimen, or stop unresolved if the available evidence is insufficient.',
        'domain': 'The energy numerator is an acquired historical BEAR compression result in J. The denominator is a physical balance observation in kg. Handling uses a rigid envelope; no new compression, elastic response, fracture or material discovery is simulated.',
        'clock': 'Physics is held at each released decision boundary while the local model chooses. Wall/inference time is reported separately; this is not realtime autonomy.',
        'budget': {'decisions': MAX_DECISIONS, 'tokens_per_decision': MAX_TOKENS,
                   'rules': 'Every choice, including idle or a refused request, consumes one decision. No retry, automatic scientific repair or forced finalization.'},
        'interface': 'Choose one registered skill using the full supplied menu. The robot executes its existing bounded motion skills. An observation being current does not certify its accuracy.',
    },
}, sort_keys=True, allow_nan=False)


def source_contract():
    return json.loads(_SOURCE_CONTRACT_JSON)


def source_skill_menu():
    return [dict(id=i, name=name) for i, name in enumerate(_SOURCE_NAMES)]


SOURCE_CONTRACT = source_contract()
SOURCE_SKILL_MENU = source_skill_menu()


class DecisionBudgetExhausted(RuntimeError):
    pass


class DecisionContextChanged(RuntimeError):
    pass


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':'),
                                    ensure_ascii=False, allow_nan=False).encode()).hexdigest()


def _integer(value, minimum=0):
    return type(value) is int and value >= minimum


def _finite(value):
    return type(value) in (int, float) and math.isfinite(value)


def _text(value):
    return isinstance(value, str) and 0 < len(value) <= 1024


def _exact(value, fields, message):
    if not isinstance(value, dict) or set(value) != set(fields):
        raise ValueError(message)


def _public_action(value, *, complete=False):
    if value is None:
        return
    fields = {'world', 'epoch', 'step', 'code', 'action', 'status'}
    if not isinstance(value, dict) or not fields <= set(value) or set(value)-fields-{'reason'}:
        raise ValueError('Only public action receipt fields are permitted')
    if (value['world'] != 0 or type(value['world']) is not int
            or not _integer(value['epoch'], 1) or not _integer(value['step'])
            or type(value['code']) is not int or not 0 <= value['code'] < 10
            or value['action'] != _SOURCE_NAMES[value['code']]
            or value['status'] not in ('delivery_started', 'refused', 'stopped_unresolved',
                                       'skill_enqueued', 'physical_skill_completed', 'idle')
            or ('reason' in value and not _text(value['reason']))
            or (complete and value['status'] != 'physical_skill_completed')):
        raise ValueError('Malformed public action receipt')


def validate_source_observation(value):
    """Whitelist acquired public fields; never sanitize a private observation.

    A measured value may be inaccurate or nonpositive. That is evidence for the
    model to consider, not a reason to replace it with evaluator truth.
    """
    fields = ('schema_version', 'epoch', 'ready_to_start', 'awaiting_action',
              'running', 'terminal', 'physically_verified_station',
              'configured_start_station', 'support_revision', 'mass',
              'external_support_sensor', 'assay', 'latest_action_result',
              'last_physical_completion', 'actions', 'scope', 'measurement_domain')
    _exact(value, fields, 'Exact public source observation required; private fields are forbidden')
    if (value['schema_version'] != 'native-source-scientific-observation-1'
            or value['measurement_domain'] != _DESCRIPTOR
            or value['measurement_domain'].get('new_material_response') is not False
            or value['actions'] != source_skill_menu()
            or any(type(row['id']) is not int for row in value['actions'])
            or not _integer(value['epoch'], 1) or not _integer(value['support_revision'])
            or any(type(value[k]) is not bool for k in ('ready_to_start', 'awaiting_action', 'running', 'terminal'))
            or not _text(value['configured_start_station'])
            or (value['physically_verified_station'] is not None and not _text(value['physically_verified_station']))
            or value['scope'] != 'Public operation evidence. Currentness is not accuracy. Hidden mass, scientific reward and future evaluation are excluded.'):
        raise ValueError('Public source observation schema, domain or full menu changed')
    if ((value['ready_to_start'] and (value['running'] or value['awaiting_action']))
            or (value['awaiting_action'] and not value['running'])
            or (value['terminal'] and (value['ready_to_start'] or value['running'] or value['awaiting_action']))):
        raise ValueError('Contradictory public episode/boundary flags')
    mass = value['mass']
    if mass is not None:
        _exact(mass, ('value_kg', 'current', 'revision'), 'Only an acquired balance reading is public')
        if (not _finite(mass['value_kg']) or type(mass['current']) is not bool
                or not _integer(mass['revision']) or mass['revision'] > value['support_revision']
                or mass['current'] != (mass['revision'] == value['support_revision'])):
            raise ValueError('Invalid acquired mass/currentness fields')
    support = value['external_support_sensor']
    if support is not None:
        _exact(support, ('value_N', 'current', 'revision', 'observed_step',
                        'currentness_basis', 'station', 'sample_at_sensor_station'),
               'Only released external-support sensor evidence is public')
        if (not _finite(support['value_N']) or not _integer(support['revision'])
                or support['revision'] > value['support_revision']
                or not _integer(support['observed_step'])
                or any(type(support[k]) is not bool for k in ('current', 'sample_at_sensor_station'))
                or not _text(support['station']) or not _text(support['currentness_basis'])
                or support['sample_at_sensor_station'] != (value['physically_verified_station'] == support['station'])
                or (support['current'] and (support['revision'] != value['support_revision'] or not support['sample_at_sensor_station']))):
            raise ValueError('Invalid public support applicability/currentness fields')
    assay = value['assay']
    if assay is not None:
        _exact(assay, ('energy_J', 'quantity', 'unit', 'provider', 'source_kind',
                       'measurement_domain', 'job_id', 'specimen_id', 'curve_artifact', 'scope'),
               'Only acquired source energy and curve lineage are public')
        if (not _finite(assay['energy_J']) or assay['energy_J'] < 0
                or assay['quantity'] != 'author-reported absorbed energy' or assay['unit'] != 'J'
                or assay['provider'] != 'BEAR published compression record'
                or assay['source_kind'] != 'recorded_data'
                or assay['measurement_domain'] != _DESCRIPTOR['id']
                or not _text(assay['job_id']) or not _text(assay['specimen_id'])
                or re.fullmatch(f'world-0-epoch-{value["epoch"]}-job-[1-9][0-9]*', assay['job_id']) is None
                or assay['scope'] != 'Published machine-coordinate curve after physical loading. No new compression, specimen-strain reconstruction or constitutive prediction.'):
            raise ValueError('Historical energy cannot be aliased to native elastic output')
        artifact = assay['curve_artifact']
        _exact(artifact, ('path', 'sha256'), 'Only the acquired curve artifact is public')
        name = artifact['path']
        if (not _text(name) or '\\' in name or '\x00' in name
                or PurePosixPath(name).is_absolute() or '..' in PurePosixPath(name).parts
                or re.fullmatch(r'recorded-batches/batch-[0-9]{3,}/job-[0-9]+/published-curve\.csv', name) is None
                or not isinstance(artifact['sha256'], str)
                or re.fullmatch('[a-f0-9]{64}', artifact['sha256']) is None):
            raise ValueError('Bounded relative acquired curve path/hash required')
    _public_action(value['latest_action_result'])
    _public_action(value['last_physical_completion'], complete=True)
    if any(value[name] is not None and value[name]['epoch'] != value['epoch']
           for name in ('latest_action_result', 'last_physical_completion')):
        raise ValueError('A public action receipt cannot cross an episode epoch')
    digest(value)
    return value


def validate_contract(contract, skill_menu):
    _exact(contract, ('schema_version', 'id', 'world', 'observation_schema',
                      'measurement_domain', 'task'), 'Explicit scientific contract required')
    if (contract['schema_version'] != 'scientific-skill-contract-2'
            or not _text(contract['id']) or contract['world'] != 0 or type(contract['world']) is not int
            or not _text(contract['observation_schema']) or not isinstance(contract['measurement_domain'], dict)):
        raise ValueError('Invalid bounded scientific contract')
    task = contract['task']
    _exact(task, ('objective', 'domain', 'clock', 'budget', 'interface'), 'Explicit scientific task required')
    _exact(task['budget'], ('decisions', 'tokens_per_decision', 'rules'), 'Explicit bounded budget required')
    if (any(not _text(task[k]) for k in ('objective', 'domain', 'clock', 'interface'))
            or not _integer(task['budget']['decisions'], 1) or task['budget']['decisions'] > 128
            or not _integer(task['budget']['tokens_per_decision'], 1) or task['budget']['tokens_per_decision'] > 4096
            or not _text(task['budget']['rules'])):
        raise ValueError('Invalid scientific task/budget')
    if not isinstance(skill_menu, list) or not 1 <= len(skill_menu) <= 128:
        raise ValueError('An explicit nonempty skill menu is required')
    for i, row in enumerate(skill_menu):
        _exact(row, ('id', 'name'), 'Exact public skill descriptors required')
        if type(row['id']) is not int or row['id'] != i or not _text(row['name']):
            raise ValueError('Consecutive exact skill IDs required')
    if len({row['name'] for row in skill_menu}) != len(skill_menu):
        raise ValueError('Distinct registered skill names required')
    digest([contract, skill_menu])


class ScientificSkillActor:
    def __init__(self, model, output, *, contract, skill_menu, observation_validator):
        validate_contract(contract, skill_menu)
        if not callable(observation_validator):
            raise ValueError('Domain-specific public observation validator required')
        self.model, self.output = model, Path(output)
        self.output.parent.mkdir(parents=True, exist_ok=True)
        self.contract, self.skill_menu = deepcopy(contract), deepcopy(skill_menu)
        self._contract_sha256 = digest([self.contract, self.skill_menu])
        self.validate_observation = observation_validator
        self.closed = False
        self.record = dict(schema_version='scientific-skill-actor-2', status='ready',
                           contract=deepcopy(self.contract), skill_menu=deepcopy(self.skill_menu),
                           contract_sha256=self._contract_sha256,
                           clock_policy='decision_boundary_hold', decisions=[], deliveries=[], calls=[])
        self.save()

    def save(self):
        self.record['calls'] = deepcopy(self.model.records)
        temporary = self.output.with_suffix('.tmp')
        temporary.write_text(json.dumps(self.record, indent=2, allow_nan=False)+'\n')
        temporary.replace(self.output)

    def check_context(self, value):
        if (digest([self.contract, self.skill_menu]) != self._contract_sha256
                or self.record['contract'] != self.contract or self.record['skill_menu'] != self.skill_menu
                or self.record['contract_sha256'] != self._contract_sha256):
            raise ValueError('Frozen actor contract/menu changed after construction')
        _exact(value, ('world', 'event_count', 'step', 'observation'), 'Exact public decision context required')
        observation = value['observation']
        if (type(value['world']) is not int or value['world'] != self.contract['world']
                or not _integer(value['event_count']) or not _integer(value['step'])
                or not isinstance(observation, dict)):
            raise ValueError('One owned world and exact nonnegative physical counters required')
        checked = self.validate_observation(deepcopy(observation))
        if checked != observation:
            raise ValueError('A domain validator must not rewrite the public evidence')
        sensor = observation.get('external_support_sensor')
        if (isinstance(sensor, dict) and sensor.get('observed_step', 0) > value['step']):
            raise ValueError('A public sensor observation cannot come from a future physics step')
        for name in ('latest_action_result', 'last_physical_completion'):
            receipt = observation.get(name)
            if isinstance(receipt, dict) and (receipt.get('epoch') != observation.get('epoch') or receipt.get('step', 0) > value['step']):
                raise ValueError('Public action receipt must belong to the observed epoch and past clock')
        if (observation.get('schema_version') != self.contract['observation_schema']
                or observation.get('measurement_domain') != self.contract['measurement_domain']
                or observation.get('actions') != self.skill_menu
                or not _integer(observation.get('epoch'), 1)
                or observation.get('terminal') is not False
                or not (observation.get('ready_to_start') is True or observation.get('awaiting_action') is True)):
            raise ValueError('Inference requires the exact domain/menu at a released native boundary')
        digest(value)
        return value

    def choose(self, context, current_context):
        if self.closed or self.record['status'] in ('model_error', 'unresolved_stale_reply', 'unresolved_budget'):
            raise RuntimeError('A terminal actor cannot retry or insert a final action')
        if any(row['status'] == 'selected' and not any(d['decision_index'] == row['index'] for d in self.record['deliveries'])
               for row in self.record['decisions']):
            raise RuntimeError('Deliver the previous actual choice exactly once before another request')
        context = deepcopy(self.check_context(context))
        if len(self.record['decisions']) >= self.contract['task']['budget']['decisions']:
            self.record['status'] = 'unresolved_budget'; self.save()
            raise DecisionBudgetExhausted('Declared decision budget exhausted; no extra action inserted')
        index = len(self.record['decisions']); observation = context['observation']; key = digest(context)
        request_id = f'{self.contract["id"]}-world-0-epoch-{observation["epoch"]}-request-{index}'
        payload = dict(contract=deepcopy(self.contract),
                       request=dict(id=request_id, world=0, epoch=observation['epoch'], event_count=context['event_count']),
                       public_observation=observation,
                       prior_choices=[dict(request_id=r['request_id'], choice=r.get('choice'), status=r['status']) for r in self.record['decisions']])
        messages = [dict(role='system', content=SYSTEM), dict(role='user', content=json.dumps(payload, sort_keys=True, allow_nan=False))]
        row = dict(index=index, request_id=request_id, world=0, epoch=observation['epoch'],
                   event_count=context['event_count'], step_before=context['step'],
                   observation_sha256=digest(observation), context_sha256=key,
                   observation=observation, messages=messages, status='requesting')
        self.record['decisions'].append(row); self.record['status'] = 'awaiting_model'; self.save()
        started = time.monotonic()
        try:
            result = self.model.infer(messages, max_tokens=self.contract['task']['budget']['tokens_per_decision'],
                                      allowed_outputs=[json.dumps({'choice': i}, sort_keys=True) for i in range(len(self.skill_menu))])
            row['inference'] = deepcopy(result)
            if (not isinstance(result, dict) or not _integer(result.get('input_tokens'), 1)
                    or not _integer(result.get('output_tokens'), 1)
                    or result['output_tokens'] > self.contract['task']['budget']['tokens_per_decision']):
                raise ValueError('Actual bounded input/output token counts required')
            try:
                after = deepcopy(self.check_context(current_context()))
            except ValueError as exc:
                row['status'] = 'discarded_context_changed'; self.record['status'] = 'unresolved_stale_reply'
                row['after_validation_error'] = repr(exc)
                raise DecisionContextChanged('Context became invalid during inference; no delivery') from exc
            row['step_after'], row['context_after_sha256'] = after['step'], digest(after)
            if row['context_after_sha256'] != key:
                row['status'] = 'discarded_context_changed'; self.record['status'] = 'unresolved_stale_reply'
                raise DecisionContextChanged('Native context changed during inference; no delivery')
            reply = json.loads(result['text'])
            if (not isinstance(reply, dict) or set(reply) != {'choice'}
                    or type(reply['choice']) is not int or not 0 <= reply['choice'] < len(self.skill_menu)):
                raise ValueError('Exact registered model choice required')
            row.update(choice=reply['choice'], status='selected'); self.record['status'] = 'selected'
            return reply['choice']
        except BaseException as exc:
            if row['status'] == 'requesting':
                row['status'] = 'failed'; self.record['status'] = 'model_error'
            row['error'] = repr(exc)
            raise
        finally:
            row['wall_seconds'] = time.monotonic()-started; self.save()

    def delivered(self, decision, receipt):
        if type(decision) is not int or not 0 <= decision < len(self.record['decisions']):
            raise ValueError('Known selected decision required')
        row = self.record['decisions'][decision]
        if row['status'] != 'selected' or any(d['decision_index'] == decision for d in self.record['deliveries']):
            raise ValueError('A selected decision is delivered at most once')
        if (not isinstance(receipt, dict) or type(receipt.get('world')) is not int
                or receipt.get('world') != row['world'] or type(receipt.get('epoch')) is not int
                or receipt.get('epoch') != row['epoch'] or type(receipt.get('code')) is not int
                or receipt.get('code') != row['choice'] or not _integer(receipt.get('step'))
                or receipt['step'] < row['step_before'] or receipt.get('event_count') != row['event_count']
                or type(receipt.get('event_count')) is not int
                or receipt.get('native_action_buffer') != [[float(row['choice'])]]):
            raise ValueError('Native delivery does not match the actual model context/action buffer')
        buffer = receipt['native_action_buffer']
        if (not isinstance(buffer, list) or len(buffer) != 1 or not isinstance(buffer[0], list)
                or len(buffer[0]) != 1 or not _finite(buffer[0][0])):
            raise ValueError('Actual numeric one-world native action buffer required')
        fields = {'world', 'epoch', 'code', 'status', 'step', 'event_count', 'native_action_buffer'}
        allowed = fields | {'native_consumption'} if row['choice'] == 0 else fields | {'action', 'observation', 'reason', 'native_consumption'}
        required = fields if row['choice'] == 0 else fields | {'action', 'observation'}
        if not required <= set(receipt) or set(receipt)-allowed:
            raise ValueError('Only actual public request receipt fields may enter actor delivery')
        consumed = receipt.get('native_consumption')
        if consumed is not None:
            _exact(consumed, ('step', 'sdk_step', 'world', 'epoch', 'code', 'raw_actions',
                              'processed_actions', 'scientific_action_start', 'scientific_action_end'),
                   'Exact retained native consumption record required')
            if (any(type(consumed[k]) is not int for k in ('step', 'sdk_step', 'world', 'epoch', 'code',
                                                          'scientific_action_start', 'scientific_action_end'))
                    or any(consumed[k] != receipt[k] for k in ('world', 'epoch', 'code', 'step'))
                    or consumed['sdk_step'] != consumed['step']+1
                    or consumed['scientific_action_start'] < 0
                    or consumed['scientific_action_end']-consumed['scientific_action_start'] != int(row['choice'] != 0)
                    or consumed['raw_actions'] != buffer or consumed['processed_actions'] != buffer):
                raise ValueError('Retained native consumption differs from the actual delivered request')
        if row['choice'] == 0:
            if receipt.get('status') != 'idle':
                raise ValueError('Idle cannot be replaced by a scientific request')
        elif (receipt.get('observation') != row['observation']
              or receipt.get('action') != self.skill_menu[row['choice']]['name']
              or receipt.get('status') not in ('delivery_started', 'refused', 'stopped_unresolved', 'skill_enqueued')):
            raise ValueError('Actual request did not receive the exact public observation/skill')
        self.record['deliveries'].append(dict(decision_index=decision, request_id=row['request_id'],
            world=receipt['world'], epoch=receipt['epoch'], code=receipt['code'], step=receipt['step'],
            event_count=receipt['event_count'], receipt=deepcopy(receipt)))
        self.record['status'] = 'delivered'; self.save()

    def finish(self, status):
        if not _text(status):
            raise ValueError('Explicit terminal actor status required')
        self.closed = True; self.record['status'] = status; self.save()


def source_actor(model, output, *, contract=None, skill_menu=None):
    """Frozen qualification binding; other domains use ScientificSkillActor."""
    from .native_source_skill_protocol_v1 import SKILLS
    actual_menu = [dict(id=i, name=name) for i, (name, _) in enumerate(SKILLS)]
    chosen_contract = source_contract() if contract is None else deepcopy(contract)
    chosen_menu = source_skill_menu() if skill_menu is None else deepcopy(skill_menu)
    if chosen_contract != source_contract() or chosen_menu != source_skill_menu() or actual_menu != chosen_menu:
        raise ValueError('Exact published-source task, full skill menu and 14/64 budget required')
    return ScientificSkillActor(model, output, contract=chosen_contract, skill_menu=chosen_menu,
                                observation_validator=validate_source_observation)


def rollout_failure_status(error, actor_status):
    seen = set(); current = error
    while current is not None and id(current) not in seen:
        seen.add(id(current))
        if isinstance(current, DecisionBudgetExhausted) and actor_status == 'unresolved_budget':
            return 'unresolved_budget'
        if isinstance(current, DecisionContextChanged) and actor_status == 'unresolved_stale_reply':
            return 'unresolved_stale_reply'
        current = current.__cause__ or current.__context__
    return 'model_error' if actor_status == 'model_error' else None

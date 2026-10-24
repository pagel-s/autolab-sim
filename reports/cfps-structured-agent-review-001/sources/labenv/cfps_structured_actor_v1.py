"""Public-only CFPS domain commands and recorded structured native inference.

No scientific action is selected here. Grammar exposes the unchanged complete
catalog; malformed/truncated output fails without retry, repair or fallback.
"""
from copy import deepcopy
import json
import math
import time

from .cfps_action_codec_v1 import CFPSActionCodecV1
from .cfps_transfer_agent_v1 import ContextBoundedModel, project_public

MAX_EXPLANATION_CHARS = 800


def exact_json(text):
    def pairs(items):
        result = {}
        for key, value in items:
            if key in result:
                raise ValueError('Duplicate JSON field: '+key)
            result[key] = value
        return result
    return json.loads(text, object_pairs_hook=pairs,
                      parse_constant=lambda value: (_ for _ in ()).throw(ValueError('Nonfinite JSON value')))


def command_schema(codec):
    """Five syntax branches derived from every public command, never outcomes."""
    groups = {}
    for command in codec.commands():
        groups.setdefault(command['action'], []).append(command)
    branches = []
    for action, commands in sorted(groups.items()):
        fields = sorted(commands[0])
        if any(sorted(command) != fields for command in commands):
            raise ValueError('One exact field set per domain action required')
        properties = {field: dict(type='string', enum=sorted({command[field] for command in commands})) for field in fields}
        branches.append(dict(type='object', properties=properties, required=fields, additionalProperties=False))
    return dict(type='object', properties=dict(
        explanation=dict(type='string', minLength=1, maxLength=MAX_EXPLANATION_CHARS),
        command=dict(oneOf=branches)), required=['explanation', 'command'], additionalProperties=False)


def validate_schema(schema, value):
    """Fail-closed validator for exactly the bounded schema subset we emit."""
    if type(schema) is not dict:
        raise ValueError('Explicit schema object required')
    if set(schema) == {'oneOf'}:
        if type(schema['oneOf']) is not list or not schema['oneOf']:
            raise ValueError('Nonempty schema alternatives required')
        matches = 0
        for branch in schema['oneOf']:
            try:
                validate_schema(branch, value)
                matches += 1
            except ValueError:
                pass
        if matches != 1:
            raise ValueError('Exactly one command schema must match')
        return
    if schema.get('type') == 'object':
        if set(schema) != {'type', 'properties', 'required', 'additionalProperties'} or schema['additionalProperties'] is not False:
            raise ValueError('Exact bounded object schema required')
        properties, required = schema['properties'], schema['required']
        if type(properties) is not dict or type(required) is not list or any(type(k) is not str for k in required) or len(required) != len(set(required)) or set(required) != set(properties):
            raise ValueError('All object properties must be explicitly required')
        if type(value) is not dict or set(value) != set(required):
            raise ValueError('Exact structured reply fields required')
        for key, field in properties.items():
            validate_schema(field, value[key])
        return
    if schema.get('type') == 'string':
        if type(value) is not str or not set(schema).issubset({'type', 'enum', 'minLength', 'maxLength'}):
            raise ValueError('Explicit bounded string required')
        if 'enum' in schema:
            values = schema['enum']
            if type(values) is not list or not values or any(type(v) is not str for v in values) or len(values) != len(set(values)) or value not in values:
                raise ValueError('Unknown exact command field value')
        for field in ('minLength', 'maxLength'):
            if field in schema and (type(schema[field]) is not int or schema[field] < 0):
                raise ValueError('Finite explicit string bound required')
        if len(value) < schema.get('minLength', 0) or len(value) > schema.get('maxLength', len(value)):
            raise ValueError('Reply string exceeds declared bounds')
        return
    raise ValueError('Unsupported native response schema')


def parse_decision(text, codec):
    value = exact_json(text)
    validate_schema(command_schema(codec), value)
    codec.encode(value['command'])
    return value


def public_projection(public):
    """Lossless existing compact data, explicit full identities, no numeric menu."""
    codec = CFPSActionCodecV1(public)
    result = project_public(public)
    result['schema_version'] = 'cfps-structured-actor-1'
    ids = [row['recipe_id'] for row in public['candidate_recipes']]
    result.pop('complete_menu')
    result['conditioning_columns'] = result['conditioning_columns'][1:]
    result['conditioning_table'] = [row[1:] for row in result['conditioning_table']]
    for context, acquired in result['acquired_target_observations'].items():
        acquired['recipes'] = {ids[int(index)]: row for index, row in acquired['recipes'].items()}
    result['all_prior_actions'] = [dict(index=event['index'], command=deepcopy(event['action']),
        outcome=event['response']['outcome'], new_acquisitions=event['response']['new_acquisitions'],
        cached=event['response'].get('cached', False)) for event in public['events']]
    result['source'] = dict(doi=public['doi'], revision=public['source_revision'],
        provider='historical_source_acquisition', physical_execution=False, new_empirical_experiments=0)
    result['data_revision'] = public['budget']['spent']
    result['decision_budget'] = deepcopy(public['gym_decision_budget'])
    result['reward_contract'] = deepcopy(public['gym_reward_contract'])
    result['command_interface'] = dict(number_of_commands=len(codec.commands()),
        action_fields={name: sorted(next(c for c in codec.commands() if c['action'] == name))
                       for name in sorted({c['action'] for c in codec.commands()})},
        recipe_identity='Use an exact full recipe_id from conditioning_table; every111 recipe remains selectable.',
        context_identity='Acquire only the explicit target_contexts, using their exact names.',
        abstention=codec.decode(336),
        abstention_reason_scope='Fixed Gym protocol text, not the model explanation.',
        refusal_semantics='All commands remain available. Missing evidence or exhausted acquisition budget is handled by the unchanged environment, and still consumes a decision.')
    return result


def decision_messages(projection):
    return [dict(role='system', content='You operate a historical cell-free protein-expression transfer environment. Choose one laboratory-domain command from its complete public interface. Return only a JSON object with a brief explanation and the exact command. Use the released evidence, units, context identities, resource limits and tool semantics. Local-reference ratios are not absolute output comparisons across lysates. Source acquisitions and cached reads are not new biological preparations. No hidden target outcomes are available. The interface-authored abstention reason is a protocol constant; your explanation is separate.'),
            dict(role='user', content=json.dumps(projection, sort_keys=True, separators=(',', ':'), allow_nan=False))]


def validate_native_response(request, response):
    """Structured validation without the frozen adapter's integer-choice rule."""
    tokens = response.get('tokens')
    predicted, evaluated = response.get('tokens_predicted'), response.get('tokens_evaluated')
    if (type(response.get('content')) is not str or type(tokens) is not list or not tokens
        or any(type(v) is not int or v < 0 for v in tokens) or type(predicted) is not int
        or predicted != len(tokens) or not 0 < predicted <= request['n_predict']
        or type(evaluated) is not int or evaluated <= 0):
        raise ValueError('Complete actual native token evidence required')
    value = exact_json(response['content'])
    validate_schema(request['json_schema'], value)
    return value


class StructuredCPUModel(ContextBoundedModel):
    """Actual pinned native CPU calls with a new structured reply contract."""
    def infer_command(self, messages, codec, *, max_tokens=512):
        if type(max_tokens) is not int or not 128 <= max_tokens <= 1024:
            raise ValueError('Explicit output budget128..1024 required')
        index = len(self.records)
        folder = self.output/f'call-{index:03d}'
        folder.mkdir(exist_ok=False)
        schema = command_schema(codec)
        row = dict(index=index, status='requesting', messages=deepcopy(messages),
                   settings=dict(max_tokens=max_tokens, response_schema=schema))
        def save():
            path = folder/'record.json'; temp = path.with_suffix('.tmp')
            temp.write_text(json.dumps(row, indent=2, allow_nan=False)+'\n'); temp.replace(path)
        save(); started = time.monotonic()
        try:
            row['before'] = self.identity()
            row['template_request'] = dict(messages=deepcopy(messages), chat_template_kwargs=dict(enable_thinking=False)); save()
            row['template_response'] = self.http('/apply-template', row['template_request'])
            request = dict(prompt=row['template_response']['prompt'], n_predict=max_tokens,
                temperature=0, seed=0, return_tokens=True, cache_prompt=False, json_schema=schema)
            if type(request['prompt']) is not str or not request['prompt']:
                raise ValueError('Actual native prompt required')
            row['native_request'] = request; save()
            response = self.http('/completion', request)
            row['native_response'] = response; save()
            row['after'] = self.identity()
            validate_native_response(request, response)
            parse_decision(response['content'], codec)
            inference = dict(text=response['content'], seconds=time.monotonic()-started,
                input_tokens=response['tokens_evaluated'], output_tokens=response['tokens_predicted'],
                model=self.model_id, revision=self.revision, compute_device='cpu',
                transport='native_llama_cpp', record=f'call-{index:03d}/record.json')
            if not math.isfinite(inference['seconds']) or inference['seconds'] <= 0:
                raise ValueError('Actual inference duration required')
            row.update(status='completed', inference=inference); save()
            self.records.append(deepcopy(row))
            return inference
        except BaseException as exc:
            row.update(status='failed', error=repr(exc)); save()
            raise

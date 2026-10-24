"""Explicit public CFPS command contracts; syntax selection is not a policy.

These contracts share the unchanged historical source/Gym scientific task.
Version selection is predeclared by the runner, never inferred from outcomes.
"""
from dataclasses import dataclass
from copy import deepcopy
import json

from .cfps_action_codec_v1 import CFPSActionCodecV1
from .cfps_action_codec_v2 import CFPSActionCodecV2
from .cfps_structured_actor_v1 import public_projection as original_projection
from .cfps_structured_actor_v1 import decision_messages as original_messages

V1 = 'cfps-explicit-reason-command-1'
V2 = 'cfps-unary-abstention-command-2'


def unary_projection(public):
    result = deepcopy(original_projection(public))
    codec = CFPSActionCodecV2(public)
    result['schema_version'] = 'cfps-unary-actor-2'
    result['actor_contract'] = V2
    interface = result['command_interface']
    interface.pop('abstention')
    interface.pop('abstention_reason_scope')
    interface['action_fields'] = {name: sorted(next(command for command in codec.commands() if command['action'] == name))
        for name in sorted({command['action'] for command in codec.commands()})}
    interface['execution_receipts'] = 'Selected commands, actual Gym execution receipts and model explanations are recorded separately.'
    result['action_contract']['abstain'] = 'End without a recipe recommendation; no parameters.'
    return result


def unary_messages(projection):
    return [dict(role='system', content='You operate a historical cell-free protein-expression transfer environment. Choose one laboratory-domain command from its complete public interface. Return only a JSON object with a brief explanation and the exact command. Use the released evidence, units, context identities, resource limits and tool semantics. Local-reference ratios are not absolute output comparisons across lysates. Source acquisitions and cached reads are not new biological preparations. No hidden target outcomes are available. Your selected command, explanation and actual execution receipt are separate records.'),
        dict(role='user', content=json.dumps(projection, sort_keys=True, separators=(',', ':'), allow_nan=False))]


@dataclass(frozen=True)
class ActorContract:
    name: str
    codec: type
    projection: object
    messages: object


def get_contract(name):
    if type(name) is not str:
        raise ValueError('Explicit versioned actor contract required')
    choices = {V1: ActorContract(V1, CFPSActionCodecV1, original_projection, original_messages),
               V2: ActorContract(V2, CFPSActionCodecV2, unary_projection, unary_messages)}
    try:
        return choices[name]
    except KeyError as exc:
        raise ValueError('Unknown actor contract; no automatic fallback') from exc

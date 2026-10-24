"""Lossless structured commands for the existing historical CFPS Gym catalog.

This pure codec reads only a released public observation. It does not filter
actions, inspect hidden measurements, select a policy or alter Gym semantics.
"""
import json
import re

from .cfps_lysate_transfer_v1 import REVISION, SOURCES
from .cfps_transfer_agent_v1 import recipe_order, selected_action


GYM_ABSTENTION_REASON = 'Policy selected explicit Gymnasium abstention action336.'
_FIELDS = {
    'acquire_controls': {'action', 'context'},
    'acquire_recipe': {'action', 'context', 'recipe_id'},
    'analyze': {'action'},
    'recommend': {'action', 'recipe_id'},
    'abstain': {'action', 'reason'},
}


def _key(command):
    return json.dumps(command, sort_keys=True, separators=(',', ':'), allow_nan=False)


class CFPSActionCodecV1:
    """Encode domain commands into unchanged Gym actions and decode them back.

    Build from json.loads(observation['public_json']) after reset. Recipe and
    context order bind to that actual released catalog. This is not source
    authentication or a filesystem/security boundary.
    """

    def __init__(self, public):
        if type(public) is not dict or public.get('schema_version') != 'cfps-lysate-transfer-1' or public.get('source_revision') != REVISION:
            raise ValueError('Versioned released CFPS observation required')
        conditioning = public.get('conditioning_context')
        targets = public.get('target_contexts')
        if type(conditioning) is not str or conditioning not in SOURCES or type(targets) is not list or len(targets) != 2 or any(type(c) is not str for c in targets):
            raise ValueError('Explicit conditioning and two target context strings required')
        if set(targets) != set(SOURCES) - {conditioning}:
            raise ValueError('Exactly the two distinct nonconditioning contexts required')
        rows = public.get('candidate_recipes')
        if type(rows) is not list or any(type(row) is not dict or type(row.get('recipe_id')) is not str or re.fullmatch(r'recipe-[0-9a-f]{24}', row['recipe_id']) is None for row in rows):
            raise ValueError('Complete explicit recipe identities required')
        try:
            ids = recipe_order(public)
        except (KeyError, TypeError) as exc:
            raise ValueError('Complete unique ordered recipe catalog required') from exc
        # Reuse the existing full actor catalog, which is independently checked
        # against every actual Gym action. No target readings are consulted.
        catalog = {'candidate_recipes': [{'recipe_id': r} for r in ids], 'target_contexts': targets[:]}
        commands = [selected_action(catalog, i, GYM_ABSTENTION_REASON) for i in range(337)]
        self._commands = tuple(_key(command) for command in commands)
        self._indices = {command: i for i, command in enumerate(self._commands)}
        if len(self._indices) != 337:
            raise ValueError('Catalog must be a one-to-one full337 mapping')

    def decode(self, index):
        """Return a fresh exact domain command; booleans/floats are not indices."""
        if type(index) is not int or not 0 <= index < 337:
            raise ValueError('Exact integer Gym action0..336 required')
        return json.loads(self._commands[index])

    def encode(self, command):
        """Require one exact complete command; refusals remain selectable."""
        if type(command) is not dict or type(command.get('action')) is not str:
            raise ValueError('Explicit structured action object required')
        action = command['action']
        if action not in _FIELDS or set(command) != _FIELDS[action] or any(type(value) is not str for value in command.values()):
            raise ValueError('Exact action fields with explicit string values required')
        try:
            return self._indices[_key(command)]
        except KeyError as exc:
            raise ValueError('Unknown recipe/context or command outside this exact Gym catalog') from exc

    def commands(self):
        """All337 commands, in existing Gym order; no mask, ranking or labels."""
        return tuple(self.decode(i) for i in range(337))

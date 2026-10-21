"""Adapter to the existing loopback server; same interface for either workflow."""
from .facility import Facility


def action_schema():
    variants = []
    types = {'refine': {'type': 'boolean'}, 'seconds': {'type': 'number', 'exclusiveMinimum': 0, 'maximum': 86400},
             'offset': {'type': 'integer', 'minimum': 0}, 'limit': {'type': 'integer', 'minimum': 1, 'maximum': 32}}
    for name, fields in Facility.ACTIONS.items():
        variants.append(dict(type='object', properties={
            'action': {'const': name}, **{k: types.get(k, {'type': 'string'}) for k in sorted(fields)}},
            required=['action', *sorted(fields)], additionalProperties=False))
    return {'$schema': 'https://json-schema.org/draft/2020-12/schema', 'oneOf': variants}


class FacilityAPI:
    def __init__(self, facility):
        self.facility = facility

    def observe(self):
        return self.facility.observe()

    def reset(self):
        return self.facility.reset(), {'api_version': 'facility-1', 'evidence_mode': self.facility.backend.evidence_mode}

    def step(self, action):
        before = self.facility.success
        obs, info = self.facility.step(action)
        reward = float(obs['success'] and not before) - (.01 if not info['accepted'] else 0)
        return obs, reward, obs['terminated'] or obs['success'], obs['truncated'], info

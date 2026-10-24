"""Mission API: planning, device actions, and one final scientific submission."""
from .facility_api import action_schema as facility_schema


def action_schema():
    schema=facility_schema()
    for action,field in (('submit_plan','plan'),('submit_science','submission')):
        schema['oneOf'].append(dict(type='object',properties={'action':{'const':action},field:{'type':'object'}},
                                    required=['action',field],additionalProperties=False))
    schema['oneOf'].append(dict(type='object',properties={'action':{'const':'rehearse'},
        'plan':{'type':'object'},'trials':{'type':'integer','minimum':1,'maximum':4},
        'recover_release':{'type':'boolean'}},required=['action','plan','trials','recover_release'],additionalProperties=False))
    return schema


class ProtocolAPI:
    def __init__(self,session):self.session=session
    def observe(self):return self.session.observe()
    def reset(self):return self.session.reset(),dict(api_version='protocol-1',evidence_mode='operational_contract')
    def step(self,action):
        obs,feedback=self.session.step(action)
        done=obs['finished'] or (obs.get('success',False) and not obs['scientific_submission_required'])
        # Scientific evaluation is withheld until the episode is over; no scalar proxy for validity.
        return obs,0.,done,obs.get('truncated',False),feedback

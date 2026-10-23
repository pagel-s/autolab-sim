from copy import deepcopy
import unittest
from integrations.arena.furnished_interactive_audit_v1 import projection_matches
from labenv.native_skill_protocol import public_state

NETWORK={"transfer":{"source":"prep","destination":"balance"},"spatial_instrument":{"station":"compression","archive_station":"archive"}}
STATE=dict(epoch=1,ready=False,running=True,done=False,awaiting_action=True,loaded_station=None,support_revision=0,mass=None,assay=None)


class NativeInteractiveSnapshotTests(unittest.TestCase):
    def test_inspection_result_in_same_step_does_not_leak_into_prior_observation(self):
        events=[dict(step=10,world=0,epoch=1,outcome='scientific_skill_enqueued',action='inspect_support'),
                dict(step=10,outcome='support_observation',external_support_force_N=.05,revision=0)]
        rows=[dict(step=10,world=0,epoch=1,code=3,event_count=0,status='skill_enqueued',action='inspect_support',
                   observation=public_state(STATE,[],NETWORK))]
        self.assertTrue(projection_matches(rows,events,NETWORK))
        wrong=deepcopy(rows);wrong[0]['observation']['external_support_sensor']={'value_N':.05}
        self.assertFalse(projection_matches(wrong,events,NETWORK))

    def test_same_step_withdrawal_cannot_retroactively_clear_request_mass(self):
        events=[dict(step=5,outcome='mass',mass_kg=.003,revision=0),
                dict(step=10,world=0,epoch=1,outcome='scientific_skill_enqueued',action='withdraw_support'),
                dict(step=10,outcome='support_withdrawal_started')]
        rows=[dict(step=10,world=0,epoch=1,code=4,event_count=1,status='skill_enqueued',action='withdraw_support',
                   observation=public_state({**STATE,'mass':{'kg':.003,'revision':0}},events[:1],NETWORK))]
        self.assertTrue(projection_matches(rows,events,NETWORK))
        wrong=deepcopy(rows);wrong[0]['observation']['mass']=None
        self.assertFalse(projection_matches(wrong,events,NETWORK))


if __name__=='__main__':unittest.main()

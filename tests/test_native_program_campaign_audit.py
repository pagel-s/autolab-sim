from copy import deepcopy
import json
from pathlib import Path
import unittest

from labenv.native_program_campaign_audit import replay_agent,qualification_flags,admission_links

ROOT=Path(__file__).resolve().parents[1]


class NativeCampaignReplayTests(unittest.TestCase):
    def fixture(self):
        folder=ROOT/'reports/program-rehearsal-campaign-001';agent=json.loads((folder/'agent.json').read_text());records={}
        for i,r in enumerate(agent['rehearsals']):records[f'rehearsal-{i:03d}']=dict(program=deepcopy(agent['initial_program']),profile=r['profile'],public=deepcopy(r['public']))
        return agent,records

    def test_actual_failed_campaign_replays_without_upgrading_failure_to_science(self):
        agent,records=self.fixture();result=replay_agent(agent,agent['task'],agent['public_profiles'],records)
        self.assertTrue(result['execution_integrity_passed']);self.assertFalse(result['finalization_requested']);self.assertEqual(result['actual_model_calls'],16);self.assertEqual(len(result['completed_rehearsals_verified']),2)

    def test_changed_released_observation_rejected_against_actual_tool_history(self):
        agent,records=self.fixture();records['rehearsal-000']['public']['worlds'][3]['observations'].append(dict(type='invented'))
        with self.assertRaises(ValueError):replay_agent(agent,agent['task'],agent['public_profiles'],records)

    def test_substituted_model_reply_rejected_against_actual_tool_history(self):
        agent,records=self.fixture();agent['decisions'][0]['calls'][1]['inference']['text']='{"choice": 0}'
        with self.assertRaises((ValueError,KeyError)):replay_agent(agent,agent['task'],agent['public_profiles'],records)

    def test_failed_source_or_owner_cannot_retain_subordinate_qualification(self):
        linked=dict(fresh_rehearsals_qualified=True,final_transfer_qualified=True,scientific_success_qualified=True)
        self.assertTrue(all(qualification_flags(True,linked).values()))
        self.assertFalse(any(qualification_flags(False,linked).values()))

    def test_self_hashed_case_or_initial_graph_substitution_is_still_rejected(self):
        agent,_=self.fixture();reservation=json.loads((ROOT/'configs/experiments/program-rehearsal-reservation-v3.json').read_text())
        initial=deepcopy(agent['initial_program']);bank={r['public']['id']:deepcopy(r['cases'])for r in reservation['profiles']};bank['evaluation']=deepcopy(reservation['evaluation']['cases'])
        self.assertTrue(all(c['passed']for c in admission_links(agent,reservation,initial,bank)))
        bank['evaluation']['cases'][0]['support_height_delta_m']+=1e-8
        self.assertFalse(all(c['passed']for c in admission_links(agent,reservation,initial,bank)))
        bank['evaluation']=deepcopy(reservation['evaluation']['cases']);initial['max_steps']+=1
        self.assertFalse(all(c['passed']for c in admission_links(agent,reservation,initial,bank)))


if __name__=='__main__':unittest.main()

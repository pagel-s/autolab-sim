"""Reject consequential mutations of an actual completed native episode journal."""
from copy import deepcopy
import json
from pathlib import Path
import unittest
from labenv.native_session_audit import audit_episode

ROOT=Path(__file__).resolve().parents[1]


class EpisodeAudit(unittest.TestCase):
    def setUp(self):
        folder=ROOT/'reports/native-session-fixture-001/session'
        self.physical=json.loads((folder/'physical/qualification.json').read_text())
        self.episode=next(e for e in self.physical['completed_episodes'] if e['id']==1 and e['epoch']==1)
        self.trace=json.loads((folder/'client-world-1.json').read_text())

    def failed(self,episode=None,trace=None):
        return [c['name'] for c in audit_episode(self.physical,episode or self.episode,trace or self.trace)['checks'] if not c['passed']]

    def test_real_episode_passes_and_biased_accepted_mass_fails(self):
        self.assertEqual(self.failed(),[])
        e=deepcopy(self.episode)
        next(r for r in reversed(e['events']) if r.get('outcome')=='mass')['mass_kg']=.003
        self.assertTrue(any('score' in name or 'lineage' in name for name in self.failed(e)))

    def test_cross_epoch_job_and_wrong_load_are_rejected(self):
        e=deepcopy(self.episode)
        next(r for r in e['events'] if r.get('outcome')=='assay_submitted')['job_id']='world-1-epoch-0-job-1'
        self.assertTrue(any('epoch' in name for name in self.failed(e)))
        e=deepcopy(self.episode)
        next(r for r in e['events'] if r.get('outcome')=='assay_submitted')['parameters']['force_N']=-31.
        self.assertTrue(any('numerical' in name for name in self.failed(e)))

    def test_hidden_context_and_unearned_reward_are_rejected(self):
        trace=deepcopy(self.trace)
        next(r for r in trace['events'] if r.get('kind')=='action' and r['epoch']==1)['observation']['observations'].append(dict(type='oracle',true_mass_kg=.008))
        self.assertTrue(any('context' in name for name in self.failed(trace=trace)))
        e=deepcopy(self.episode);e['terminal_evaluation']['reward']=0.
        self.assertTrue(any('reward' in name for name in self.failed(e)))

    def test_unstable_mass_is_not_qualified_even_when_the_number_matches_truth(self):
        e=deepcopy(self.episode)
        next(r for r in reversed(e['events']) if r.get('outcome')=='mass')['quality']['stable_samples']=1
        self.assertTrue(any('qualified_acquisition' in name for name in self.failed(e)))


if __name__=='__main__':unittest.main()

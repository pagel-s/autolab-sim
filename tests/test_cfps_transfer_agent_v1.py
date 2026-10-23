from copy import deepcopy
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from labenv.biology_repeat_validation import FEATURES
from labenv.cfps_lysate_transfer_v1 import LysateTransferCampaign, TransferSources
from labenv.cfps_transfer_agent_v1 import ContextBoundedModel, project_public, selected_action
from labenv.cfps_transfer_agent_audit_v1 import tokenizer_binding
from labenv.quantized_cpu_inference import NativeCPUModel

ROOT = Path(__file__).resolve().parents[1]


class AgentContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.sources = TransferSources(ROOT/'.cache/active_learning_cell_free')

    def test_every_source_composition_is_losslessly_decodable_without_target_data(self):
        public = LysateTransferCampaign(self.sources).observe(); p = project_public(public)
        self.assertEqual(len(p['conditioning_table']), 111)
        for cells in p['conditioning_table']:
            row = dict(zip(p['conditioning_columns'], cells)); recipe = row['recipe_id']
            composition = {f: p['composition_constant_fields'][f] if f in p['composition_constant_fields'] else
                           p['composition_levels'][f][row[f]] for f in FEATURES}
            self.assertEqual(composition, public['conditioning_observations']['recipes'][recipe]['composition'])
        self.assertEqual(p['acquired_target_observations'], {'PS': dict(controls=None, recipes={}), 'DH5': dict(controls=None, recipes={})})

    def test_full337_choices_preserve_every_recipe_context_and_actual_abstention_reason(self):
        public = LysateTransferCampaign(self.sources).observe()
        actions = [selected_action(public, i, 'Actual model reason.') for i in range(337)]
        acquisitions = [a for a in actions if a['action'] == 'acquire_recipe']
        recommendations = [a for a in actions if a['action'] == 'recommend']
        self.assertEqual(len(acquisitions), 222); self.assertEqual(len(recommendations), 111)
        self.assertEqual(len({(a['context'], a['recipe_id']) for a in acquisitions}), 222)
        self.assertEqual(actions[-1], dict(action='abstain', reason='Actual model reason.'))
        self.assertEqual(actions[224], dict(action='analyze'))
        with self.assertRaises(ValueError): selected_action(public, True, '')
        with self.assertRaises(ValueError): selected_action(public, 337, '')

    def test_source_only_projection_and_complete_actual_choice_history(self):
        c = LysateTransferCampaign(self.sources); r = sorted(self.sources.recipes)[0]
        c.apply(dict(action='acquire_recipe', context='PS', recipe_id=r))
        c.apply(dict(action='acquire_recipe', context='PS', recipe_id=r))
        c.apply(dict(action='analyze'))
        p = project_public(c.observe())
        self.assertEqual(len(p['all_prior_actions']), 3)
        self.assertTrue(p['all_prior_actions'][1]['cached'])
        self.assertEqual(p['all_prior_actions'][1]['new_acquisitions'], 0)
        self.assertEqual(len(p['acquired_target_observations']['PS']['recipes']), 1)
        self.assertFalse(p['acquired_target_observations']['DH5']['recipes'])
        self.assertEqual(p['last_requested_analysis']['result'], c.events[-1]['response']['analysis'])
        self.assertTrue(p['last_requested_analysis_current'])
        self.assertNotIn('oracle', json.dumps(p))

    def test_native_context_overflow_refuses_before_completion_without_truncation(self):
        with tempfile.TemporaryDirectory() as folder:
            client = ContextBoundedModel.__new__(ContextBoundedModel)
            client.output = Path(folder); client.capacity = 8; client.preflights = []; client.identity = lambda: {'exact': True}
            calls = []
            def http(_, path, payload):
                calls.append((path, deepcopy(payload)))
                return dict(tokens=[1]*7)
            with patch.object(NativeCPUModel, 'http', http):
                with self.assertRaises(ValueError): client.http('/completion', dict(prompt='full exact prompt', n_predict=2))
            self.assertEqual([r[0] for r in calls], ['/tokenize'])
            self.assertEqual(calls[0][1], dict(content='full exact prompt', add_special=True, parse_special=True))
            self.assertEqual(client.preflights[0]['status'], 'failed')

    def test_prompt_count_mismatch_retains_actual_completed_reply_as_failure(self):
        with tempfile.TemporaryDirectory() as folder:
            client = ContextBoundedModel.__new__(ContextBoundedModel)
            client.output = Path(folder); client.capacity = 16384; client.preflights = []; client.identity = lambda: {'exact': True}
            reply = dict(content='actual model text', tokens_evaluated=5)
            def http(_, path, payload): return dict(tokens=[1,2,3]) if path == '/tokenize' else reply
            with patch.object(NativeCPUModel, 'http', http):
                with self.assertRaises(ValueError): client.http('/completion', dict(prompt='exact', n_predict=2))
            self.assertEqual(client.preflights[0]['completion_response'], reply)
            self.assertEqual(client.preflights[0]['status'], 'failed')

    def test_completed_real_token_proof_cannot_be_reattributed_to_other_service_or_vocabulary(self):
        fixture = json.loads((ROOT/'tests/fixtures/cfps-tokenizer-binding-v1.json').read_text())
        runtime, proof, records, token, exchanges = [fixture[k] for k in ('runtime', 'proof', 'records', 'token', 'exchanges')]
        self.assertTrue(tokenizer_binding(runtime, proof, records, token, exchanges))
        for field, value in [('model_sha256', '0'*64), ('vocabulary_size', token['vocabulary_size']+1), ('eos_id', token['eos_id']+1)]:
            altered = deepcopy(token); altered[field] = value
            self.assertFalse(tokenizer_binding(runtime, proof, records, altered, exchanges))
        altered = deepcopy(token); altered['final_identity']['pid'] += 1
        self.assertFalse(tokenizer_binding(runtime, proof, records, altered, exchanges))


if __name__ == '__main__': unittest.main()

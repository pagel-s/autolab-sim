"""Adversarial whole-receipt fixtures; no actual model messages are synthesized."""
from copy import deepcopy
import json
import math
from pathlib import Path
import sys
import unittest
from strict_replay import HERE, ROOT, StrictReplayError, audit_trajectory, canonical, decode_json, digest, frozen_modules


class StrictReplayTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.modules = frozen_modules()
        cls.model = cls.modules['acquired_analysis'].AtomicModel()
        plan = json.loads((HERE / 'plan.json').read_text())
        # Case1 nominal is an actual accepted scientifically wrong conclusion.
        row = next(r for r in plan['trajectories'] if r['case_index'] == 1 and r['policy'] == 'nominal')
        cls.trace = json.loads((ROOT / row['public_trace']).read_text())
        evaluator = json.loads((ROOT / row['evaluator_bundle']).read_text())
        cls.private, cls.score = evaluator['private'], evaluator['score']
        cls.rejected_fixtures = []
        cls.generated_audit_fixtures = []

    def rehash(self, trace, private=None):
        value = deepcopy(self.private if private is None else private)
        value['public_trace_sha256'] = digest(trace)
        return value

    def reject(self, trace, private=None, score=None):
        proposed_private = self.rehash(trace, private)
        try:
            audit_trajectory(proposed_private, trace, score, model=self.model)
        except StrictReplayError as error:
            self.rejected_fixtures.append(dict(test=self._testMethodName, evaluator_only=True,
                never_agent_input=True, mutated_private=proposed_private, mutated_trace=deepcopy(trace),
                mutated_score=deepcopy(score), actual_rejection=str(error),
                is_original_actor_trajectory=False))
        else:
            self.fail('Consistently rehashed counterexample was admitted')

    def make_env(self):
        return self.modules['environment'].SyntheticXRDEpisode(
            self.private['config'], self.modules['environment'].EpisodeTruth(**self.private['truth']),
            model=self.model)

    def cache_fixture(self):
        env = self.make_env()
        env.step(deepcopy(self.trace[0]['command']))
        env.step(deepcopy(self.trace[1]['command']))
        env.step(deepcopy(self.trace[1]['command']))
        env.step(deepcopy(self.trace[2]['command']))
        return env.evaluator_record(), env.public_trace()

    def test_saved_actual_nominal_exact_replay(self):
        report = audit_trajectory(self.private, self.trace, self.score, model=self.model)
        self.assertTrue(report['complete_canonical_receipts_and_states_equal'])
        self.assertEqual(report['decisions_compared'], 3)

    def test_execution_pass_does_not_promote_wrong_science(self):
        report = audit_trajectory(self.private, self.trace, self.score, model=self.model)
        self.assertTrue(report['numeric_score']['accepted_biased_fraction'])
        self.assertFalse(report['numeric_score']['scientifically_correct_within_declared_synthetic_tolerance'])
        self.assertFalse(report['actual_model_wire_qualified'])
        self.assertEqual(report['new_agent_observations'], 0)

    def test_consistently_rehashed_extra_final_field_rejected(self):
        trace = deepcopy(self.trace)
        trace[-1]['command']['invented_field'] = 'not-a-valid-domain-command'
        trace[-1]['receipt']['public_state']['final']['invented_field'] = 'not-a-valid-domain-command'
        self.reject(trace)

    def test_consistently_rehashed_malformed_final_type_rejected(self):
        trace = deepcopy(self.trace)
        trace[-1]['command']['anatase_mass_fraction'] = True
        trace[-1]['receipt']['public_state']['final']['anatase_mass_fraction'] = True
        self.reject(trace)

    def test_fabricated_coherent_valid_command_refusal_rejected(self):
        env = self.make_env()
        refused = env.step(dict(action='unsupported'))
        forged = [dict(command=deepcopy(self.trace[0]['command']), receipt=refused)]
        # Counter/state/refusal are internally coherent but not this command.
        self.reject(forged)

    def test_invented_accepted_operation_rejected(self):
        trace = deepcopy(self.trace)
        trace[0]['command'] = dict(action='invent_a_synthetic_read')
        self.reject(trace)

    def test_changed_analysis_estimate_in_all_public_copies_rejected(self):
        trace = deepcopy(self.trace)
        def mutate(value):
            if isinstance(value, dict):
                if value.get('id') == 'analysis-000' and 'estimate' in value:
                    value['estimate']['anatase_mass_fraction'] = .81234
                    value['estimate']['rutile_mass_fraction'] = .18766
                for row in value.values():
                    mutate(row)
            elif isinstance(value, list):
                for row in value:
                    mutate(row)
        mutate(trace)
        self.reject(trace)

    def test_changed_analysis_revision_in_all_copies_rejected(self):
        trace = deepcopy(self.trace)
        for entry in trace:
            receipt = entry['receipt']
            if 'analysis' in receipt:
                receipt['analysis']['data_revision'] = 99
            for analysis in receipt['public_state']['analyses']:
                analysis['data_revision'] = 99
        self.reject(trace)

    def test_private_projection_injection_rejected(self):
        trace = deepcopy(self.trace)
        for entry in trace:
            entry['receipt']['public_state']['private_truth'] = deepcopy(self.private['truth'])
        self.reject(trace)

    def test_consistent_raw_count_mutation_rejected(self):
        trace = deepcopy(self.trace)
        trace[0]['receipt']['observation']['counts'][0] += 1
        for entry in trace:
            for observation in entry['receipt']['public_state']['observations']:
                if observation['id'] == 'scan-000':
                    observation['counts'][0] += 1
        self.reject(trace)

    def test_actual_cache_behavior_fixture_exactly_replays(self):
        private, trace = self.cache_fixture()
        result = audit_trajectory(private, trace, model=self.model)
        self.assertEqual(trace[2]['receipt']['effect'], 'cached_analysis')
        self.assertEqual(result['replayed_saved_acquisitions'], 1)
        self.assertEqual(result['new_experimental_acquisitions'], 0)
        self.generated_audit_fixtures.append(dict(kind='cache_behaviour_audit_fixture',
            is_original_actor_trajectory=False, new_agent_observations=0,
            evaluator_only=True, never_agent_input=True, private=private, public_trace=trace,
            exact_replay_result=result))

    def test_invented_cache_cost_or_new_evidence_rejected(self):
        private, trace = self.cache_fixture()
        trace[2]['receipt']['time_cost_ticks'] = 100
        trace[2]['receipt']['new_observations'] = 1
        self.reject(trace, private)

    def test_mutated_cached_analysis_rejected(self):
        private, trace = self.cache_fixture()
        trace[2]['receipt']['analysis']['estimate']['poisson_deviance'] += 1
        self.reject(trace, private)

    def test_extra_envelope_field_rejected(self):
        trace = deepcopy(self.trace)
        trace[0]['model_explanation'] = 'Not an actual model message; forbidden in this domain envelope.'
        self.reject(trace)

    def test_missing_receipt_field_rejected(self):
        trace = deepcopy(self.trace)
        del trace[0]['receipt']['new_observations']
        self.reject(trace)

    def test_fabricated_postterminal_trace_entry_rejected(self):
        env = self.make_env()
        for entry in self.trace:
            env.step(deepcopy(entry['command']))
        command = dict(action='abstain')
        extra = env.step(command)
        trace = deepcopy(self.trace) + [dict(command=command, receipt=extra)]
        self.reject(trace)

    def test_changed_private_seed_rejected(self):
        private = deepcopy(self.private)
        private['truth']['seed'] += 1
        self.reject(deepcopy(self.trace), private)

    def test_changed_independent_numeric_score_rejected(self):
        score = deepcopy(self.score)
        score['scientifically_correct_within_declared_synthetic_tolerance'] = True
        self.reject(deepcopy(self.trace), score=score)

    def test_fabricated_accepted_unavailable_analysis_ids_rejected(self):
        trace = deepcopy(self.trace)
        trace[1]['command']['unknown_ids'] = ['unacquired']
        self.reject(trace)

    def test_audit_never_mutates_original_objects(self):
        before = canonical(dict(private=self.private, trace=self.trace, score=self.score))
        audit_trajectory(self.private, self.trace, self.score, model=self.model)
        self.assertEqual(before, canonical(dict(private=self.private, trace=self.trace, score=self.score)))

    def test_duplicate_wire_members_rejected_before_projection(self):
        raw = b'{"action":"abstain","action":"report_fraction"}'
        with self.assertRaises(StrictReplayError):
            decode_json(raw)
        self.rejected_fixtures.append(dict(test=self._testMethodName,
            mutated_raw_JSON=raw.decode(), actual_rejection='Duplicate JSON member rejected before projection',
            is_original_actor_trajectory=False))

    def test_nonfinite_wire_values_rejected_before_projection(self):
        raw = b'{"anatase_mass_fraction":NaN}'
        with self.assertRaises(StrictReplayError):
            decode_json(raw)
        self.rejected_fixtures.append(dict(test=self._testMethodName,
            mutated_raw_JSON=raw.decode(), actual_rejection='Nonfinite JSON constant rejected before projection',
            is_original_actor_trajectory=False))

    def test_positive_and_negative_float_overflow_rejected(self):
        for raw in (b'{"value":1e400}', b'{"value":-1e400}'):
            with self.assertRaises(StrictReplayError):
                decode_json(raw)
            self.rejected_fixtures.append(dict(test=self._testMethodName,
                mutated_raw_JSON=raw.decode(), actual_rejection='Floating-point overflow rejected before projection',
                is_original_actor_trajectory=False))

    def test_nested_float_overflow_rejected(self):
        raw = b'{"outer":[{"value":1e400}]}'
        with self.assertRaises(StrictReplayError):
            decode_json(raw)
        self.rejected_fixtures.append(dict(test=self._testMethodName,
            mutated_raw_JSON=raw.decode(), actual_rejection='Nested overflow rejected by parse_float hook',
            is_original_actor_trajectory=False))

    def test_large_finite_floats_remain_legal_JSON_numbers(self):
        result = decode_json(b'{"positive":1e308,"negative":-1e308}')
        self.assertTrue(math.isfinite(result['positive']))
        self.assertTrue(math.isfinite(result['negative']))
        self.assertEqual(result['positive'], 1e308)
        self.assertEqual(result['negative'], -1e308)
        self.assertEqual(decode_json(canonical(result)), result)

    def test_default_integer_digit_limit_is_not_bypassed(self):
        limit = sys.get_int_max_str_digits()
        self.assertGreater(limit, 0)
        raw = '{"integer":' + '1' * (limit + 1) + '}'
        with self.assertRaises(ValueError):
            decode_json(raw)


if __name__ == '__main__':
    unittest.main(verbosity=2)

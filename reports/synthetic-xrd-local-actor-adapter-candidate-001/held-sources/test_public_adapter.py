"""Pure fixtures: reopen retained public JSON, never simulate or fit a scan."""
from copy import deepcopy
import hashlib
import importlib.util
import json
from pathlib import Path
import unittest

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
spec = importlib.util.spec_from_file_location('xrd_public_adapter_candidate_001', HERE/'public_adapter.py')
adapter = importlib.util.module_from_spec(spec)
spec.loader.exec_module(adapter)
PUBLIC = ROOT/'reports/synthetic-xrd-benchmark-validation-001/validation/case-001/reference_and_reacquisition-public.json'
PUBLIC_SHA = '5541bc10ff8e66404bc807334372afabc974bed2f63b5ddc3eaad92cab26af3e'


def load_public():
    raw = PUBLIC.read_bytes()
    if hashlib.sha256(raw).hexdigest() != PUBLIC_SHA:
        raise AssertionError('Original retained public fixture changed')
    return json.loads(raw)


def initial_fixture(trace):
    """Constructed test initial state, not advertised as a saved actual record."""
    state = deepcopy(trace[0]['receipt']['public_state'])
    state.update(data_revision=0, observations=[], analyses=[], time_spent_ticks=0,
                 acquisitions_used=0, decisions_used=0, final=None,
                 terminated=False, truncated=False)
    return state


class RecordedPublicBackend:
    """Replay ONLY pre-existing JSON transitions; cannot generate measurements."""
    def __init__(self, state, transitions=()):
        self.state = deepcopy(state)
        self.transitions = deepcopy(list(transitions))
        self.calls = []

    def observe(self):
        return deepcopy(self.state)

    def step(self, command):
        if not self.transitions:
            raise AssertionError('No pre-existing public transition supplied')
        entry = self.transitions.pop(0)
        if adapter.canonical(command) != adapter.canonical(entry['command']):
            raise AssertionError('Adapter changed original domain command')
        self.calls.append(deepcopy(command))
        self.state = deepcopy(entry['receipt']['public_state'])
        return deepcopy(entry['receipt'])

    def __getattr__(self, name):
        raise AssertionError('Nonpublic backend access attempted: ' + name)


class PublicAdapterTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.trace = load_public()
        cls.state = deepcopy(cls.trace[-2]['receipt']['public_state'])

    def project(self, state=None):
        return adapter.projection(deepcopy(self.state if state is None else state),
                                  interaction_budget=222, interactions_used=0)

    def test_all_original_actions_settings_scans_and_analyses_retained(self):
        payload = self.project()
        self.assertEqual(payload['available_actions'], self.state['available_actions'])
        self.assertEqual(payload['config'], self.state['config'])
        self.assertEqual(payload['analyses'], self.state['analyses'])
        self.assertEqual([x['id'] for x in payload['observations']],
                         [x['id'] for x in self.state['observations']])
        self.assertEqual(payload['original_public_state_sha256'], adapter.digest(self.state))
        for projected, original in zip(payload['observations'], self.state['observations']):
            self.assertNotIn('counts', projected)
            self.assertNotIn('edges_degree', projected)
            self.assertEqual(projected['observation_sha256'], adapter.digest(original))
            self.assertEqual(projected['total_counts'], sum(original['counts']))

    def test_every_bin_of_all_three_actual_scans_reconstructs_exactly(self):
        before = adapter.digest(self.state)
        for scan in self.state['observations']:
            counts, edges = [], []
            for start in range(0, len(scan['counts']), adapter.MAX_READ_BINS):
                count = min(adapter.MAX_READ_BINS, len(scan['counts'])-start)
                result = adapter.read_scan_bins(self.state, dict(action='read_scan_bins',
                    scan_id=scan['id'], start_bin=start, count=count))
                counts.extend(result['counts'])
                edges.extend(result['edges_degree'] if not edges else result['edges_degree'][1:])
                self.assertEqual(result['new_observations'], 0)
                self.assertEqual(result['new_independent_preparations'], 0)
                self.assertEqual(result['time_cost_ticks'], 0)
                self.assertEqual(result['domain_decision_cost'], 0)
            self.assertEqual(counts, scan['counts'])
            self.assertEqual(edges, scan['edges_degree'])
        self.assertEqual(adapter.digest(self.state), before)

    def test_read_is_idempotent_and_defensive_without_backend_step(self):
        backend = RecordedPublicBackend(self.state)
        tool = adapter.PublicToolAdapter(backend)
        command = dict(action='read_scan_bins', scan_id='scan-000', start_bin=0, count=128)
        before = adapter.digest(backend.observe())
        first = tool.step(command)
        second = tool.step(command)
        self.assertEqual(first['result'], second['result'])
        self.assertEqual(backend.calls, [])
        self.assertEqual(adapter.digest(backend.observe()), before)
        self.assertEqual(second['public_state']['adapter_budget']['interactions_used'], 2)
        self.assertEqual(second['public_state']['decisions_used'], self.state['decisions_used'])
        first['result']['counts'][0] = -99
        self.assertNotEqual(tool.audit_transcript()[0]['response']['result']['counts'][0], -99)

    def test_read_bounds_types_extras_and_unacquired_ids_refuse_without_clipping(self):
        valid = dict(action='read_scan_bins', scan_id='scan-000', start_bin=0, count=1)
        mutations = [dict(count=0), dict(count=129), dict(count=True), dict(start_bin=True),
                     dict(start_bin=-1), dict(start_bin=266, count=2), dict(scan_id='scan-999'),
                     dict(scan_id='scan-001-evaluator-only'), dict(extra='secret'), dict(count=1.0)]
        for mutation in mutations:
            with self.subTest(mutation=mutation), self.assertRaises(adapter.PublicAdapterError):
                adapter.read_scan_bins(self.state, valid | mutation)

    def test_refused_bin_read_counts_only_adapter_interaction(self):
        backend = RecordedPublicBackend(self.state)
        tool = adapter.PublicToolAdapter(backend)
        result = tool.step(dict(action='read_scan_bins', scan_id='not-acquired', start_bin=0, count=5))
        self.assertFalse(result['accepted'])
        self.assertEqual(result['effect'], 'adapter_read_refused')
        self.assertEqual(result['adapter_interaction_cost'], 1)
        for key in ('new_observations', 'new_independent_preparations', 'time_cost_ticks', 'domain_decision_cost'):
            self.assertEqual(result[key], 0)
        self.assertEqual(backend.calls, [])

    def test_complete_saved_domain_sequence_forwarded_without_receipt_rewriting(self):
        backend = RecordedPublicBackend(initial_fixture(self.trace), self.trace)
        tool = adapter.PublicToolAdapter(backend)
        for entry in self.trace:
            original = adapter.canonical(entry)
            response = tool.step(entry['command'])
            saved = tool.audit_transcript()[-1]
            self.assertEqual(saved['original_domain_receipt'], entry['receipt'])
            self.assertEqual(response['effect'], entry['receipt']['effect'])
            self.assertEqual(response['time_cost_ticks'], entry['receipt']['time_cost_ticks'])
            self.assertEqual(response['domain_decision_cost'], entry['receipt']['decision_cost'])
            self.assertEqual(original, adapter.canonical(entry))
        self.assertEqual(len(backend.calls), 6)
        self.assertEqual(tool.observe()['final'], self.trace[-1]['command'])
        self.assertEqual(len(tool.observe()['interaction_history']), 6)

    def test_malformed_domain_command_refusal_passes_through_unchanged(self):
        initial = initial_fixture(self.trace)
        after = deepcopy(initial)
        after['decisions_used'] = 1
        command = {'action':'acquire', 'specimen':'unknown', 'window':'missing', 'exposure':1, 'extra':True}
        receipt = dict(accepted=False, effect='refused', new_observations=0,
            new_independent_preparations=0, time_cost_ticks=0, decision_cost=1,
            error='Exact admitted specimen/window/exposure required', public_state=after)
        backend = RecordedPublicBackend(initial, [dict(command=command, receipt=receipt)])
        tool = adapter.PublicToolAdapter(backend)
        response = tool.step(command)
        self.assertFalse(response['accepted'])
        self.assertEqual(response['error'], receipt['error'])
        self.assertEqual(tool.audit_transcript()[0]['original_domain_receipt'], receipt)
        self.assertEqual(tool.observe()['interaction_history'][0]['command'], command)

    def test_cached_analysis_fixture_preserves_zero_new_data_and_time(self):
        # A labelled constructed protocol fixture; not an additional actual fit.
        before = deepcopy(self.trace[1]['receipt']['public_state'])
        after = deepcopy(before)
        after['decisions_used'] += 1
        command = deepcopy(self.trace[1]['command'])
        receipt = dict(accepted=True, effect='cached_analysis', new_observations=0,
            new_independent_preparations=0, time_cost_ticks=0, decision_cost=1,
            analysis=deepcopy(before['analyses'][0]), public_state=after)
        backend = RecordedPublicBackend(before, [dict(command=command, receipt=receipt)])
        tool = adapter.PublicToolAdapter(backend)
        response = tool.step(command)
        self.assertEqual(response['effect'], 'cached_analysis')
        self.assertEqual(response['new_observations'], 0)
        self.assertEqual(response['time_cost_ticks'], 0)
        self.assertEqual(response['public_state']['analyses'], before['analyses'])

    def test_separate_budget_never_enlarges_original_domain_budget(self):
        backend = RecordedPublicBackend(self.state)
        tool = adapter.PublicToolAdapter(backend, interaction_budget=1)
        first = tool.step(dict(action='read_scan_bins', scan_id='scan-000', start_bin=0, count=1))
        second = tool.step({'action':'abstain'})
        self.assertTrue(first['accepted'])
        self.assertFalse(second['accepted'])
        self.assertEqual(second['adapter_interaction_cost'], 0)
        self.assertEqual(backend.calls, [])
        self.assertEqual(tool.observe()['config'], self.state['config'])

    def test_default_budget_derived_only_from_public_config(self):
        tool = adapter.PublicToolAdapter(RecordedPublicBackend(self.state))
        self.assertEqual(tool.observe()['adapter_budget']['interaction_budget'], 222)
        empty = adapter.PublicToolAdapter(RecordedPublicBackend(initial_fixture(self.trace)))
        self.assertEqual(empty.observe()['adapter_budget']['interaction_budget'], 222)

    def test_terminal_original_episode_refuses_without_backend_or_extra_step(self):
        terminal = self.trace[-1]['receipt']['public_state']
        backend = RecordedPublicBackend(terminal)
        tool = adapter.PublicToolAdapter(backend)
        response = tool.step({'action':'abstain'})
        self.assertFalse(response['accepted'])
        self.assertEqual(response['adapter_interaction_cost'], 0)
        self.assertEqual(tool.observe()['final'], terminal['final'])
        self.assertEqual(backend.calls, [])

    def test_projection_manifest_binds_complete_original_public_records(self):
        payload = self.project()
        manifest = adapter.projection_manifest(self.state, payload)
        self.assertEqual(manifest['complete_acquired_ids'], ['scan-000', 'scan-001', 'scan-002'])
        self.assertEqual(manifest['complete_analysis_ids'], ['analysis-000', 'analysis-001'])
        self.assertEqual(manifest['projection_sha256'], adapter.digest(payload))
        self.assertFalse(manifest['candidate_or_acquisition_filtering'])
        payload['original_public_state_sha256'] = '0'*64
        with self.assertRaises(adapter.PublicAdapterError):
            adapter.projection_manifest(self.state, payload)

    def test_private_top_nested_provenance_and_fit_injections_rejected(self):
        attacks = []
        value = deepcopy(self.state); value['truth'] = {'fraction':.35}; attacks.append(value)
        value = deepcopy(self.state); value['config']['seed'] = 42; attacks.append(value)
        value = deepcopy(self.state); value['observations'][0]['latent_means'] = [123]; attacks.append(value)
        value = deepcopy(self.state); value['observations'][0]['provenance']['true_gain'] = 1000; attacks.append(value)
        value = deepcopy(self.state); value['analyses'][0]['estimate']['true_fraction'] = .35; attacks.append(value)
        value = deepcopy(self.state); value['analyses'][0]['estimate']['fitted_common_gain'] = {'truth':.35}; attacks.append(value)
        value = deepcopy(self.state); value['private_evaluator_oracle_included'] = True; attacks.append(value)
        for index, value in enumerate(attacks):
            with self.subTest(attack=index), self.assertRaises(adapter.PublicAdapterError):
                self.project(value)

    def test_private_evaluator_record_cannot_be_used_as_observation(self):
        with self.assertRaises(adapter.PublicAdapterError):
            self.project({'evaluator_only':True, 'never_agent_input':True, 'truth':{'fraction':.35}})

    def test_fitted_calibration_kept_but_never_relabeled_latent_truth(self):
        payload = self.project()
        self.assertEqual(payload['analyses'][1]['calibration'], self.state['analyses'][1]['calibration'])
        self.assertFalse(payload['analyses'][1]['calibration']['uncertainty_coverage_qualified'])
        self.assertIsNone(payload['analyses'][1]['calibration']['confidence_interval'])
        self.assertFalse(payload['scientific_claims']['empirical_validation'])
        self.assertFalse(payload['scientific_claims']['actual_model_wire_qualified'])

    def test_refusal_and_retrieval_history_kept_without_vector_echo(self):
        tool = adapter.PublicToolAdapter(RecordedPublicBackend(self.state))
        tool.step(dict(action='read_scan_bins', scan_id='scan-000', start_bin=0, count=128))
        tool.step(dict(action='read_scan_bins', scan_id='not-acquired', start_bin=0, count=1))
        history = tool.observe()['interaction_history']
        self.assertEqual(len(history), 2)
        self.assertEqual(history[0]['effect']['effect'], 'existing_scan_bin_read')
        self.assertIn('existing_bins_read', history[0]['effect'])
        self.assertNotIn('counts', history[0]['effect']['existing_bins_read'])
        self.assertEqual(history[1]['effect']['effect'], 'adapter_read_refused')
        self.assertIn('error', history[1]['effect'])
        self.assertEqual(len(tool.audit_transcript()[0]['response']['result']['counts']), 128)

    def test_context_limit_exact_boundary_no_truncation(self):
        result = adapter.context_admission(15872, 512, 16384)
        self.assertEqual(result['headroom_tokens'], 0)
        with self.assertRaises(adapter.PublicAdapterError):
            adapter.context_admission(15873, 512, 16384)
        for args in [(True,512,16384), (1,0,16384), (1,512,0), (1.0,512,16384)]:
            with self.assertRaises(adapter.PublicAdapterError):
                adapter.context_admission(*args)

    def test_byte_bound_is_explicit_transport_gate_not_token_estimate(self):
        payload = self.project()
        original = adapter.canonical(payload)
        self.assertEqual(adapter.bounded_projection_bytes(payload, len(original)), original)
        with self.assertRaises(adapter.PublicAdapterError):
            adapter.bounded_projection_bytes(payload, len(original)-1)
        self.assertEqual(adapter.canonical(payload), original)

    def test_nonfinite_counts_bool_and_fit_hash_mutations_rejected(self):
        for mutation in ('count-bool', 'edge-inf', 'estimate-nan', 'fit-input-hash'):
            value = deepcopy(self.state)
            if mutation == 'count-bool': value['observations'][0]['counts'][0] = True
            if mutation == 'edge-inf': value['observations'][0]['edges_degree'][0] = float('inf')
            if mutation == 'estimate-nan': value['analyses'][0]['estimate']['anatase_mass_fraction'] = float('nan')
            if mutation == 'fit-input-hash': value['analyses'][0]['estimate']['input_observation_sha256']['scan-000'] = '0'*64
            with self.subTest(mutation=mutation), self.assertRaises(adapter.PublicAdapterError):
                self.project(value)

    def test_defensive_copies_prevent_projection_or_transcript_state_mutation(self):
        backend = RecordedPublicBackend(self.state)
        tool = adapter.PublicToolAdapter(backend)
        original = adapter.digest(backend.observe())
        payload = tool.observe()
        payload['config']['decision_budget'] = 999
        payload['analyses'][0]['estimate']['anatase_mass_fraction'] = -1
        tool.step(dict(action='read_scan_bins', scan_id='scan-000', start_bin=0, count=1))
        transcript = tool.audit_transcript()
        transcript[0]['command']['scan_id'] = 'changed'
        self.assertEqual(adapter.digest(backend.observe()), original)
        self.assertEqual(tool.audit_transcript()[0]['command']['scan_id'], 'scan-000')

    def test_exact_public_adapter_replay_retains_full_domain_trace_separately(self):
        initial = initial_fixture(self.trace)
        tool = adapter.PublicToolAdapter(RecordedPublicBackend(initial, self.trace))
        for entry in self.trace:
            tool.step(entry['command'])
            if entry['receipt']['effect'] == 'new_acquisition':
                tool.step(dict(action='read_scan_bins', scan_id=entry['receipt']['observation']['id'],
                               start_bin=0, count=8))
        transcript = tool.audit_transcript()
        before = adapter.canonical(transcript)
        result = adapter.audit_public_adapter_transcript(initial, transcript, interaction_budget=222)
        self.assertEqual(result['interactions_compared'], 9)
        self.assertEqual(result['original_domain_trace'], self.trace)
        self.assertEqual(result['domain_trace_sha256'], adapter.digest(self.trace))
        self.assertFalse(result['domain_execution_qualified'])
        self.assertFalse(result['actual_model_wire_qualified'])
        self.assertTrue(result['separate_strict_domain_replay_required'])
        self.assertEqual(adapter.canonical(transcript), before)

    def test_public_adapter_replay_rejects_read_count_projection_or_cost_mutations(self):
        tool = adapter.PublicToolAdapter(RecordedPublicBackend(self.state))
        tool.step(dict(action='read_scan_bins', scan_id='scan-000', start_bin=0, count=8))
        original = tool.audit_transcript()
        for mutation in ('read-count', 'projected-fit', 'read-cost', 'private-field', 'manifest'):
            changed = deepcopy(original)
            row = changed[0]
            if mutation == 'read-count':
                row['response']['result']['counts'][0] += 1
                raw = deepcopy(row['response']['result']); raw.pop('returned_slice_sha256')
                row['response']['result']['returned_slice_sha256'] = adapter.digest(raw)
            if mutation == 'projected-fit': row['projected_public_state']['analyses'][0]['estimate']['anatase_mass_fraction'] = .9
            if mutation == 'read-cost': row['response']['new_observations'] = 1
            if mutation == 'private-field': row['projected_public_state']['truth'] = .35
            if mutation == 'manifest': row['manifest']['complete_acquired_ids'].pop()
            with self.subTest(mutation=mutation), self.assertRaises(adapter.PublicAdapterError):
                adapter.audit_public_adapter_transcript(self.state, changed, interaction_budget=222)

    def test_adapter_audit_does_not_promote_consistent_domain_forgery(self):
        # Deliberately fabricated but structurally public refusal. This pure
        # representation layer cannot authenticate it and explicitly says so;
        # frozen strict domain replay is mandatory before execution acceptance.
        initial = initial_fixture(self.trace)
        after = deepcopy(initial); after['decisions_used'] = 1
        command = {'action':'abstain'}
        receipt = dict(accepted=False, effect='refused', new_observations=0,
            new_independent_preparations=0, time_cost_ticks=0, decision_cost=1,
            error='Fabricated refusal test object', public_state=after)
        tool = adapter.PublicToolAdapter(RecordedPublicBackend(initial, [dict(command=command, receipt=receipt)]))
        tool.step(command)
        result = adapter.audit_public_adapter_transcript(initial, tool.audit_transcript(), interaction_budget=222)
        self.assertTrue(result['original_domain_receipts_are_unauthenticated_inputs_to_this_audit'])
        self.assertFalse(result['domain_execution_qualified'])
        self.assertTrue(result['separate_strict_domain_replay_required'])


if __name__ == '__main__':
    unittest.main(verbosity=2)

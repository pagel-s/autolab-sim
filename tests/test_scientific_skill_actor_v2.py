"""Contract/transport tests only; test replies are not actual model inference."""
from copy import deepcopy
import json
from pathlib import Path
import tempfile
import unittest

from labenv.native_measurement_domain_v1 import RecordedCompressionDomain
from labenv.native_source_skill_protocol_v1 import public_state
from labenv.scientific_skill_actor_v2 import (
    ScientificSkillActor, source_actor, source_contract, source_skill_menu,
    validate_source_observation, DecisionContextChanged, DecisionBudgetExhausted,
    MAX_DECISIONS, MAX_TOKENS, rollout_failure_status,
)

NETWORK = {'transfer': {'source': 'preparation', 'destination': 'balance'},
           'spatial_instrument': {'station': 'compression', 'archive_station': 'archive'}}


def context(*, acquired=False):
    state = dict(epoch=1, ready=not acquired, running=acquired, done=False,
                 awaiting_action=acquired, support_revision=0,
                 mass={'kg': .0012, 'revision': 0} if acquired else None,
                 assay=None, loaded_station='balance' if acquired else None)
    events = []
    if acquired:
        state['assay'] = dict(schema_version='native-recorded-compression-observation-1',
            measurement_kind='bear-recorded-specific-absorption', source_kind='recorded_data',
            author_reported_energy_J=4.31, job_id='world-0-epoch-1-job-1', specimen_id='record-A',
            curve_artifact={'path': 'recorded-batches/batch-000/job-0/published-curve.csv', 'sha256': 'a'*64},
            recorded_mass_kg=.0030122, private_source_parameters={'truth': 'never public'},
            source_result_artifact={'path': 'private-result.json', 'sha256': 'b'*64})
        events = [dict(outcome='verified_deposit', station='balance', step=20),
                  dict(outcome='support_observation', revision=0, step=50, external_support_force_N=.017)]
    domain = object.__new__(RecordedCompressionDomain)
    return dict(world=0, event_count=len(events), step=1200,
                observation=public_state(state, events, NETWORK, domain))


class Model:
    def __init__(self, choices, callback=None):
        self.choices, self.callback = iter(choices), callback
        self.records, self.requests = [], []

    def infer(self, messages, **settings):
        self.requests.append(deepcopy((messages, settings)))
        if self.callback:
            self.callback()
        result = dict(text=json.dumps({'choice': next(self.choices)}), input_tokens=120, output_tokens=5)
        self.records.append(dict(test_stub=True, messages=deepcopy(messages), inference=deepcopy(result)))
        return result


def receipt(value, choice):
    row = dict(world=0, epoch=value['observation']['epoch'], step=value['step']+8,
               event_count=value['event_count'], code=choice,
               native_action_buffer=[[float(choice)]], status='idle' if choice == 0 else 'refused')
    if choice:
        row.update(action=source_skill_menu()[choice]['name'], observation=deepcopy(value['observation']))
    return row


class ScientificSkillActorTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)

    def actor(self, model, name='actor'):
        return source_actor(model, Path(self.tmp.name)/(name+'.json'))

    def test_all_ten_choices_source_units_and_payload_have_no_hidden_denominator(self):
        for choice in range(10):
            model = Model([choice]); actor = self.actor(model, str(choice)); before = context(acquired=True)
            self.assertEqual(actor.choose(before, lambda: deepcopy(before)), choice)
            messages, settings = model.requests[0]
            payload = json.loads(messages[1]['content'])
            self.assertEqual(payload['public_observation'], before['observation'])
            self.assertEqual(payload['contract'], source_contract())
            self.assertEqual(settings['max_tokens'], 64)
            self.assertEqual([json.loads(s)['choice'] for s in settings['allowed_outputs']], list(range(10)))
            self.assertEqual(payload['public_observation']['mass']['value_kg'], .0012)
            self.assertEqual(payload['public_observation']['assay']['energy_J'], 4.31)
            self.assertEqual(payload['public_observation']['assay']['unit'], 'J')
            raw = json.dumps(payload)
            for hidden in ('recorded_mass_kg', 'private_source_parameters', 'source_result_artifact',
                           'private-result.json', 'true_body_mass_kg', '"reward":', 'elastic_strain_energy_J'):
                self.assertNotIn(hidden, raw)
            actor.delivered(0, receipt(before, choice))

    def test_general_actor_injects_a_different_domain_without_reusing_source_task(self):
        contract = source_contract(); contract.update(id='different-domain', observation_schema='different-observation-1',
                                                     measurement_domain={'id': 'different', 'quantity': 'count'})
        contract['task']['objective'] = 'Choose a declared count skill or stop.'
        menu = [dict(id=0, name='wait'), dict(id=1, name='stop')]
        model = Model([1]); actor = ScientificSkillActor(model, Path(self.tmp.name)/'general.json',
            contract=contract, skill_menu=menu, observation_validator=lambda value: value)
        value = dict(world=0, event_count=0, step=0, observation=dict(epoch=1, terminal=False,
            ready_to_start=True, awaiting_action=False, schema_version='different-observation-1',
            measurement_domain=contract['measurement_domain'], actions=menu))
        self.assertEqual(actor.choose(value, lambda: deepcopy(value)), 1)
        self.assertEqual(json.loads(model.requests[0][0][1]['content'])['contract']['measurement_domain']['id'], 'different')
        for key in ('objective', 'budget'):
            bad = source_contract(); bad['task'][key] = 'changed' if key == 'objective' else {'decisions': 15, 'tokens_per_decision': 64, 'rules': 'changed'}
            with self.assertRaises(ValueError):
                source_actor(Model([1]), Path(self.tmp.name)/'bad.json', contract=bad)
        with self.assertRaises(ValueError):
            source_actor(Model([1]), Path(self.tmp.name)/'bad-menu.json', skill_menu=source_skill_menu()[:-1])

    def test_unknown_private_fields_units_source_paths_and_elastic_alias_are_refused(self):
        before = context(acquired=True)
        mutations = []
        for key in ('actual_body_mass_kg', 'reward', 'scientifically_valid', 'recorded_mass_kg', 'source_result_artifact'):
            bad = deepcopy(before['observation']); bad[key] = .003; mutations.append(bad)
            bad = deepcopy(before['observation']); bad['assay'][key] = .003; mutations.append(bad)
        for path in ('../source.csv', '/tmp/source.csv', 'recorded-batches/batch-000/job-0/published-parameters.csv',
                     'recorded-batches/batch-000/job-0/source-result.json'):
            bad = deepcopy(before['observation']); bad['assay']['curve_artifact']['path'] = path; mutations.append(bad)
        for key, value in (('unit', 'kJ'), ('source_kind', 'simulated'), ('energy_J', float('nan')),
                           ('measurement_domain', 'elastic')):
            bad = deepcopy(before['observation']); bad['assay'][key] = value; mutations.append(bad)
        bad = deepcopy(before['observation']); bad['mass']['value_kg'] = True; mutations.append(bad)
        bad = deepcopy(before['observation']); bad['mass']['truth'] = .003; mutations.append(bad)
        bad = deepcopy(before['observation']); bad['actions'][7]['name'] = 'compress_8_percent'; mutations.append(bad)
        for bad in mutations:
            with self.subTest(value=bad), self.assertRaises(ValueError):
                validate_source_observation(bad)
        self.assertEqual(validate_source_observation(before['observation']), before['observation'])

    def test_frozen_contract_and_public_clock_types_cannot_be_retargeted(self):
        before = context(acquired=True)
        actor = self.actor(Model([1])); actor.contract['task']['objective'] = 'Different task'
        with self.assertRaises(ValueError): actor.choose(before, lambda: before)
        for mutate in (
            lambda value: value['observation']['actions'][1].update(id=True),
            lambda value: value['observation']['measurement_domain'].update(new_material_response=0),
            lambda value: value['observation']['external_support_sensor'].update(observed_step=1201),
            lambda value: value['observation'].update(ready_to_start=True),
        ):
            actor = self.actor(Model([1]), 'mutated'); bad = deepcopy(before); mutate(bad)
            with self.assertRaises(ValueError): actor.choose(bad, lambda: bad)

    def test_acquired_source_job_and_action_receipts_cannot_cross_world_or_epoch(self):
        before = context(acquired=True)['observation']
        for job in ('world-1-epoch-1-job-1', 'world-0-epoch-2-job-1',
                    'world-0-epoch-1-job-0', 'world-0-epoch-1-job-01', 'arbitrary-job'):
            bad = deepcopy(before); bad['assay']['job_id'] = job
            with self.subTest(job=job), self.assertRaises(ValueError):
                validate_source_observation(bad)
        for key in ('latest_action_result', 'last_physical_completion'):
            bad = deepcopy(before)
            bad[key] = dict(world=0, epoch=2, step=1100, code=2, action='weigh',
                            status='physical_skill_completed')
            with self.subTest(key=key), self.assertRaises(ValueError):
                validate_source_observation(bad)
        good = deepcopy(before)
        good['assay']['job_id'] = 'world-0-epoch-1-job-12'
        self.assertEqual(validate_source_observation(good), good)

    def test_epoch_event_observation_step_or_boundary_change_discards_actual_reply(self):
        for i, key in enumerate(('world', 'event_count', 'step', 'epoch', 'mass', 'terminal')):
            actor = self.actor(Model([8]), str(i)); before = context(acquired=True); after = deepcopy(before)
            if key in ('world', 'event_count', 'step'):
                after[key] += 1
            elif key == 'epoch':
                after['observation']['epoch'] += 1
            elif key == 'mass':
                after['observation']['mass']['value_kg'] += .0001
            else:
                after['observation']['terminal'] = True
            with self.assertRaises(DecisionContextChanged):
                actor.choose(before, lambda: after)
            self.assertEqual(actor.record['decisions'][0]['status'], 'discarded_context_changed')
            self.assertEqual(actor.record['deliveries'], [])
            with self.assertRaises(RuntimeError):
                actor.choose(before, lambda: before)

    def test_every_idle_or_refusal_consumes_budget_no_retry_or_forced_final_action(self):
        actor = self.actor(Model([0, 8]*7)); before = context()
        for i in range(MAX_DECISIONS):
            choice = actor.choose(before, lambda: deepcopy(before))
            actor.delivered(i, receipt(before, choice))
        with self.assertRaises(DecisionBudgetExhausted):
            actor.choose(before, lambda: before)
        self.assertEqual(len(actor.model.requests), 14)
        self.assertEqual(MAX_TOKENS, 64)
        self.assertEqual(len(actor.record['deliveries']), 14)
        self.assertEqual(actor.record['status'], 'unresolved_budget')

    def test_exact_delivery_and_one_outstanding_request_are_required(self):
        actor = self.actor(Model([2])); before = context(); actor.choose(before, lambda: before)
        with self.assertRaises(RuntimeError):
            actor.choose(before, lambda: before)
        for key, value in (('world', 1), ('epoch', 2), ('code', True), ('code', 3),
                           ('event_count', 1), ('native_action_buffer', [[3.]]), ('action', 'inspect_support'),
                           ('observation', context(acquired=True)['observation'])):
            bad = receipt(before, 2); bad[key] = value
            with self.subTest(key=key), self.assertRaises(ValueError):
                actor.delivered(0, bad)
        actor.delivered(0, receipt(before, 2))
        with self.assertRaises(ValueError):
            actor.delivered(0, receipt(before, 2))

    def test_invalid_reply_and_excess_tokens_cannot_be_retried_or_delivered(self):
        for i, choice in enumerate((True, -1, 10)):
            actor = self.actor(Model([choice]), str(i)); before = context()
            with self.assertRaises(ValueError):
                actor.choose(before, lambda: before)
            self.assertEqual(actor.record['status'], 'model_error')
            self.assertEqual(actor.record['deliveries'], [])
            with self.assertRaises(RuntimeError):
                actor.choose(before, lambda: before)
        model = Model([1]); original = model.infer
        def overrun(*args, **kwargs):
            result = original(*args, **kwargs); result['output_tokens'] = 65; return result
        model.infer = overrun; actor = self.actor(model, 'overrun'); before = context()
        with self.assertRaises(ValueError): actor.choose(before, lambda: before)

    def test_wrapped_failure_classification_requires_actual_cause(self):
        for error, status in ((DecisionBudgetExhausted('budget'), 'unresolved_budget'),
                              (DecisionContextChanged('changed'), 'unresolved_stale_reply')):
            try:
                try: raise error
                except type(error): raise RuntimeError('upstream wrapper')
            except RuntimeError as wrapped:
                self.assertEqual(rollout_failure_status(wrapped, status), status)
        self.assertIsNone(rollout_failure_status(RuntimeError('budget'), 'unresolved_budget'))


if __name__ == '__main__':
    unittest.main()

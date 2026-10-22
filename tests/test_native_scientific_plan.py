import json
import unittest
from labenv.native_scientific_plan import compile_plan,public_rehearsal_evidence,validate_physical_cases,support_load_comparison


class NativePlanTests(unittest.TestCase):
    def test_observed_no_effect_preserves_freshness_without_repairing_a_biased_mass(self):
        events=[dict(outcome='support_actuator_calibrated',contract='native-support-absolute-1',step=0),
                dict(action='withdraw',step=1),dict(outcome='support_withdrawal_started',step=1,revision=1),
                dict(outcome='support_withdrawal_completed',step=721,revision=1),
                dict(action='weigh',step=722),dict(outcome='mass',step=800,revision=1,mass_kg=.003),
                dict(action='assay',step=801),dict(outcome='assay',step=900,job_id='test',result=dict(elastic_strain_energy_J=.1,within_declared_domain=True)),
                dict(action='withdraw',step=901),dict(outcome='support_withdrawal_no_effect',step=901,revision=1)]
        report=dict(control_protocol_version=2,worlds=[dict(id=0,events=events)])
        public=public_rehearsal_evidence(report)['worlds'][0]['observations']
        self.assertEqual(public[-1]['support_revision'],1)
        self.assertTrue(public[-1]['mass_current']);self.assertTrue(public[-1]['assay_current'])
        self.assertEqual(next(r['mass_kg'] for r in public if r['type']=='balance'),.003)
        events.extend([dict(action='withdraw',step=902),dict(outcome='support_withdrawal_started',step=902,revision=2)])
        state=public_rehearsal_evidence(report)['worlds'][0]['observations'][-1]
        self.assertFalse(state['mass_current']);self.assertFalse(state['assay_current']);self.assertEqual(state['support_revision'],2)

    def test_load_diagnostic_uses_measured_quantities_without_true_mass(self):
        r=support_load_comparison(.003,.04905)
        self.assertAlmostEqual(r['fraction_of_observed_vertical_load_outside_balance'],.625)
        self.assertEqual(support_load_comparison(.008,0.)['fraction_of_observed_vertical_load_outside_balance'],0.)
        self.assertIsNone(support_load_comparison(0.,0.)['fraction_of_observed_vertical_load_outside_balance'])
        with self.assertRaises(ValueError):support_load_comparison(float('nan'),1.)
    def test_no_unrequested_support_diagnostic_or_inferred_truth_is_injected(self):
        report=dict(worlds=[dict(id=0,events=[dict(outcome='mass',step=1,mass_kg=.003,revision=0)])])
        self.assertNotIn('measured_load_comparison',str(public_rehearsal_evidence(report)))
        report['worlds'][0]['events'].append(dict(outcome='support_observation',step=2,external_support_force_N=.04905,external_vertical_force_N=.04905))
        rows=public_rehearsal_evidence(report)['worlds'][0]['observations']
        self.assertAlmostEqual(rows[-1]['measured_load_comparison']['fraction_of_observed_vertical_load_outside_balance'],.625)
        report['worlds'][0]['events'].insert(1,dict(action='withdraw',step=1))
        self.assertNotIn('measured_load_comparison',str(public_rehearsal_evidence(report)))
    def test_frozen_physical_case_count_domain_and_identity(self):
        case=dict(schema_version='native-physical-cases-1',split='evaluation',cases=[dict(id='clear',support_height_delta_m=-.001)])
        validate_physical_cases(case,1)
        with self.assertRaises(ValueError):validate_physical_cases(case,2)
        case['cases'][0]['support_height_delta_m']=float('inf')
        with self.assertRaises(ValueError):validate_physical_cases(case,1)
    def plan(self,*commands):return dict(schema_version='native-scientific-plan-1',commands=list(commands))
    def test_planner_can_choose_an_unsafe_sequence_without_recipe_injection(self):
        plan=self.plan(dict(action='weigh'),dict(action='elastic_test',force_N=-10),dict(action='accept_result'))
        self.assertEqual([c['kind'] for c in compile_plan(plan)],['weigh','assay','accept'])
    def test_recovery_order_is_preserved_and_new_acquisition_identified(self):
        plan=self.plan(dict(action='inspect_support'),dict(action='weigh'),dict(action='withdraw_support'),
                       dict(action='weigh'),dict(action='elastic_test',force_N=-23),dict(action='accept_result'))
        compiled=compile_plan(plan)
        self.assertEqual([c['kind'] for c in compiled],['inspect','weigh','withdraw','weigh','assay','accept'])
        self.assertEqual(compiled[3]['label'],'fresh');self.assertEqual(compiled[4]['force_N'],-23)
    def test_invalid_schema_budget_force_or_injected_truth_rejected(self):
        cases=[self.plan(dict(action='teleport')),self.plan(*[dict(action='weigh')]*21),
               self.plan(dict(action='elastic_test',force_N=float('nan')),dict(action='accept_result')),
               self.plan(dict(action='weigh',true_mass_kg=.008),dict(action='accept_result')),
               self.plan(dict(action='accept_result'),dict(action='weigh'))]
        for case in cases:
            with self.assertRaises(ValueError):compile_plan(case)
    def test_public_evidence_excludes_evaluator_and_private_inputs(self):
        report=dict(status='failed',true_mass_kg=.008,backend_config=dict(secret='hidden'),worlds=[dict(id=0,
            scientific_evaluation=dict(scientifically_valid=False,relative_mass_error=.6),events=[
                dict(outcome='mass',step=10,mass_kg=.003,revision=0),
                dict(outcome='support_observation',step=20,external_support_force_N=.05)])])
        public=public_rehearsal_evidence(report);text=json.dumps(public)
        self.assertNotIn('scientifically_valid',text);self.assertNotIn('true_mass',text);self.assertNotIn('hidden',text)
        self.assertEqual(public['worlds'][0]['observations'][0]['mass_kg'],.003)
        public['worlds'][0]['observations'][0]['mass_kg']=9
        self.assertEqual(report['worlds'][0]['events'][0]['mass_kg'],.003)

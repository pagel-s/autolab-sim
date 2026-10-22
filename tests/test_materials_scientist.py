from copy import deepcopy
import json
from pathlib import Path
import tempfile
import unittest

from labenv.materials_scientist import MaterialsScientist
from labenv.native_campaign_audit import check_planner_reply
from labenv.materials_scientist_audit import audit_selections


class FakeModel:
    def __init__(self, choice='{"choice": 1}'):
        self.calls = []
        self.choice = choice

    def infer(self, messages, **settings):
        self.calls.append(deepcopy(messages))
        return dict(text=self.choice if 'allowed_outputs' in settings else 'Explore the untested geometry.',
                    input_tokens=10, output_tokens=5)


class MaterialsScientistTests(unittest.TestCase):
    def test_pending_batch_selection_is_reserved_without_a_phantom_observation(self):
        with tempfile.TemporaryDirectory() as tmp:
            model=FakeModel('{"choice": 0}');agent=MaterialsScientist(model,'pinned',Path(tmp)/'scientist.json')
            agent.select(self.catalog(),{'candidate-0':100.},2,pending_candidates=['candidate-1'])
            context=json.loads(agent.output.read_text())['decisions'][0]['public_context']
            self.assertEqual(context['completed_retrieved_scores_J_per_kg'],{'candidate-0':100.})
            self.assertEqual(context['pending_selected_candidates'],['candidate-1'])
            self.assertNotIn('candidate-1',context['choices'].values())
            self.assertFalse(next(c for c in context['candidates'] if c['id']=='candidate-1')['tested'])
            self.assertEqual(context['predictions'],[])
    def test_already_measured_or_unknown_pending_candidate_is_refused_before_inference(self):
        with tempfile.TemporaryDirectory() as tmp:
            model=FakeModel();agent=MaterialsScientist(model,'pinned',Path(tmp)/'scientist.json')
            for pending in (['candidate-0'],['unknown']):
                with self.assertRaises(ValueError):agent.select(self.catalog(),{'candidate-0':100.},2,pending_candidates=pending)
            self.assertEqual(model.calls,[])

    def catalog(self):
        return [dict(id=f'candidate-{i}', tested=i == 0,
                     geometry=dict(n=8, theta=30 + i * 10, r=2, t=.7), hidden_truth=1000) for i in range(4)]

    def test_model_choice_is_executed_even_when_different_from_reference_and_private_fields_are_removed(self):
        with tempfile.TemporaryDirectory() as tmp:
            model = FakeModel()
            agent = MaterialsScientist(model, 'pinned', Path(tmp) / 'scientist.json')
            decision = agent.select(self.catalog(), {'candidate-0': 100.}, 3)
            self.assertEqual(decision['candidate'], 'candidate-2')
            report = json.loads(agent.output.read_text())
            self.assertEqual(report['costs']['calls'], 2)
            self.assertEqual(report['costs']['input_tokens'], 20)
            self.assertNotIn('hidden_truth', json.dumps(model.calls))
            self.assertNotIn('optimum', report['decisions'][0]['public_context'])
            self.assertNotIn('candidate-0', report['decisions'][0]['public_context']['choices'].values())
            self.assertEqual(report['decisions'][0]['status'], 'selected')

    def test_invalid_choice_preserves_failed_attempt_without_reference_fallback(self):
        with tempfile.TemporaryDirectory() as tmp:
            model = FakeModel('{"choice": 99}')
            agent = MaterialsScientist(model, 'pinned', Path(tmp) / 'scientist.json')
            with self.assertRaises(ValueError):
                agent.select(self.catalog(), {'candidate-0': 100.}, 3)
            report = json.loads(agent.output.read_text())
            self.assertEqual(len(model.calls), 2)
            self.assertEqual(report['decisions'][0]['status'], 'failed')
            self.assertNotIn('candidate', report['decisions'][0])

    def test_campaign_audit_rejects_edited_plan_and_invented_review(self):
        plan = dict(schema_version='native-scientific-plan-1', commands=[dict(action='accept_result')])
        decision = dict(rationale='A declared plan.', request_rehearsal=False, plan=plan)
        planning = dict(decision=deepcopy(decision), calls=[dict(inference=dict(text=json.dumps(decision)))], review_rounds=0)
        self.assertTrue(check_planner_reply(planning))
        planning['decision']['plan']['commands'].insert(0, dict(action='weigh'))
        self.assertFalse(check_planner_reply(planning))
        planning['decision'] = decision
        planning['review_rounds'] = 1
        self.assertFalse(check_planner_reply(planning))

    def test_independent_acquisition_audit_detects_future_outcome_and_changed_model_choice(self):
        with tempfile.TemporaryDirectory() as tmp:
            catalog = self.catalog()
            for c in catalog:
                c.pop('hidden_truth')
                c['tested'] = False
            agent = MaterialsScientist(FakeModel(), 'pinned', Path(tmp) / 'scientist.json')
            scores = {}
            decisions = []
            for _ in range(2):
                public = [dict(c, tested=c['id'] in scores) for c in catalog]
                decision = agent.select(public, scores, 2 - len(scores))
                decisions.append(decision)
                scores[decision['candidate']] = 100. + 10. * len(scores)
            scientist = json.loads(agent.output.read_text())
            summary = dict(budget=2, decisions=decisions, completed_trials=[dict(candidate=d['candidate']) for d in decisions], released_scores=scores)
            selected = [d['candidate'] for d in decisions]
            self.assertTrue(all(c['passed'] for c in audit_selections(summary, scientist, catalog, selected)))
            bad = deepcopy(scientist)
            bad['decisions'][0]['public_context']['completed_retrieved_scores_J_per_kg'] = scores
            self.assertFalse(all(c['passed'] for c in audit_selections(summary, bad, catalog, selected)))
            bad = deepcopy(scientist)
            bad['decisions'][0]['calls'][-1]['inference']['text'] = '{"choice": 0}'
            self.assertFalse(all(c['passed'] for c in audit_selections(summary, bad, catalog, selected)))

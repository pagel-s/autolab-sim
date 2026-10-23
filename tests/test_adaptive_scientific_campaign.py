from copy import deepcopy
import json
from pathlib import Path
import tempfile
import unittest

from labenv.adaptive_scientific_campaign import AdaptiveScientificCampaign,public_candidates,public_measurement
from labenv.adaptive_scientific_campaign_audit import replay_agent,score_conclusion,recorded_assessment_matches
from labenv.adaptive_material_provider import project_trial,NATIVE_ELASTIC_BINDING_CONTRACT


DOMAIN='bear-recorded-specific-absorption'
CANDIDATES=[dict(id=c,geometry=dict(n=4.,theta=90.,r=1.,t=1.),private_score=999999.)for c in('a','b','c')]


def result(candidate,index,score):
    return dict(schema_version='adaptive-public-trial-1',trial=index,candidate=candidate,measurement_kind=DOMAIN,
                measurement=dict(observation_id=f'trial-{index:03d}-measurement',mass_kg=.008,energy_J=score*.008,score_J_per_kg=score,source_kind='recorded_data'),
                public_status='archived',instrument_observations=[])


def prior_review():return dict(outcome='qualification_review',measurement_kind=DOMAIN,source_predictive_screen_passed=False)
def prior_query(mode):return dict(outcome='refused'if mode=='selection'else'diagnostic_only',measurement_kind=DOMAIN,reason='source_predictive_screen_failed',adaptive_coverage_qualified=False)


class ChoiceModel:
    def __init__(self,actions):self.actions=list(actions);self.requests=[]
    def infer(self,messages,**settings):
        self.requests.append(deepcopy(messages));context=json.loads(messages[1]['content'])
        if 'allowed_outputs'in settings:
            target=self.actions.pop(0);key=next(k for k,v in context['choices'].items()if all(v.get(n)==x for n,x in target.items()));text=json.dumps(dict(choice=int(key)))
        else:text='Public test explanation.'
        return dict(text=text,input_tokens=1,output_tokens=1,seconds=.1)


class AdaptiveScientificCampaignTests(unittest.TestCase):
    def run_agent(self,actions,physical=None,**kwargs):
        tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup);model=ChoiceModel(actions);executed=[]
        def run(candidate,index):executed.append(candidate);return result(candidate,index,10. if candidate=='a' else 20.)
        agent=AdaptiveScientificCampaign(model,Path(tmp.name)/'agent.json',CANDIDATES,domain=DOMAIN,budget=2,physical=physical or run,
            review_prior=prior_review,query_prior=prior_query,**kwargs)
        agent.run();return agent,model,executed

    def test_actual_model_can_recommend_the_wrong_candidate_without_auto_correction(self):
        agent,model,executed=self.run_agent([dict(tool='test_candidate',candidate='a'),dict(tool='test_candidate',candidate='b'),dict(tool='recommend_best_tested',candidate='a')])
        self.assertEqual(executed,['a','b']);self.assertEqual(agent.report['final']['candidate'],'a')
        a=dict(scientific_valid_episodes=1,scientific_invalid_episodes=0,scientific_unscored_episodes=0)
        score=score_conclusion(agent.report,[a,a],dict(a=10.,b=20.,c=100.))
        self.assertFalse(score['recommendation_scientifically_valid']);self.assertEqual(score['outcome'],'invalid_recommendation');self.assertAlmostEqual(score['relative_source_catalog_regret'],.9)
        self.assertTrue(all('private_score'not in json.dumps(messages)for messages in model.requests))

    def test_failed_prior_query_consumes_no_physical_budget_and_inserts_no_selection(self):
        agent,_,executed=self.run_agent([dict(tool='request_prior_selection'),dict(tool='abstain')])
        self.assertEqual(executed,[]);self.assertEqual(agent.report['status'],'abstained');self.assertEqual(agent.report['decisions'][0]['public_result']['outcome'],'refused')

    def test_decision_budget_exhaustion_stays_unresolved(self):
        agent,_,executed=self.run_agent([dict(tool='review_prior_qualification')],max_decisions=1)
        self.assertEqual(executed,[]);self.assertIsNone(agent.report['final']);self.assertEqual(agent.report['status'],'unresolved')

    def test_failed_physical_attempt_is_committed_before_failure(self):
        tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup)
        def fail(candidate,index):raise RuntimeError('actual worker failed')
        agent=AdaptiveScientificCampaign(ChoiceModel([dict(tool='test_candidate',candidate='a')]),Path(tmp.name)/'agent.json',CANDIDATES,domain=DOMAIN,budget=2,
            physical=fail,review_prior=prior_review,query_prior=prior_query)
        with self.assertRaises(RuntimeError):agent.run()
        self.assertEqual(len(agent.report['trials']),1);self.assertEqual(agent.report['trials'][0]['status'],'committed');self.assertEqual(agent.report['status'],'failed');self.assertIsNone(agent.report['final'])

    def test_causal_replay_rejects_substituted_physical_measurement(self):
        agent,_,_=self.run_agent([dict(tool='test_candidate',candidate='a'),dict(tool='read_trial_record',trial=0),dict(tool='recommend_best_tested',candidate='a')])
        count=replay_agent(agent.report,lambda c,i:result(c,i,10.),prior_review,prior_query);self.assertEqual(count,6)
        with self.assertRaises(ValueError):replay_agent(agent.report,lambda c,i:result(c,i,100.),prior_review,prior_query)

    def test_qualified_recommendation_and_abstention_stay_separate(self):
        agent,_,_=self.run_agent([dict(tool='test_candidate',candidate='a'),dict(tool='recommend_best_tested',candidate='a')])
        a=dict(scientific_valid_episodes=1,scientific_invalid_episodes=0,scientific_unscored_episodes=0)
        score=score_conclusion(agent.report,[a],dict(a=10.,b=20.));self.assertTrue(score['recommendation_scientifically_valid']);self.assertFalse(score['comparative_acquisition_advantage_established'])
        invalid={**a,'scientific_valid_episodes':0,'scientific_invalid_episodes':1};self.assertFalse(score_conclusion(agent.report,[invalid],dict(a=10.))['recommendation_scientifically_valid'])
        abstained,_,_=self.run_agent([dict(tool='abstain')]);self.assertEqual(score_conclusion(abstained.report,[],{})['outcome'],'abstained')

    def test_future_scores_and_incompatible_measurement_domains_are_refused(self):
        rows=deepcopy(CANDIDATES);rows[0]['geometry']['future_score']=100.
        with self.assertRaises(ValueError):public_candidates(rows,('n','theta','r','t'))
        for modified in (dict(result('a',0,10.),true_mass_kg=.008),dict(result('a',0,10.),measurement_kind='native-spatial-elastic-at-eight-percent')):
            with self.assertRaises(ValueError):public_measurement(modified,'a',0,DOMAIN)
        self.assertIn('refuse',NATIVE_ELASTIC_BINDING_CONTRACT['predictor_boundary'])

    def test_archived_native_public_projection_preserves_refusal_evidence(self):
        root=Path(__file__).resolve().parents[1];raw=json.loads((root/'reports/native-materials-campaign-002/batches/batch-000/qualification.json').read_text())
        public=raw['controllers'][0]['public_observation'];p=project_trial(public,'a',0)
        self.assertTrue(any(r['type']=='measurement_refused'for r in p['instrument_observations']))
        self.assertAlmostEqual(p['measurement']['score_J_per_kg'],p['measurement']['energy_J']/p['measurement']['mass_kg'])
        self.assertEqual(public_measurement(p,'a',0,DOMAIN),p)

    def test_native_assessor_source_copy_hashes_extend_but_do_not_replace_evidence(self):
        actual=dict(status='passed',checks=[dict(name='physical',passed=True)],input_sha256={'physical.json':'abc'})
        saved={**actual,'input_sha256':{'physical.json':'abc','session-auditor/source.py':'def'}}
        self.assertTrue(recorded_assessment_matches(actual,saved))
        self.assertFalse(recorded_assessment_matches(actual,{**saved,'input_sha256':{'physical.json':'substituted'}}))
        self.assertFalse(recorded_assessment_matches(actual,{**saved,'checks':[dict(name='physical',passed=False)]}))


if __name__=='__main__':unittest.main()

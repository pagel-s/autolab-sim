import copy
import json
from pathlib import Path
import unittest
from labenv.public_evidence_view_v1 import receipt_effect, cfps_state_view

ROOT = Path(__file__).resolve().parents[1]
def actor_fixture():
    return json.loads((ROOT/'reports/development-observatory-http-003/displayed-actor.json').read_bytes())


class PublicEvidenceViewTests(unittest.TestCase):
    def test_actual_new_refused_analysis_and_cached_effects(self):
        rows = actor_fixture()['decisions'][:4]
        effects = [receipt_effect(r['step']['info']['public_response']) for r in rows]
        self.assertEqual([e['kind'] for e in effects],
            ['new_evidence','refused','accepted_no_new_evidence','cached'])
        self.assertEqual([e['new_acquisitions'] for e in effects],[1,0,0,0])
        self.assertEqual(len(effects[0]['source_groups']),2)
        self.assertEqual(effects[0]['source_groups'], effects[3]['source_groups'])
    def test_pending_is_unknown_not_zero_and_invalid_effects_refuse(self):
        self.assertIsNone(receipt_effect(None)['new_acquisitions'])
        self.assertEqual(receipt_effect({'outcome':'accepted'})['kind'],'accepted_unknown_effect')
        self.assertEqual(receipt_effect({'outcome':'accepted','cached':True})['kind'],'cached_unknown_effect')
        for response in ({'outcome':'accepted','cached':True,'new_acquisitions':1},
                {'outcome':'refused_budget','new_preparations':1},
                {'outcome':'accepted','new_acquisitions':True}):
            with self.subTest(response=response), self.assertRaises(ValueError): receipt_effect(response)
    def test_actual_public_coverage_preserves_prior_target_and_unknown_replicates(self):
        actor = actor_fixture(); raw=actor['decisions'][3]['step']['observation']['public_json']
        state=cfps_state_view(json.loads(raw)); ab,ps,dh5=state['contexts']
        self.assertEqual((ab['context'],ab['role'],ab['recipe_count']),('AB','conditioning',111))
        self.assertEqual((ps['context'],ps['controls'],ps['recipe_count']),('PS','available',0))
        self.assertEqual((dh5['context'],dh5['controls'],dh5['recipe_count']),('DH5','not_acquired',0))
        self.assertEqual(state['budget']['spent'],1)
        self.assertEqual(state['evidence_units']['released_target_source_groups'],2)
        self.assertEqual(state['evidence_units']['fresh_simulated_preparations'],0)
        self.assertIsNone(state['evidence_units']['independent_lysate_replicates'])
    def test_extra_hidden_fields_are_not_projected_and_malformed_identifiers_refuse(self):
        raw=json.loads(actor_fixture()['decisions'][3]['step']['observation']['public_json'])
        raw['private_oracle_score']=123;raw['budget']['private_oracle_score']=123
        self.assertNotIn('private_oracle_score',json.dumps(cfps_state_view(raw)))
        raw['doi']={'private_oracle_score':123}
        with self.assertRaises(ValueError): cfps_state_view(raw)
        with self.assertRaises(ValueError): receipt_effect({'outcome':'accepted','observation':{
            'source_sha256':'a'*64,'candidate_wells':{'private_oracle_score':123}}})
    def test_inconsistent_budget_and_unknown_public_schema_refuse(self):
        raw=json.loads(actor_fixture()['decisions'][3]['step']['observation']['public_json'])
        bad=copy.deepcopy(raw);bad['budget']['spent']=7
        with self.assertRaises(ValueError): cfps_state_view(bad)
        bad=copy.deepcopy(raw);bad['schema_version']='evaluator'
        with self.assertRaises(ValueError): cfps_state_view(bad)
        bad=copy.deepcopy(raw);bad['conditioning_observations']['controls']['unrecognized']={}
        with self.assertRaises(ValueError): cfps_state_view(bad)
        for value in (None,{},'present'):
            bad=copy.deepcopy(raw);bad['acquired_target_observations']['PS']['controls']['reference']=value
            with self.subTest(value=value),self.assertRaises(ValueError): cfps_state_view(bad)


if __name__ == '__main__': unittest.main()

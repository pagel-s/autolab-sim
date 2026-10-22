from copy import deepcopy
import csv
import hashlib
import io
import json
import math
from pathlib import Path
import unittest

import numpy as np

from labenv.biology_repeat_validation import FEATURES,validate_config,composition_key,well_mean_moment,normalized_moments,assess_sampling,read_panel,predictive_panel


class BiologyRepeatValidationTests(unittest.TestCase):
    def parameters(self):
        return [dict(id=role,role=role,composition=[str(i)]*len(FEATURES),mean_au=mu,within_cv=.1,reported_source_readings=[mu-.2,mu,mu+.2])
            for i,(role,mu) in enumerate([('background',1.),('reference',11.),('formulation',21.)])]

    def panel(self,parameters,means,plate='new-indexed-source-plate'):
        return dict(plate=plate,rows=[dict(line=i+2,composition=p['composition'],reported=[v-.1,v,v+.1]) for i,(p,v) in enumerate(zip(parameters,means))])

    def test_triplicate_average_and_shared_batch_have_correct_analytic_variance(self):
        self.assertEqual(well_mean_moment(0,.6),1.)
        self.assertAlmostEqual(well_mean_moment(1,.6),1.)
        self.assertAlmostEqual(well_mean_moment(2,.6),1+.6**2/3)
        moments=normalized_moments(.6,.2)
        self.assertAlmostEqual(moments[2]-1,(1+.2**2)*(1+.6**2/3)-1)
        for order in range(5):self.assertEqual(well_mean_moment(order,0.),1.)

    def test_independent_shared_batch_sampler_passes_but_destroyed_covariance_fails(self):
        rng=np.random.default_rng(47);n=20000;parameters=self.parameters();batch_cv=.15
        sigma=math.sqrt(math.log1p(batch_cv**2));batch=rng.lognormal(-sigma*sigma/2,sigma,size=(n,1))
        noise_sigma=math.sqrt(math.log1p(.1**2));noise=rng.lognormal(-noise_sigma**2/2,noise_sigma,size=(n,3,3)).mean(axis=2)
        values=np.array([p['mean_au'] for p in parameters])*batch*noise
        self.assertTrue(assess_sampling(values,parameters,batch_cv=batch_cv)['passed'])
        rng.shuffle(values[:,1]);self.assertFalse(assess_sampling(values,parameters,batch_cv=batch_cv)['passed'])

    def test_zero_variance_mismatch_fails_with_standard_json_evidence(self):
        parameters=[dict(id='zero',mean_au=0.,within_cv=0.)]
        result=assess_sampling(np.ones((100,1)),parameters,batch_cv=0.)
        self.assertFalse(result['passed']);self.assertIsNone(result['condition_moments'][0]['mean_z'])
        json.dumps(result,allow_nan=False)

    def test_numeric_recipe_identity_and_nonfinite_rejection(self):
        a={k:'1.00' for k in FEATURES};b={k:'1e0' for k in FEATURES}
        self.assertEqual(composition_key(a),composition_key(b))
        b['nad']='nan'
        with self.assertRaises(ValueError):composition_key(b)

    def test_source_duplicates_and_rejected_values_are_retained_without_new_replication(self):
        fields=[*FEATURES,*[f'value_{i}' for i in (1,2,3)],*[f'well_{i}' for i in (1,2,3)]]
        row={**{k:1 for k in FEATURES},'value_1':10,'value_2':-1,'value_3':12,'well_1':'A1','well_2':'A2','well_3':'A3'}
        stream=io.StringIO();writer=csv.DictWriter(stream,fieldnames=fields);writer.writeheader();writer.writerow(row);writer.writerow(row)
        raw=stream.getvalue().encode();rows=read_panel(raw,hashlib.sha256(raw).hexdigest())
        self.assertEqual(rows[0]['reported'],[10.,12.]);self.assertTrue(rows[0]['ambiguous_well_mapping'])
        self.assertEqual(rows[1]['exclusion'],'duplicate_source_representation')
        with self.assertRaises(ValueError):read_panel(raw,'0'*64)

    def test_raw_and_control_normalized_predictions_are_distinct(self):
        parameters=self.parameters();values=np.tile([1.,11.,21.],(100,1));panel=self.panel(parameters,[1.2,11.2,21.2])
        result=predictive_panel(values,parameters,[panel])
        self.assertEqual(result['pooled_group_coverage'],0.)
        self.assertAlmostEqual(result['normalized_candidate_predictions'][0]['observed_normalized_mean'],2.)
        self.assertEqual(result['normalized_candidate_coverage'],1.)
        self.assertEqual(len(result['normalized_candidate_predictions']),1)
        self.assertTrue(all(r['condition']=='formulation' for r in result['normalized_candidate_predictions']))

    def test_missing_or_inverted_controls_do_not_create_normalized_predictions(self):
        parameters=self.parameters();values=np.tile([1.,11.,21.],(100,1));panel=self.panel(parameters,[12.,11.,21.])
        result=predictive_panel(values,parameters,[panel]);self.assertEqual(result['by_plate'][0]['control_quality'],'reference_not_above_background')
        self.assertEqual(result['normalized_candidate_predictions'],[])
        panel['rows'].pop(0);result=predictive_panel(values,parameters,[panel]);self.assertEqual(result['by_plate'][0]['control_quality'],'missing_matched_controls')

    def test_identical_conditioning_copy_and_ambiguous_recipe_rows_are_excluded(self):
        parameters=self.parameters();values=np.tile([1.,11.,21.],(100,1));panel=self.panel(parameters,[1.2,11.2,21.2])
        panel['rows'][0]['reported']=parameters[0]['reported_source_readings']
        panel['rows'].append(deepcopy(panel['rows'][2]));result=predictive_panel(values,parameters,[panel])
        reasons=[r['exclusion'] for r in result['excluded_rows']]
        self.assertIn('identical_conditioning_readings_not_new_evidence',reasons)
        self.assertEqual(reasons.count('multiple_condition_rows_in_same_plate'),2)
        self.assertEqual(result['scored_groups'],1)

    def test_configuration_cannot_silently_reuse_conditioning_as_evaluation(self):
        root=Path(__file__).resolve().parents[1];config=json.loads((root/'configs/biology.repeat.validation.json').read_text());validate_config(config)
        altered=deepcopy(config);altered['heldout_sources'][0]['member']=altered['conditioning_source']['member']
        with self.assertRaises(ValueError):validate_config(altered)
        for field,value in [('batch_cv',float('nan')),('noise_floor_cv',True),('nominal_predictive_coverage',1.),('monte_carlo_z_limit',float('inf'))]:
            altered=deepcopy(config);altered[field]=value
            with self.assertRaises(ValueError):validate_config(altered)


if __name__=='__main__':unittest.main()

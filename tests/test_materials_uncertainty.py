"""Source assessment and adversarial boundaries for empirical GP uncertainty."""
from copy import deepcopy
import hashlib
import json
import math
from pathlib import Path
import shutil
import tempfile
import unittest

from labenv.materials_acquisition import propose
from labenv.materials_uncertainty import ResidualUncertainty, interval, residual_quantile
from labenv.materials_uncertainty_audit import audit

ROOT = Path(__file__).resolve().parents[1]
EVIDENCE = ROOT/'reports/materials-uncertainty-001'


def profile():
    return json.loads((EVIDENCE/'profile.json').read_text())


class ResidualUncertaintyTest(unittest.TestCase):
    def test_order_statistic_uses_finite_sample_rank(self):
        self.assertEqual(residual_quantile(list(range(1,10)), .1), dict(n=9, rank=9, multiplier=9))
        self.assertEqual(residual_quantile([1.], .1), dict(n=1, rank=2, multiplier=None))

    def test_invalid_residuals_do_not_produce_a_profile(self):
        for scores,alpha in [([], .1), ([math.nan], .1), ([-1.], .1), ([1.], 0.), ([1.], True)]:
            with self.subTest(scores=scores), self.assertRaises(ValueError): residual_quantile(scores, alpha)

    def test_nonnegative_score_interval_and_uncapped_unbounded_tail(self):
        self.assertEqual(interval(1., .2, None, .05), dict(lower_J_per_kg=0.,upper_J_per_kg=None,unbounded_above=True))
        self.assertEqual(interval(1., 1., 1000., .05)['upper_J_per_kg'], None)
        self.assertEqual(interval(0., 1., 2., .05)['lower_J_per_kg'], 0.)
        self.assertAlmostEqual(interval(1., 0., 2., .05)['upper_J_per_kg'], math.expm1(1.1))

    def test_invalid_variance_or_multiplier_is_rejected(self):
        for values in [(1., -1., 2., .05), (1., 1., -1., .05), (1., 1., math.inf, .05), (1., 1., 2., 0.)]:
            with self.subTest(values=values), self.assertRaises(ValueError): interval(*values)

    def test_profile_cannot_claim_adaptive_or_physical_validation(self):
        for key,value in [('adaptive_coverage_qualified',True),('physical_validation',True),('scope','Guaranteed scientific validity'),('calibration_campaign',3)]:
            data=profile();data[key]=value
            with self.subTest(key=key),self.assertRaises(ValueError): ResidualUncertainty(data)
        data=profile();data['hidden_evaluation_outcomes']={}
        with self.assertRaises(ValueError): ResidualUncertainty(data)

    def test_annotation_does_not_change_selection_or_invent_completed_results(self):
        data=profile();tool=ResidualUncertainty(data)
        candidates=[dict(id=str(i),tested=i<2,geometry=dict(n=8,theta=i*5,r=2.,t=.7)) for i in range(12)]
        proposal=propose(candidates,{'0':100.,'1':200.});before=deepcopy(proposal)
        annotated=tool.annotate(proposal,observation_count=2,candidate_count=12,source_campaign=3)
        self.assertEqual(proposal,before);self.assertEqual(annotated['candidate'],before['candidate'])
        for row in annotated['predictions']:
            self.assertEqual('empirical_residual_interval' in row,not row['tested'])
        self.assertFalse(annotated['uncertainty_assessment']['adaptive_coverage_qualified'])
        self.assertFalse(annotated['uncertainty_assessment']['physical_validation'])

    def test_other_source_or_observation_count_cannot_borrow_intervals(self):
        tool=ResidualUncertainty(profile())
        for campaign,count,size in [(2,2,12),(3,3,12),(3,2,11),(3,1,12)]:
            proposal=dict(predictions=[dict(tested=False,mean_log1p_score=1.,std_log1p_score=.2)])
            result=tool.annotate(proposal,observation_count=count,candidate_count=size,source_campaign=campaign)
            self.assertEqual(result['uncertainty_assessment']['status'],'outside_assessed_context')
            self.assertNotIn('empirical_residual_interval',result['predictions'][0])


class SourceUncertaintyAuditTest(unittest.TestCase):
    def test_new_transfer_reservation_excludes_all_revealed_panel_geometries(self):
        from scripts.reserve_materials_transfer import reserve
        from labenv.materials_uncertainty_audit import independent_predictions
        record=reserve(EVIDENCE)
        roles={key:{tuple(row['geometry'][k]for k in ('n','theta','r','t'))for row in rows}for key,rows in record['roles'].items()}
        self.assertEqual({key:len(rows)for key,rows in roles.items()},dict(training=360,calibration=120,evaluation=120))
        self.assertFalse(roles['training']&roles['calibration']);self.assertFalse(roles['training']&roles['evaluation']);self.assertFalse(roles['calibration']&roles['evaluation'])
        design=json.loads((EVIDENCE/'design.json').read_text());_,used=independent_predictions((EVIDENCE/'parameterspace.csv').read_bytes(),design,3)
        self.assertFalse(set(used)&{row['source_id']for row in record['roles']['evaluation']})
        self.assertTrue(all(set(row)=={'source_id','geometry'}for rows in record['roles'].values()for row in rows))
        self.assertFalse(record['model_fitted']);self.assertFalse(record['new_evaluation_executed'])

    def test_actual_source_assessment_preserves_failed_coverage(self):
        result=audit(EVIDENCE)
        self.assertEqual(result['status'],'source_assessment_verified')
        self.assertFalse(result['random_panel_nominal_coverage_met'])
        self.assertFalse(result['adaptive_coverage_qualified']);self.assertFalse(result['physical_validation'])
        self.assertEqual([result['coverage'][str(n)]['residual_covered']for n in (2,4,6)],[38,39,35])

    def test_rehashed_scientific_mutations_fail_independent_reconstruction(self):
        cases=[('profile.json','profile_sha256',lambda d:d['quantiles']['2'].__setitem__('multiplier',1.)) ,
               ('calibration-records.json','calibration_records_sha256',lambda d:d[0].__setitem__('actual_J_per_kg',1.)),
               ('evaluation-records.json','evaluation_records_sha256',lambda d:d[0]['released_scores_J_per_kg'].__setitem__('candidate-02',999.)),
               ('evaluation-records.json','evaluation_records_sha256',lambda d:d[0].__setitem__('std_log1p_score',.001)),
               ('evaluation-summary.json','summary_sha256',lambda d:d['6'].__setitem__('residual_coverage',1.)),
               ('profile.json','profile_sha256',lambda d:d.__setitem__('adaptive_coverage_qualified',True)),
               ('profile.json','profile_sha256',lambda d:d.__setitem__('scope','Guaranteed calibrated scientific conclusions'))]
        for name,key,mutation in cases:
            with self.subTest(name=name,key=key),tempfile.TemporaryDirectory() as tmp:
                copy=Path(tmp)/'copy';shutil.copytree(EVIDENCE,copy)
                data=json.loads((copy/name).read_text());mutation(data);(copy/name).write_text(json.dumps(data))
                study=json.loads((copy/'study.json').read_text());study[key]=hashlib.sha256((copy/name).read_bytes()).hexdigest();(copy/'study.json').write_text(json.dumps(study))
                self.assertFalse(audit(copy)['execution_integrity_passed'])

    def test_edited_source_table_and_missing_executed_sources_are_rejected(self):
        for mutation in ('table','source'):
            with self.subTest(mutation=mutation),tempfile.TemporaryDirectory() as tmp:
                copy=Path(tmp)/'copy';shutil.copytree(EVIDENCE,copy)
                if mutation=='table':
                    with (copy/'parameterspace.csv').open('ab') as stream:stream.write(b'changed')
                else:
                    study=json.loads((copy/'study.json').read_text());study['source_sha256']={};(copy/'study.json').write_text(json.dumps(study))
                self.assertFalse(audit(copy)['execution_integrity_passed'])


if __name__=='__main__':unittest.main()

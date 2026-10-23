"""Fixed-prior inference, source integrity and honest failed-model boundaries."""
from copy import deepcopy
import hashlib
import json
import math
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

import numpy as np

from labenv.materials_prior_tool import AssessedMaterialPrior
from labenv.materials_transfer import FixedMaterialPrior
from labenv.materials_transfer_audit import audit

ROOT=Path(__file__).resolve().parents[1];FIT=ROOT/'reports/materials-transfer-001'


def public():
    return [dict(id=str(i),geometry=dict(n=8,theta=i*30,r=2.,t=.7))for i in range(3)]


def change_json(folder,name,mutate,digest_key):
    path=folder/name;data=json.loads(path.read_text());mutate(data);path.write_text(json.dumps(data))
    run=json.loads((folder/'run.json').read_text());run[digest_key]=hashlib.sha256(path.read_bytes()).hexdigest()
    (folder/'run.json').write_text(json.dumps(run))


class FixedPriorTest(unittest.TestCase):
    def test_training_fit_and_round_trip_are_finite_and_explicitly_unqualified(self):
        prior=FixedMaterialPrior.fit(public(),{'0':100.,'1':200.,'2':400.});pred=prior.predict(public())
        for row,value in zip(pred,[100.,200.,400.]):
            self.assertAlmostEqual(row['mean_log1p_score'],math.log1p(value),places=4)
            self.assertGreaterEqual(row['std_log1p_score'],0.)
            self.assertFalse(row['adaptive_coverage_qualified']);self.assertFalse(row['physical_validation'])
        self.assertEqual(pred,FixedMaterialPrior(prior.metadata,prior.arrays).predict(public()))

    def test_only_public_geometry_affects_prediction(self):
        prior=FixedMaterialPrior.fit(public(),{'0':100.,'1':200.,'2':400.});normal=prior.predict(public());poison=public()
        for row in poison:row.update(hidden_truth=math.nan,score_J_per_kg=999999.)
        self.assertEqual(normal,prior.predict(poison))

    def test_unknown_or_nonfinite_training_labels_are_rejected(self):
        for scores in [{'0':100.,'1':200.},{'0':100.,'1':200.,'2':400.,'hidden':1.},{'0':math.nan,'1':200.,'2':400.}]:
            with self.subTest(scores=scores),self.assertRaises(ValueError):FixedMaterialPrior.fit(public(),scores)

    def test_declared_factor_and_no_scope_upgrade_are_enforced(self):
        prior=FixedMaterialPrior.fit(public(),{'0':100.,'1':200.,'2':400.});arrays=deepcopy(prior.arrays);arrays['cholesky'][0,0]*=2
        with self.assertRaises(ValueError):FixedMaterialPrior(prior.metadata,arrays)
        meta=deepcopy(prior.metadata);meta['physical_validation']=True
        with self.assertRaises(ValueError):FixedMaterialPrior(meta,prior.arrays)

    def test_query_identity_geometry_and_units_schema_are_strict(self):
        prior=FixedMaterialPrior.fit(public(),{'0':100.,'1':200.,'2':400.})
        for mutation in ['duplicate','nan','extra_geometry']:
            rows=public()
            if mutation=='duplicate':rows[1]['id']=rows[0]['id']
            elif mutation=='nan':rows[0]['geometry']['theta']=math.nan
            else:rows[0]['geometry']['hidden_outcome']=1.
            with self.subTest(mutation=mutation),self.assertRaises(ValueError):prior.predict(rows)


class ReservedFitAuditTest(unittest.TestCase):
    def test_actual_reserved_fit_preserves_both_failed_screens(self):
        result=audit(FIT);self.assertTrue(result['execution_integrity_passed'])
        self.assertFalse(result['source_predictive_screen_passed']);self.assertFalse(result['adaptive_coverage_qualified'])
        self.assertEqual(result['summary']['source_prior']['covered'],105)
        self.assertFalse(result['summary']['constant_baseline']['source_screen_passed'])

    def test_rehashed_predictions_quantiles_and_summaries_cannot_fabricate_success(self):
        for name,key,mutation in [
            ('evaluation-records.json','evaluation_records_sha256',lambda d:d[0].__setitem__('mean_log1p_score',99.)),
            ('profile.json','profile_sha256',lambda d:d['source_prior'].__setitem__('multiplier',1.)),
            ('evaluation-summary.json','summary_sha256',lambda d:d['source_prior'].__setitem__('source_screen_passed',True)),
            ('training-records.json','training_records_sha256',lambda d:d[0].__setitem__('score_J_per_kg',999999.))]:
            with self.subTest(name=name),tempfile.TemporaryDirectory()as tmp:
                copy=Path(tmp)/'fit';shutil.copytree(FIT,copy);change_json(copy,name,mutation,key)
                self.assertFalse(audit(copy)['execution_integrity_passed'])

    def test_rebound_modified_model_weights_are_detected(self):
        with tempfile.TemporaryDirectory()as tmp:
            copy=Path(tmp)/'fit';shutil.copytree(FIT,copy)
            with np.load(copy/'model-arrays.npz',allow_pickle=False)as archive:arrays={k:archive[k]for k in archive.files}
            arrays['weights'][0]+=1.;np.savez_compressed(copy/'model-arrays.npz',**arrays)
            run=json.loads((copy/'run.json').read_text());run['model_arrays_sha256']=hashlib.sha256((copy/'model-arrays.npz').read_bytes()).hexdigest()
            profile=json.loads((copy/'profile.json').read_text());profile['model_arrays_sha256']=run['model_arrays_sha256'];(copy/'profile.json').write_text(json.dumps(profile))
            run['profile_sha256']=hashlib.sha256((copy/'profile.json').read_bytes()).hexdigest();(copy/'run.json').write_text(json.dumps(run))
            self.assertFalse(audit(copy)['execution_integrity_passed'])


class AssessedPriorBoundaryTest(unittest.TestCase):
    def test_actual_cli_distinguishes_requested_mode_from_executed_inference(self):
        with tempfile.TemporaryDirectory()as tmp:
            directory=Path(tmp);request=directory/'request.json';request.write_text(json.dumps(public()))
            for index,kind in enumerate(['bear-recorded-specific-absorption','native-spatial-elastic-at-eight-percent']):
                output=directory/str(index)
                subprocess.run([sys.executable,str(ROOT/'scripts/query_materials_prior.py'),'--fit',str(FIT),'--candidates',str(request),
                    '--mode','diagnostic','--measurement-kind',kind,'--output',str(output)],cwd=ROOT,check=True,stdout=subprocess.DEVNULL)
                result=json.loads((output/'response.json').read_text())
                self.assertEqual(result['actual_predictor_inference'],index==0)
                self.assertFalse(result['actual_llm_inference']);self.assertFalse(result['physical_execution'])

    def test_source_prior_cannot_be_applied_to_a_native_elastic_assay(self):
        result=AssessedMaterialPrior(FIT).query(public(),mode='diagnostic',measurement_kind='native-spatial-elastic-at-eight-percent')
        self.assertEqual(result['outcome'],'refused');self.assertEqual(result['reason'],'incompatible_measurement_domain')
        self.assertFalse(result['model_domain']['compatible_with_native_elastic_assay']);self.assertNotIn('predictions',result)

    def test_failed_source_screen_refuses_selection_without_a_substitute(self):
        result=AssessedMaterialPrior(FIT).query(public())
        self.assertEqual(result['outcome'],'refused');self.assertEqual(result['reason'],'source_predictive_screen_failed')
        self.assertNotIn('predictions',result);self.assertNotIn('candidate',result)

    def test_explicit_diagnostic_query_retains_unqualified_scope_and_no_hidden_labels(self):
        result=AssessedMaterialPrior(FIT).query(public(),mode='diagnostic')
        self.assertEqual(result['outcome'],'diagnostic_only');self.assertEqual(len(result['predictions']),3)
        self.assertFalse(result['source_predictive_screen_passed']);self.assertFalse(result['adaptive_coverage_qualified'])
        self.assertNotIn('actual_J_per_kg',json.dumps(result));self.assertNotIn('score_J_per_kg',json.dumps(result))

    def test_changed_evidence_is_not_accepted_from_cached_assessment(self):
        with tempfile.TemporaryDirectory()as tmp:
            copy=Path(tmp)/'fit';shutil.copytree(FIT,copy);tool=AssessedMaterialPrior(copy)
            with(copy/'model-arrays.npz').open('ab')as stream:stream.write(b'changed')
            with self.assertRaises(ValueError):tool.query(public(),mode='diagnostic')

    def test_unknown_mode_is_not_repaired(self):
        with self.assertRaises(ValueError):AssessedMaterialPrior(FIT).query(public(),mode='recommended')


if __name__=='__main__':unittest.main()

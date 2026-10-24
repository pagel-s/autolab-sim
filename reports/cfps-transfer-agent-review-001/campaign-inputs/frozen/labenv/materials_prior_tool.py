"""Public diagnostic boundary for a source-assessed material prior.

Failed source screens refuse selection use. Diagnostic queries are explicit,
public-geometry-only and remain unqualified; they select no experiment/action.
"""
import hashlib
import json
from pathlib import Path

import numpy as np

from .materials_transfer import FixedMaterialPrior,geometry_matrix
from .materials_transfer_audit import audit
from .materials_uncertainty import interval

ROOT=Path(__file__).resolve().parents[1]


class AssessedMaterialPrior:
    def __init__(self,folder):
        self.folder=Path(folder).resolve();self.assessment=audit(self.folder)
        if not self.assessment['execution_integrity_passed']:
            raise ValueError('Material prior failed independent evidence reconstruction')
        self.run=json.loads((self.folder/'run.json').read_text());self.profile=json.loads((self.folder/'profile.json').read_text())

    def guard(self):
        for name,digest in self.assessment['input_sha256'].items():
            path=(self.folder/name).resolve()
            if not path.is_relative_to(self.folder)or hashlib.sha256(path.read_bytes()).hexdigest()!=digest:
                raise ValueError('Assessed model evidence changed after loading')
        for name,digest in self.assessment['external_input_sha256'].items():
            if hashlib.sha256((ROOT/name).read_bytes()).hexdigest()!=digest:
                raise ValueError('Original assessment reservation changed')

    def query(self,candidates,*,mode='selection',measurement_kind='bear-recorded-specific-absorption'):
        if mode not in ('selection','diagnostic'):raise ValueError('Explicit selection or diagnostic query mode required')
        if not isinstance(measurement_kind,str)or not 1<=len(measurement_kind)<=80:raise ValueError('Explicit bounded measurement kind required')
        geometry_matrix(candidates);self.guard()
        base=dict(tool='assessed_material_prior',model_sha256=self.run['model_sha256'],mode=mode,
            source_predictive_screen_passed=self.assessment['source_predictive_screen_passed'],
            adaptive_coverage_qualified=False,physical_validation=False,
            measurement_kind=measurement_kind,
            model_domain=dict(source='BEAR Crossed Barrel published data',target='author-reported absorbed energy / recorded mass',
                unit='J/kg',supported_measurement_kind='bear-recorded-specific-absorption',
                compatible_with_native_elastic_assay=False),
            scope='Published-material source prior. No adaptive coverage, physical material validation or discovery is established.')
        if measurement_kind!='bear-recorded-specific-absorption':
            return dict(base,outcome='refused',reason='incompatible_measurement_domain')
        if mode=='selection':
            reason='source_predictive_screen_failed'if not self.assessment['source_predictive_screen_passed']else'adaptive_uncertainty_unqualified'
            return dict(base,outcome='refused',reason=reason)
        with np.load(self.folder/'model-arrays.npz',allow_pickle=False)as archive:arrays={key:archive[key]for key in archive.files}
        model=FixedMaterialPrior(json.loads((self.folder/'model.json').read_text()),arrays)
        predictions=model.predict(candidates)
        for row in predictions:
            row['unqualified_source_interval']=interval(row['mean_log1p_score'],row['std_log1p_score'],
                self.profile['source_prior']['multiplier'],self.profile['minimum_std_log1p'])
        self.guard()
        return dict(base,outcome='diagnostic_only',predictions=predictions,
            interval_interpretation='Residual-scaled diagnostic interval from the failed source screen; not a confidence guarantee.')

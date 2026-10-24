"""Domain-bound source-replay measurement provider for adaptive campaigns.

Private catalog outcomes never enter the scientific agent. Reference equipment
skills physically handle/weigh/load/archive the selected identity. Compression
is published-record replay, with no constitutive or discovery claim.
"""
from copy import deepcopy
import hashlib
import json
from pathlib import Path

from .native_material_batch import execute_batch,retrieved_measurement
from .native_material_catalog import NativeMaterialCatalog
from .materials_prior_tool import AssessedMaterialPrior


RECORDED_DOMAIN='bear-recorded-specific-absorption'
NATIVE_ELASTIC_BINDING_CONTRACT=dict(
    measurement_kind='native-spatial-elastic-at-eight-percent',unit='J/kg',target_strain=.08,
    required_capabilities=['qualified_candidate_geometry_binding','native_custody_and_contact_mass','own_world_elastic_job','own_world_source_and_result_audit'],
    predictor_boundary='The BEAR source prior must refuse this measurement kind, including diagnostic queries.',
    implementation_status='Interface declared; no native-elastic candidate campaign is instantiated or qualified here.')


def project_trial(public,candidate,index):
    measurement=retrieved_measurement(public)
    projected=None if measurement is None else dict(observation_id=f'trial-{index:03d}-measurement',mass_kg=measurement['mass_kg'],energy_J=measurement['author_reported_energy_J'],
        score_J_per_kg=measurement['score_J_per_kg'],source_kind='recorded_data')
    return dict(schema_version='adaptive-public-trial-1',trial=index,candidate=candidate,measurement_kind=RECORDED_DOMAIN,measurement=projected,
                public_status=public['status'],instrument_observations=deepcopy(public['observations']))


class RecordedMaterialCampaignProvider:
    measurement_kind=RECORDED_DOMAIN
    geometry_fields=('n','theta','r','t')
    def __init__(self,catalog,prior,output,*,guard=lambda:None,before_physics=lambda:None,cameras=True):
        if not isinstance(catalog,NativeMaterialCatalog)or not isinstance(prior,AssessedMaterialPrior):raise ValueError('Verified source catalog/prior objects required')
        self.catalog=catalog;self.prior=prior;self.output=Path(output);self.guard=guard;self.before_physics=before_physics;self.cameras=cameras

    def review_prior(self):
        self.guard();self.prior.guard();a=self.prior.assessment
        return dict(tool='source_prior_qualification',outcome='qualification_review',measurement_kind=self.measurement_kind,
            source_predictive_screen_passed=a['source_predictive_screen_passed'],trusted_selection_enabled=False,
            adaptive_coverage_qualified=False,physical_material_validation=False,
            reason='Failed source prediction screens remain failed; no fallback acquisition policy or certified ranking is inserted.',
            evidence='Geometry-disjoint published-source fit/calibration/assessment; prediction domain is recorded specific absorption, not native elastic strain energy.')

    def query_prior(self,mode):
        self.guard();result=self.prior.query(self.catalog.public(),mode=mode,measurement_kind=self.measurement_kind);self.guard();return result

    def execute(self,candidate,index):
        self.guard();self.before_physics();self.guard();folder=self.output/f'trial-{index:03d}'
        actual=execute_batch(folder,self.catalog.specimens([candidate]),stage='workflow',cameras=self.cameras)
        self.guard()
        batch=json.loads((folder/'qualification.json').read_text());controllers=batch['controllers']
        if len(actual)!=1 or actual[0]['candidate']!=candidate or len(controllers)!=1 or controllers[0]['world']!=0:raise ValueError('Exactly selected own-world physical trial required')
        public=project_trial(controllers[0]['public_observation'],candidate,index)
        if public['measurement']is not None and actual[0]['measurement']['score_J_per_kg']!=public['measurement']['score_J_per_kg']:raise ValueError('Actual callback and public source projection differ')
        (folder/'public-trial.json').write_text(json.dumps(public,indent=2,allow_nan=False)+'\n')
        return public

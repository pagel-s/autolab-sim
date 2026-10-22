import unittest
from labenv.native_material_catalog import NativeMaterialCatalog
from labenv.native_material_batch import retrieved_measurement
from labenv.native_control_audit import contains_private_fields
from labenv.native_materials_reference import command
import json
from pathlib import Path


class NativeMaterialBatchTests(unittest.TestCase):
    def test_a_refused_acquisition_requests_a_sensor_before_repeating(self):
        obs=dict(observations=[dict(type='instrument_state',mass_current=False,assay_current=False,support_revision=0),dict(type='command_result',status='measurement_refused')])
        self.assertEqual(command(obs),dict(action='inspect_support'))
        obs['observations'].append(dict(type='external_support_sensor',revision=0,force_N=.02))
        self.assertEqual(command(obs),dict(action='withdraw_support'))
    def test_real_failed_trace_now_selects_diagnosis_without_weakening_quality(self):
        root=Path(__file__).resolve().parents[1]
        trace=json.loads((root/'reports/native-materials-campaign-001/batches/batch-000/session/client-world-0.json').read_text())
        first=next(r for r in trace['events'] if r.get('kind')=='action')['next_observation']
        self.assertEqual(first['status'],'awaiting_action')
        refused=next(r for r in first['observations'] if r['type']=='measurement_refused')
        self.assertGreater(refused['quality']['force_span_fraction'],.02)
        self.assertEqual(refused['quality']['max_force_span_fraction'],.02)
        self.assertEqual(command(first),dict(action='inspect_support'))

    def test_catalog_exposes_geometry_without_source_mass_or_outcome(self):
        catalog=NativeMaterialCatalog('validation',403,12);public=catalog.public(['candidate-00'])
        self.assertFalse(contains_private_fields(public));self.assertEqual(set(public[0]),{'id','geometry','tested'})
        self.assertTrue(public[0]['tested']);self.assertFalse(public[1]['tested'])
        self.assertEqual(catalog.rows,NativeMaterialCatalog('validation',403,12).rows)
    def test_public_retrieval_uses_contact_mass_and_refuses_stale_or_unfinished_data(self):
        public=dict(status='archived',observations=[dict(type='balance',mass_kg=.0025),
            dict(type='assay',energy_J=5.,provenance='recorded_data',recorded_measurement={'record':'published'}),
            dict(type='instrument_state',mass_current=True,assay_current=True)])
        measured=retrieved_measurement(public);self.assertEqual(measured['score_J_per_kg'],2000.)
        public['observations'][-1]['mass_current']=False;self.assertIsNone(retrieved_measurement(public))
        public['observations'][-1]['mass_current']=True;public['status']='budget_exhausted';self.assertIsNone(retrieved_measurement(public))

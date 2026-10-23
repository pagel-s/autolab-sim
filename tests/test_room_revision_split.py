"""Revealed evaluation cannot silently retain a held-out developmental role."""
from copy import deepcopy
import json
from pathlib import Path
import unittest

from labenv.room_revision_split import validate_origin,validate_transfer
from labenv.room_revision_context import load_revision_context
from labenv.native_control_audit import contains_private_fields

ROOT=Path(__file__).resolve().parents[1]


class RevisionSplitTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source=json.loads((ROOT/'configs/experiments/room-probe-v5-evaluation.json').read_text())
        cls.reserved=json.loads((ROOT/'configs/experiments/room-diagnostic-v7-evaluation.json').read_text())

    def test_revealed_evaluation_has_explicit_role_and_unchanged_original_split(self):
        source=deepcopy(self.source);original=deepcopy(source)
        lineage=validate_transfer(source,self.reserved,'revealed_evaluation')
        self.assertEqual(source,original);self.assertEqual(lineage['preserved_source_split'],'evaluation')
        self.assertTrue(lineage['previous_evaluation_reused_as_development'])
        self.assertFalse(lineage['original_source_split_rewritten'])
        self.assertFalse(lineage['evaluation_cases_passed_to_model'])
        self.assertFalse(lineage['comparative_rehearsal_benefit_established'])

    def test_revealed_evaluation_cannot_use_default_development_role(self):
        with self.assertRaisesRegex(ValueError,'preserved original split'):validate_origin(self.source,'development')
        with self.assertRaisesRegex(ValueError,'supported'):validate_origin(self.source,'held_out')
        with self.assertRaises(ValueError):validate_origin(None,'development')

    def test_ordinary_development_evidence_remains_supported(self):
        source=deepcopy(self.source);source['split']='development'
        self.assertFalse(validate_transfer(source,self.reserved,'development')['previous_evaluation_reused_as_development'])
        with self.assertRaises(ValueError):validate_transfer(source,self.reserved,'revealed_evaluation')

    def test_renamed_identical_physical_case_and_reused_id_are_rejected(self):
        for kind in ('renamed_parameters','same_identity','signed_zero'):
            with self.subTest(kind=kind):
                source=deepcopy(self.source);reserved=deepcopy(self.reserved)
                if kind=='renamed_parameters':reserved['cases'][0]['support_height_delta_m']=source['cases'][0]['support_height_delta_m']
                elif kind=='same_identity':reserved['cases'][0]['id']=source['cases'][0]['id']
                else:source['cases'][0]['support_height_delta_m']=0;reserved['cases'][0]['support_height_delta_m']=-0.0
                with self.assertRaises(ValueError):validate_transfer(source,reserved,'revealed_evaluation')

    def test_actual_completed_invalid_science_supplies_only_released_revision_observations(self):
        phase=ROOT/'reports/native-room-probe-transfer-003/execution';context=load_revision_context(phase,ROOT)
        self.assertTrue(all(w['completed']for w in context['rehearsal']['worlds']))
        self.assertEqual(context['rehearsal']['physics_steps'],144984)
        self.assertFalse(contains_private_fields(context['rehearsal']))
        readings=[v for w in context['rehearsal']['worlds']for v in w['observations']if v['type']=='external_support_sensor']
        self.assertEqual(len(readings),4);self.assertTrue(any(v['force_N']>.01 for v in readings))
        self.assertEqual(context['previous'],json.loads((phase/'plan.json').read_text()))

    def test_new_reservation_has_each_architecture_and_layout_in_each_support_condition(self):
        # Assignment is frozen before inference; this checks its design rather
        # than selecting evaluation cases after seeing a model's decisions.
        architectures=['bcc','schwarz','schwarz','bcc'];layouts=['compact','distributed','compact','distributed']
        for kinds in (architectures,layouts):
            for kind in set(kinds):
                signs=[c['support_height_delta_m']>0 for c,k in zip(self.reserved['cases'],kinds)if k==kind]
                self.assertEqual(sorted(signs),[False,True])


if __name__=='__main__':unittest.main()

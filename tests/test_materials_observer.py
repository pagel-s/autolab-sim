import hashlib
import json
from pathlib import Path
import tempfile
import unittest

from labenv.materials_observer import materials_catalog


class MaterialsObserverTests(unittest.TestCase):
    def test_progress_does_not_claim_a_live_process_and_bad_input_binding_is_visible(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);base=root/'reports/adaptive-materials-physical';base.mkdir(parents=True)
            report=dict(status='running',decisions=[],completed_trials=[],physical_execution_requested=True)
            raw=json.dumps(report).encode();(base/'qualification.json').write_bytes(raw)
            (base/'campaign-audit.json').write_text(json.dumps(dict(status='passed',checks=[dict(passed=True)],
                input_sha256={'qualification.json':hashlib.sha256(raw).hexdigest()})))
            row=materials_catalog(root)['runs'][0]
            self.assertTrue(row['physical_audit']['bound_to_inputs'])
            self.assertIn('does not verify a live process',row['status_scope'])
            (base/'qualification.json').write_bytes(raw+b'\n')
            self.assertFalse(materials_catalog(root)['runs'][0]['physical_audit']['bound_to_inputs'])

    def test_model_view_omits_raw_messages_and_keeps_pending_status_distinct(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);parent=root/'reports/materials-scientist-001';base=parent/'campaign';base.mkdir(parents=True)
            (base/'qualification.json').write_text(json.dumps(dict(status='running',decisions=[],completed_trials=[])))
            (base/'scientist.json').write_text(json.dumps(dict(costs=dict(calls=1),decisions=[dict(status='requesting',
                rationale='Explore.',calls=[dict(messages='RAW PRIVATE ARTIFACT')])])) )
            row=materials_catalog(root)['runs'][0]
            self.assertEqual(row['pending_decision']['status'],'requesting')
            self.assertNotIn('RAW PRIVATE ARTIFACT',json.dumps(row))
            self.assertIsNone(row['result'])

    def test_partial_json_and_unrelated_software_reports_are_not_campaigns(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);base=root/'reports/adaptive-materials-check';base.mkdir(parents=True)
            (base/'qualification.json').write_text('{')
            self.assertEqual(materials_catalog(root)['runs'],[])
            (base/'qualification.json').write_text(json.dumps(dict(status='passed',tests=3)))
            self.assertEqual(materials_catalog(root)['runs'],[])

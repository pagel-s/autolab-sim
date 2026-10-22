import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from labenv.materials_observer import materials_catalog,native_coordinator_identity


class MaterialsObserverTests(unittest.TestCase):
    def test_recorded_running_pid_requires_matching_script_and_output(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);folder=root/'reports/native-materials-campaign-check'
            data=dict(status='running',gpu_lease=dict(holder_pid=1234))
            def result(command):
                with patch('labenv.materials_observer.process_identity',return_value=dict(pid=1234,start_ticks=567,command=command)):
                    return native_coordinator_identity(root,folder,data)
            actual=['python','-u','scripts/run_native_materials_campaign.py','--output',str(folder)]
            self.assertTrue(result(actual)['live_process_verified'])
            for command in (['python','other.py','--output',str(folder)],actual[:-1]+[str(root/'another-run')],actual+['--output',str(folder)]):
                observed=result(command);self.assertFalse(observed['live_process_verified']);self.assertIsNone(observed['pid'])
            with patch('labenv.materials_observer.process_identity',return_value=None):
                self.assertFalse(native_coordinator_identity(root,folder,data)['live_process_verified'])

    def test_native_batches_keep_pending_and_failed_trials_visible(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);base=root/'reports/native-materials-campaign-test';base.mkdir(parents=True)
            (base/'qualification.json').write_text(json.dumps(dict(status='running',stage='workflow',decisions=[],
                completed_trials=[dict(candidate='A',success=False)],batches=[dict(name='batch-000',status='executing',candidates=['B','C'])])))
            camera=base/'batches/batch-000/session/physical/world-0/live-frame.png';camera.parent.mkdir(parents=True);camera.write_bytes(b'camera')
            (camera.parent.parent/'scene.json').write_text('{}')
            row=materials_catalog(root)['runs'][0]
            self.assertTrue(row['native']);self.assertTrue(row['physical']);self.assertEqual(row['active_candidates'],['B','C'])
            self.assertFalse(row['completed_trials'][0]['success']);self.assertEqual(row['frames'],[str(camera.relative_to(root))])
            self.assertEqual(row['active_native_runs'],[str(camera.parent.parent.relative_to(root))])
            before=row['frame_versions'][str(camera.relative_to(root))]
            import os
            os.utime(camera,ns=(camera.stat().st_atime_ns,before+1_000_000))
            self.assertGreater(materials_catalog(root)['runs'][0]['frame_versions'][str(camera.relative_to(root))],before)
            data=json.loads((base/'qualification.json').read_text());data['status']='failed';(base/'qualification.json').write_text(json.dumps(data))
            stopped=materials_catalog(root)['runs'][0];self.assertEqual(stopped['active_native_runs'],[]);self.assertEqual(stopped['active_candidates'],[])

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

"""Prevent native smoke checks and interrupted runs becoming workflow claims."""
import json
import tempfile
import unittest
from pathlib import Path
from labenv.research_catalog import native_lab_catalog, facility_catalog


class NativeCatalogTests(unittest.TestCase):
    def test_nested_rehearsal_and_model_decision_are_observable(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);base=root/'reports/native-rehearsal-test/final-execution';base.mkdir(parents=True)
            (base.parent/'campaign.json').write_text(json.dumps(dict(model_rationale='Need a fresh mass',proposal_origin='supplied')))
            (base/'qualification.json').write_text(json.dumps(dict(status='evaluated',requested_stage='workflow',
                operations_completed=True,worlds=[dict(id=0,operations_completed=True,scientific_evaluation=dict(scientifically_valid=False))])))
            row=native_lab_catalog(root)['runs'][0]
            self.assertEqual(row['model_rationale'],'Need a fresh mass')
            self.assertFalse(row['workflow_qualified']);self.assertTrue(row['operations_completed'])
    def test_partial_and_unfinalized_keep_separate_status(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            for name,filename,data in (
                ('scene','qualification.json',dict(status='scene_passed',requested_stage='scene',num_envs=2)),
                ('running','scene.json',dict(status='running',requested_stage='workflow',num_envs=2))):
                base=root/'reports'/('native-labs-'+name);base.mkdir(parents=True)
                (base/filename).write_text(json.dumps(data))
                (base/'station-network.json').write_text('{}')
            rows={r['name']:r for r in native_lab_catalog(root)['runs']}
            self.assertFalse(rows['native-labs-scene']['workflow_qualified'])
            self.assertTrue(rows['native-labs-scene']['finalized'])
            self.assertEqual(rows['native-labs-running']['status'],'unfinalized')
            self.assertEqual(facility_catalog(root)['runs'],[])

    def test_failure_and_world_images_are_preserved(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);base=root/'reports/native-labs-test';base.mkdir(parents=True)
            (base/'qualification.json').write_text(json.dumps(dict(status='failed',requested_stage='workflow',error='undocking failed',
                worlds=[dict(id=i,status='running') for i in range(2)])))
            for i in range(2):
                d=base/f'world-{i}';d.mkdir();(d/'live-frame.png').write_bytes(b'frame')
            row=native_lab_catalog(root)['runs'][0]
            self.assertEqual(row['status'],'failed');self.assertEqual(row['error'],'undocking failed')
            self.assertEqual([f['world'] for f in row['frames']],[0,1])
            self.assertEqual(len({f['path'] for f in row['frames']}),2)

    def test_partial_json_does_not_break_observer(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);base=root/'reports/native-labs-test';base.mkdir(parents=True)
            (base/'qualification.json').write_text('{')
            self.assertEqual(native_lab_catalog(root)['runs'],[])

    def test_software_regression_is_not_a_physical_laboratory(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);base=root/'reports/native-labs-software-test';base.mkdir(parents=True)
            (base/'qualification.json').write_text(json.dumps(dict(status='passed',test_count=221)))
            self.assertEqual(native_lab_catalog(root)['runs'],[])

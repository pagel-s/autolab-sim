import json
from pathlib import Path
import sys
import tempfile
import unittest
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
from labenv.run_events import publish_progress
from labenv.biology_analysis import analyze_released_plates, interpretation_choices
from labenv.biology_scoring import expected_analysis
from recorded_biology_controls import ControlledPlate

class ExecutionExtensions(unittest.TestCase):
    def setUp(self):
        self.plates=[ControlledPlate(k).result(k,k) for k in ('ORI','AB','PS')]

    def test_analysis_uses_released_rows_and_control_quality(self):
        result=analyze_released_plates(self.plates)
        expected=expected_analysis(self.plates)
        self.assertEqual(len(result['rows']),237)
        for row in result['rows']:
            self.assertAlmostEqual(row['mean'],expected[row['formulation']]['mean'])
        needed={k for k,v in expected.items() if v['n']<3}
        choices=interpretation_choices(result)
        self.assertTrue(any(set(c['independent_repeat_requests'])==needed for c in choices))
        self.assertTrue(any(not c['independent_repeat_requests'] for c in choices))
        self.assertGreater(len({c['candidate'] for c in choices}),1)

    def test_repeated_read_does_not_add_replicates(self):
        with self.assertRaises(ValueError):analyze_released_plates(self.plates+[self.plates[0]])

    def test_missing_or_invalid_reference_fails(self):
        with self.assertRaises(ValueError):analyze_released_plates(self.plates[1:])
        for r in self.plates[0]['formulations']:
            if r['role']=='reference':
                for v in r['readings']:v['fluorescence_au']=0.
        with self.assertRaises(ValueError):analyze_released_plates(self.plates)

    def test_progress_replaces_snapshot_without_partial_json(self):
        with tempfile.TemporaryDirectory() as directory:
            publish_progress(directory,phase='executing_command',command={'action':'pick'})
            publish_progress(directory,phase='command_complete',feedback={'outcome':'rejected'})
            record=json.loads((Path(directory)/'live.json').read_text())
            self.assertEqual(record['phase'],'command_complete')
            self.assertIsNone(record['command'])
            self.assertFalse((Path(directory)/'live.tmp').exists())

if __name__=='__main__':unittest.main()

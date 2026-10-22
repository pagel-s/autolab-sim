"""Declared isolation interventions retain material/load controls."""
from copy import deepcopy
import json
from pathlib import Path
import unittest
from labenv.mpm_coordinate_cases import coordinate_cases


class CoordinateCaseTests(unittest.TestCase):
    def test_actual_previous_inputs_are_not_modified_and_neighbor_geometry_is_unchanged(self):
        root=Path(__file__).resolve().parents[1];jobs=json.loads((root/'reports/mpm-cyclic-matrix-004/baseline/process.json').read_text())['inputs'];before=deepcopy(jobs)
        cases=coordinate_cases(jobs);self.assertEqual(jobs,before)
        self.assertEqual([len(c['jobs'])for c in cases],[1,3,3,3]);self.assertEqual(cases[1]['jobs'],cases[2]['jobs'])
        perturbed=cases[3]['jobs'];self.assertEqual(perturbed[0],jobs[0]);self.assertEqual(perturbed[2],jobs[2])
        changes={k for k in jobs[1]if jobs[1][k]!=perturbed[1][k]};self.assertEqual(changes,{'young_pa','yield_stress_pa'})
        cases[1]['jobs'][0]['mass_kg']=.01;self.assertEqual(jobs,before)

    def test_nonidentical_reference_cannot_masquerade_as_an_isolation_control(self):
        root=Path(__file__).resolve().parents[1];jobs=json.loads((root/'reports/mpm-cyclic-matrix-004/baseline/process.json').read_text())['inputs'];jobs[2]['mass_kg']=.009
        with self.assertRaisesRegex(ValueError,'Identical elastic duplicate'):coordinate_cases(jobs)


if __name__=='__main__':unittest.main()

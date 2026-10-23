"""Solver diagnostic controls preserve actual negative evidence and strict limits."""
from copy import deepcopy
import json
from pathlib import Path
import tempfile
import unittest

from labenv.mpm_solver_cases import solver_cases
from labenv.mpm_solver_audit import audit,compare_cycles
from labenv.mpm_compression_audit import measured_cycle

ROOT=Path(__file__).resolve().parents[1]


class MpmSolverIsolationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.folder=ROOT/'reports/mpm-coordinate-isolation-001'
        cls.base=json.loads((cls.folder/'coincident-worlds/process.json').read_text())
        cls.neighbor=json.loads((cls.folder/'coincident-neighbor-perturbed/process.json').read_text())

    def test_nine_cases_change_only_explicit_solver_and_predeclared_neighbor(self):
        jobs=deepcopy(self.base['inputs']);before=deepcopy(jobs);cases=solver_cases(jobs)
        self.assertEqual(jobs,before);self.assertEqual(len(cases),9)
        self.assertEqual([c['name']for c in cases],[m+'-'+s for m in ('gs-batched','gs','jacobi')for s in ('single','duplicate','neighbor')])
        for i in range(3):
            left={k:v for k,v in cases[i].items()if k not in ('name','rheology_solver')}
            for offset in (3,6):self.assertEqual(left,{k:v for k,v in cases[i+offset].items()if k not in ('name','rheology_solver')})
        self.assertEqual([len(c['jobs'])for c in cases[:3]],[1,3,3])
        changed=cases[2]['jobs'];self.assertEqual(changed[0],jobs[0]);self.assertEqual(changed[2],jobs[2])
        self.assertEqual({k for k in jobs[1]if jobs[1][k]!=changed[1][k]},{'young_pa','yield_stress_pa'})
        cases[1]['jobs'][0]['mass_kg']=.01;self.assertEqual(jobs,before);self.assertEqual(cases[4]['jobs'][0]['mass_kg'],before[0]['mass_kg'])

    def test_nonidentical_reference_cannot_become_solver_isolation_control(self):
        jobs=deepcopy(self.base['inputs']);jobs[2]['young_pa']=40000.
        with self.assertRaisesRegex(ValueError,'Identical elastic duplicate'):solver_cases(jobs)

    def test_retained_actual_duplicate_and_neighbor_failures_keep_original_limits(self):
        first=measured_cycle(self.base['worlds'][0]['frames'],1/240)
        third=measured_cycle(self.base['worlds'][2]['frames'],1/240)
        failure=compare_cycles(first,third)
        self.assertFalse(failure['passed']);self.assertGreater(failure['measurements']['maximum_compressive_reaction_N'],.27)
        changed_first=measured_cycle(self.neighbor['worlds'][0]['frames'],1/240)
        changed_third=measured_cycle(self.neighbor['worlds'][2]['frames'],1/240)
        self.assertTrue(compare_cycles(first,changed_first)['passed'])
        self.assertFalse(compare_cycles(third,changed_third)['passed'])
        self.assertEqual(failure['limits']['relative_peak_force'],.02)

    def test_strict_two_percent_limit_is_not_replaced_by_rounding(self):
        reference=dict(maximum_compressive_reaction_N=1.,loading_work_J=1.,residual_height_strain=0.)
        self.assertTrue(compare_cycles(reference,{**reference,'maximum_compressive_reaction_N':1.01999})['passed'])
        self.assertFalse(compare_cycles(reference,{**reference,'maximum_compressive_reaction_N':1.02})['passed'])
        self.assertFalse(compare_cycles(reference,{**reference,'residual_height_strain':.02})['passed'])

    def test_summary_only_pass_never_qualifies_solver_or_material(self):
        with tempfile.TemporaryDirectory()as tmp:
            folder=Path(tmp);(folder/'qualification.json').write_text(json.dumps(dict(status='numerically_qualified',numerically_qualified=True,integrated_native_instrument=True,empirically_validated=True)))
            result=audit(folder)
            self.assertFalse(result['execution_integrity_passed']);self.assertFalse(result['numerically_qualified'])
            self.assertFalse(result['integrated_native_instrument']);self.assertFalse(result['empirically_validated'])
            self.assertEqual(result['passing_solver_controls'],[])


if __name__=='__main__':unittest.main()

"""Pure predeclared-clock/gate tests; no Newton/Warp or physical execution."""
import math
import unittest
import json
from pathlib import Path
import tempfile
from unittest.mock import patch
import numpy as np
from labenv.contact_short_cycle_contract_v1 import (
    PROFILES, MAX_SDK_CALLS, MAX_ORIGINAL_ITERATIONS, declaration, profile,
    position_at_step, common_hold_indices, all_hold_indices, sampled_step_indices,
    attributed_summary, elastic_evidence)


class ShortCycleContract(unittest.TestCase):
    def test_exact_budget_and_distinct_conditions(self):
        cfg = [profile(*p) for p in PROFILES]
        self.assertEqual(sum(c['steps'] for c in cfg), MAX_SDK_CALLS)
        self.assertEqual(sum(c['steps'] * c['solver_iterations'] for c in cfg), MAX_ORIGINAL_ITERATIONS)
        self.assertEqual(MAX_SDK_CALLS, 2160)
        for c in cfg: self.assertAlmostEqual(c['steps'] * c['dt_s'], .09375)
        for pair in [(32,96),(64,384),(True,96)]:
            with self.assertRaises(ValueError): profile(*pair)

    def test_true_eight_percent_and_endpoint_drive_clock(self):
        height = .04; seat = height + .0006 + .003
        for s in (64,128):
            def at(tick): return position_at_step(tick * s // 16, s, height)
            self.assertEqual(at(0)[1], 'warmup')
            self.assertAlmostEqual(at(2)[0], seat + .00005)
            self.assertAlmostEqual(at(10)[0], seat)
            self.assertAlmostEqual(at(26)[0], seat - .0032)
            self.assertEqual(at(26)[1], 'hold')
            self.assertAlmostEqual(at(50)[0], seat - .0032)
            self.assertAlmostEqual(at(66)[0], seat + .00005)
            with self.assertRaises(ValueError): position_at_step(90*s//16, s, height)

    def test_phase_motion_is_monotone_with_zero_end_slope(self):
        for s in (64,128):
            q = np.array([position_at_step(k,s,.04)[0] for k in range(90*s//16)])
            self.assertTrue(np.all(np.diff(q[2*s//16:26*s//16+1]) <= 1e-15))
            self.assertTrue(np.all(np.diff(q[50*s//16:66*s//16+1]) >= -1e-15))
            self.assertTrue(np.all(q[26*s//16:50*s//16] == q[26*s//16]))

    def test_common_and_dense_windows_are_real_and_same_times(self):
        for s in (64,128):
            common=common_hold_indices(s);dense=all_hold_indices(s)
            np.testing.assert_array_equal((common+1)*16//s,np.arange(38,51))
            self.assertEqual(len(common),13)
            self.assertEqual(len(dense),12*s//16+1)
            self.assertTrue(set(common).issubset(set(dense)))
            self.assertEqual(len(sampled_step_indices(s)),10)
            self.assertIn(90*s//16-1,sampled_step_indices(s))

    def fixture(self,s=64):
        return [dict(public_wrench=[[0,0,-2,0,0,0],[0,0,2,0,0,0]],
            elastic_J=.01,minimum_J=.8,work_trapezoid_J=.01) for _ in range(90*s//16)]

    def test_nonvacuous_whole_path_and_unchanged_strict_gates(self):
        rows=self.fixture();self.assertTrue(attributed_summary(rows,64,.008,.008)['attributed_numerical_limits_passed'])
        self.assertFalse(attributed_summary(rows,64,.008,.008)['numerical_profile_qualified'])
        with self.assertRaises(ValueError): attributed_summary(rows[:2],64,.008,.008)
        for ratio in (.8,1.2):
            rows=self.fixture()
            for r in rows:r['elastic_J']=1.;r['work_trapezoid_J']=ratio
            self.assertFalse(attributed_summary(rows,64,.008,.008)['attributed_numerical_limits_passed'])
        rows=self.fixture();rows[0]['minimum_J']=.1
        self.assertFalse(attributed_summary(rows,64,.008,.008)['attributed_numerical_limits_passed'])

    def test_zero_force_or_nonfinite_body_cannot_pass(self):
        rows=self.fixture()
        for r in rows:r['public_wrench']=[[0,0,0,0,0,0],[0,0,0,0,0,0]]
        self.assertFalse(attributed_summary(rows,64,.008,.008)['attributed_numerical_limits_passed'])
        rows=self.fixture();rows[3]['public_wrench'][0][0]=math.nan
        self.assertFalse(attributed_summary(rows,64,.008,.008)['attributed_numerical_limits_passed'])

    def test_dense_spike_cannot_hide_between_common_samples(self):
        rows=self.fixture();rows[int(all_hold_indices(64)[1])]['public_wrench'][0][2]=-1.
        result=attributed_summary(rows,64,.008,.008)
        self.assertGreater(result['maximum_hold_imbalance'],.05)
        self.assertFalse(result['attributed_numerical_limits_passed'])

    def test_software_gate_refuses_failed_or_unbound_sources_before_admission(self):
        import scripts.probe_native_contact_short_cycle_cpu_v1 as entry
        # Explicit fabricated gate fixture tests parser behavior, never a real gate receipt.
        with tempfile.TemporaryDirectory(dir=entry.ROOT/'reports') as name:
            folder=Path(name);gate=folder/'gate.json';out=folder/'capture'
            value=dict(status='passed',test_count=1,failures=0,errors=0,skipped=0,
                sources_unchanged_during_run=True,source_sha256={'labenv/x.py':'a'*64},
                supervision=dict(status='exited',returncode=0,stopped=True,owned_pid=123,owned_start_ticks=42))
            with patch.object(entry,'SOFTWARE_GATE',gate):
                for field,bad in [('status','failed'),('sources_unchanged_during_run',False),('errors',1)]:
                    broken=dict(value,**{field:bad});gate.write_text(json.dumps(broken))
                    with self.assertRaises(ValueError):entry.freeze_software_gate(out,{'labenv/x.py':'a'*64})
                gate.write_text(json.dumps(value))
                with self.assertRaises(ValueError):entry.freeze_software_gate(out,{'labenv/missing.py':'b'*64})
                self.assertEqual(len(entry.freeze_software_gate(out,{'labenv/x.py':'a'*64})),1)

    def test_declared_scope_and_no_inherited_qualification(self):
        d=declaration();self.assertFalse(d['empirical_validation']);self.assertFalse(d['GPU_qualification'])
        self.assertEqual(d['contact_penalty_N_m'],1e6)
        self.assertEqual(d['hold_sample_ticks'],[38,50])
        for value in (-1,90*4):
            with self.assertRaises(ValueError): position_at_step(value,64,.04)
        for h in (math.nan,.001):
            with self.assertRaises(ValueError): position_at_step(0,64,h)


if __name__=='__main__':unittest.main()

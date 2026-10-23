"""Analytic/mutation checks for the independent auditor, not physics evidence."""
from copy import deepcopy
import json
from pathlib import Path
import tempfile
import unittest

from labenv.mpm_compression_audit import audit, measured_cycle,solver_configuration_matches


def spring_observations(dt=1/240):
    # Synthetic elastic spring sampled on the declared cycle. These are test
    # observations only: no simulator or empirical-material claim follows.
    rows=[]
    for i in range(round(4/dt)+1):
        t=i*dt
        if t<=.5:z=.044
        elif t<=1.5:z=.044-.014*(t-.5)
        elif t<=2:z=.030
        elif t<=3:z=.030+.014*(t-2)
        else:z=.044
        previous=rows[-1]['upper_bottom_z_m'] if rows else z
        force=500*(max(0,.04-previous)+max(0,.04-z))
        rows.append(dict(time_s=t,upper_bottom_z_m=z,commanded_upper_bottom_z_m=z,
                         platen_readback_error_m=0.,upper_reaction_N=force,
                         lower_reaction_N=-force,material_height_m=min(.04,z),
                         minimum_particle_surface_z_m=0.,kinetic_energy_J=0.,maximum_speed_m_s=0.))
    return rows


class MpmAuditTests(unittest.TestCase):
    def test_closed_elastic_cycle_has_no_irreversible_work(self):
        result=measured_cycle(spring_observations(),1/240)
        self.assertAlmostEqual(result['loading_work_J'],.05,places=5)
        self.assertAlmostEqual(result['returned_work_J'],.05,places=5)
        self.assertAlmostEqual(result['net_platen_work_J'],0.,places=12)
        self.assertEqual(result['residual_height_strain'],0.)

    def test_missing_readback_nonfinite_and_incomplete_grid_rejected(self):
        original=spring_observations()
        for key in ('upper_bottom_z_m','platen_readback_error_m','upper_reaction_N'):
            rows=deepcopy(original);rows[200][key]=float('nan')
            with self.assertRaisesRegex(ValueError,'Finite actual'):measured_cycle(rows,1/240)
        rows=deepcopy(original);del rows[0]['platen_readback_error_m']
        with self.assertRaises(ValueError):measured_cycle(rows,1/240)
        with self.assertRaisesRegex(ValueError,'Complete loading'):measured_cycle(original[:-1],1/240)
        rows=deepcopy(original);rows[200]['time_s']+=.001
        with self.assertRaisesRegex(ValueError,'uniform observed'):measured_cycle(rows,1/240)

    def test_claimed_zero_error_cannot_hide_different_actual_pose(self):
        rows=spring_observations();rows[200]['upper_bottom_z_m']+=.001
        with self.assertRaisesRegex(ValueError,'poses disagree'):measured_cycle(rows,1/240)

    def test_raw_observations_determine_permanent_height_loss(self):
        rows=spring_observations();rows[-1]['material_height_m']=.032
        result=measured_cycle(rows,1/240)
        self.assertAlmostEqual(result['residual_height_strain'],.2)

    def test_failed_probe_cannot_become_qualified_by_summary_boolean(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp);(p/'qualify_mpm_compression.py').write_text('test fixture')
            import hashlib
            digest=hashlib.sha256((p/'qualify_mpm_compression.py').read_bytes()).hexdigest()
            (p/'qualification.json').write_text(json.dumps(dict(stage='probe',status='numerically_qualified',numerically_qualified=True,
                empirically_validated=False,integrated_native_instrument=False,cases=[],source_sha256={'qualify_mpm_compression.py':digest})))
            result=audit(p)
            self.assertFalse(result['numerically_qualified'])
            self.assertFalse(next(c['passed'] for c in result['checks'] if c['name']=='complete_predeclared_matrix'))

    def test_retained_failed_elastic_control_is_not_numerically_qualified(self):
        root=Path(__file__).resolve().parents[1]
        report=audit(root/'reports/mpm-cyclic-probe-001')
        self.assertFalse(report['numerically_qualified'])
        self.assertTrue(any(not c['passed'] for c in report['checks']))

    def test_changed_solver_tolerance_cannot_hide_inside_a_sensitivity_case(self):
        root=Path(__file__).resolve().parents[1]
        observed=json.loads((root/'reports/mpm-solver-diagnostics-001/process/process.json').read_text())['config']
        options=dict(solver_iterations=1000,integration_scheme='pic',collider_basis='S2')
        self.assertTrue(solver_configuration_matches(observed,options,.0025))
        for key,value in [('tolerance',1e-3),('max_iterations',5000),('integration_scheme','gimp'),('collider_basis','pic8'),('air_drag',0.)]:
            changed=deepcopy(observed);changed[key]=value
            self.assertFalse(solver_configuration_matches(changed,options,.0025),key)
        incomplete=deepcopy(observed);del incomplete['integration_scheme']
        self.assertFalse(solver_configuration_matches(incomplete,options,.0025))

    def test_alternative_solver_needs_explicit_metadata_without_changing_other_limits(self):
        root=Path(__file__).resolve().parents[1]
        observed=json.loads((root/'reports/mpm-solver-diagnostics-001/process/process.json').read_text())['config']
        options=dict(solver_iterations=1000,integration_scheme='pic',collider_basis='S2')
        for mode in ('gs','jacobi'):
            changed=deepcopy(observed);changed['solver']=mode
            self.assertFalse(solver_configuration_matches(changed,options,.0025))
            self.assertTrue(solver_configuration_matches(changed,{**options,'rheology_solver':mode},.0025))
            changed['tolerance']=1e-3
            self.assertFalse(solver_configuration_matches(changed,{**options,'rheology_solver':mode},.0025))


if __name__=='__main__':unittest.main()

from copy import deepcopy
import unittest
from labenv.mpm_contact_capacity_cycle_audit import measure


def cycle():
    result=[]
    for i in range(961):
        t=i/240
        z=.044 if t<=.5 or t>=3 else .044-.014*(t-.5)if t<=1.5 else .030 if t<=2 else .030+.014*(t-2)
        result.append(dict(time_s=t,upper_bottom_z_m=z,upper_reaction_N=1.,material_height_m=.04,platen_readback_error_m=0.,minimum_particle_surface_z_m=0.))
    return result


class ContactCapacityCycleAuditTests(unittest.TestCase):
    def test_interval_force_work_has_independent_si_reference(self):
        result=measure(cycle(),1/240)
        self.assertAlmostEqual(result['loading_work_J'],.014);self.assertEqual(result['peak_force_N'],1.);self.assertEqual(result['residual_height_strain'],0.)

    def test_missing_native_samples_and_substituted_poses_are_refused(self):
        original=cycle()
        for change in ('missing','pose','nonfinite','time'):
            rows=deepcopy(original)
            if change=='missing':rows.pop(200)
            if change=='pose':rows[200]['upper_bottom_z_m']+=.001
            if change=='nonfinite':rows[200]['upper_reaction_N']=float('nan')
            if change=='time':rows[200]['time_s']+=.001
            with self.assertRaises(ValueError):measure(rows,1/240)


if __name__=='__main__':unittest.main()

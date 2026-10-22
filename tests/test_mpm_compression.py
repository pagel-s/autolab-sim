import math
import unittest
from labenv.mpm_compression import packing,validate_job,platen_height,cycle_work


def job():
    return dict(id='synthetic-elastic',dimensions_m=[.035,.03,.04],mass_kg=.008,young_pa=50000.,poisson=.3,yield_stress_pa=1e6,max_strain=.25,particle_pitch_m=.0025)


class MpmCompressionTests(unittest.TestCase):
    def test_particle_parcels_match_declared_volume_mass_and_dimensions(self):
        j=job();p=packing(j);self.assertEqual(p['counts'],[14,12,16]);self.assertEqual(len(p['points_m']),2688)
        self.assertAlmostEqual(p['particle_mass_kg']*len(p['points_m']),j['mass_kg'])
        self.assertAlmostEqual(p['particle_volume_m3']*len(p['points_m']),math.prod(j['dimensions_m']))
        for k in range(3):self.assertAlmostEqual(max(x[k] for x in p['points_m'])-min(x[k] for x in p['points_m'])+2*p['particle_radius_m'],j['dimensions_m'][k])
        j['particle_pitch_m']=.003
        with self.assertRaisesRegex(ValueError,'Exact cubical'):validate_job(j)

    def test_platen_cycle_is_continuous_and_fully_reopens(self):
        for t in (.5,1.5,2.,3.):self.assertLess(abs(platen_height(t+1e-8,.04,.25)-platen_height(t-1e-8,.04,.25)),1e-8)
        self.assertAlmostEqual(platen_height(0,.04,.25),.044);self.assertAlmostEqual(platen_height(1.75,.04,.25),.03);self.assertAlmostEqual(platen_height(4,.04,.25),.044)

    def test_interval_impulse_work_distinguishes_returned_energy_from_absorption(self):
        # Analytic linear spring: interval means give exact elastic work for a
        # piecewise-linear closed displacement cycle, independent of partitions.
        positions=[.04,.039,.036,.032,.036,.04];stiffness=1000.;frames=[]
        for i,z in enumerate(positions):
            previous=positions[max(0,i-1)];mean=.5*stiffness*((.04-previous)+(.04-z))
            frames.append(dict(upper_bottom_z_m=z,upper_reaction_N=mean))
        result=cycle_work(frames);self.assertAlmostEqual(result['loading_work_J'],.032);self.assertAlmostEqual(result['returned_work_J'],.032);self.assertAlmostEqual(result['net_platen_work_J'],0.)
        frames[4]['upper_reaction_N']*=.5;frames[5]['upper_reaction_N']*=.5
        self.assertGreater(cycle_work(frames)['net_platen_work_J'],0.)


if __name__=='__main__':unittest.main()

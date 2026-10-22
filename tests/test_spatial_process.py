import unittest
from labenv.spatial_process import validate_job


class SpatialInstrumentInputs(unittest.TestCase):
    def setUp(self):
        self.job=dict(specimen_id='coupon',dimensions_m=[.035,.03,.04],mass_kg=.008,young_pa=50000.,poisson=.3,max_strain=.25,cells=5)

    def test_geometry_mass_and_identity_remain_explicit(self):
        result=validate_job(self.job)
        self.assertEqual(result,self.job)
        result['dimensions_m'][0]=.05
        self.assertEqual(self.job['dimensions_m'],[.035,.03,.04])

    def test_incompatible_units_or_material_domain_are_refused(self):
        for field,value in [('dimensions_m',[35,30,40]),('dimensions_m',[.035,.03]),('mass_kg',8),
            ('max_strain',-.25),('max_strain',.8),('young_pa',2e9),('poisson',.5),('mass_kg',True),('cells',5.5)]:
            with self.subTest(field=field,value=value):
                job={**self.job,field:value}
                with self.assertRaises(ValueError):validate_job(job)

    def test_geometry_cannot_silently_default_or_accept_evaluator_keys(self):
        for job in ({k:v for k,v in self.job.items() if k!='mass_kg'},{**self.job,'scientifically_valid':True}):
            with self.assertRaises(ValueError):validate_job(job)

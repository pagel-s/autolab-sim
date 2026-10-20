import unittest
from unittest.mock import patch
from labenv.mobile_science import MobileScientificStation
class ScientificState(unittest.TestCase):
 def test_robot_support_prevents_a_valid_mass(self):
  s=MobileScientificStation(lambda:dict(settled=True,robot_clear=False,mass_kg=.008))
  self.assertEqual(s.execute({'action':'weigh'})['outcome'],'rejected')
  with self.assertRaises(ValueError):s.execute({'action':'accept_result'})
  self.assertFalse(s.evaluate(.008)['scientifically_valid'])
 def test_out_of_domain_retest_invalidates_earlier_acceptance(self):
  s=MobileScientificStation(lambda:dict(settled=True,robot_clear=True,mass_kg=.008));s.mass=.008;s.accepted=True
  with patch('labenv.mobile_science.solve_specimens',return_value=[dict(within_declared_small_strain_domain=False,max_axial_strain=.1)]):
   self.assertEqual(s.execute(dict(action='elastic_test',force_N=-100000.))['outcome'],'rejected')
  self.assertIsNone(s.assay);self.assertFalse(s.accepted)
if __name__=='__main__':unittest.main()

import unittest
from types import SimpleNamespace
from unittest.mock import patch
from labenv.elastic_instrument_backend import ElasticInstrumentBackend
class LoadedInstrument(unittest.TestCase):
 def backend(self,clear=True):
  b=object.__new__(ElasticInstrumentBackend);b.physics_steps=42;b.process_events=[];b.elastic_specs={'s':{'force_N':-10.}}
  b.placement=lambda *args:SimpleNamespace(sample_id='s',destination='compression',settled=True,robot_clear=clear,position_error_m=.001,source='isaac_contact')
  return b
 def test_unloaded_or_uncleared_sample_never_produces_solver_measurement(self):
  with patch('labenv.elastic_instrument_backend.solve_specimens') as solve:
   with self.assertRaises(RuntimeError):self.backend(False).result('s','compress','job-1','compression')
   solve.assert_not_called()
 def test_domain_failure_does_not_release_a_valid_measurement(self):
  b=self.backend()
  with patch('labenv.elastic_instrument_backend.solve_specimens',return_value=[{'within_declared_small_strain_domain':False}]):
   with self.assertRaises(ValueError):b.result('s','compress','job-1','compression')
  self.assertEqual(b.process_events,[])
if __name__=='__main__':unittest.main()

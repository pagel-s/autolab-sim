import math
import unittest
from labenv.native_process import request_supported


class InstrumentRange(unittest.TestCase):
    def test_constitutive_invalidity_and_instrument_refusal_are_distinct(self):
        self.assertTrue(request_supported('linear',-50000.))
        self.assertFalse(request_supported('hyperelastic',-50000.))
        self.assertTrue(request_supported('hyperelastic',-1000.))
        self.assertTrue(request_supported('hyperelastic',-3.5*4e5*.035*.03))
        self.assertFalse(request_supported('hyperelastic',-3.5*4e5*.035*.03-.001))
        for force in (0.,1.,math.nan,-math.inf,True,'-30'):
            self.assertFalse(request_supported('linear',force))

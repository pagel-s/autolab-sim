import unittest
from labenv.measurement_tools import PublicMeasurementStore

class MeasurementToolTests(unittest.TestCase):
    def test_only_released_values_are_pageable_and_prompt_is_bounded(self):
        store=PublicMeasurementStore()
        with self.assertRaisesRegex(ValueError,'unknown released'):
            store.read_page('measurement-0','curve')
        original=dict(outcome='accepted',result=dict(job_id='job-1',curve_columns=['time_s','displacement_m','force_N'],curve=[[i,i/1000,i*2] for i in range(1000)]))
        compact=store.feedback(original)
        descriptor=compact['result']['curve']
        self.assertEqual(descriptor['rows'],1000)
        self.assertFalse(descriptor['independent_replicate'])
        self.assertEqual(len(original['result']['curve']),1000)
        page=store.read_page(descriptor['measurement_handle'],'curve',limit=32)
        self.assertEqual(page['next_offset'],32)
        self.assertEqual(page['rows'][-1],[31,.031,62])
        page['rows'][0][0]=-999
        self.assertEqual(store.read_page(descriptor['measurement_handle'],'curve')['rows'][0][0],0)
        original['result']['curve'][0][0]=-999
        self.assertEqual(store.read_page(descriptor['measurement_handle'],'curve')['rows'][0][0],0)
    def test_page_limits_and_end(self):
        store=PublicMeasurementStore();d=store.capture(dict(wells=[{'x':'a'*1000} for _ in range(20)]))['wells']
        handle=d['measurement_handle'];page=store.read_page(handle,'wells',limit=32)
        self.assertLess(len(page['rows']),20)
        self.assertEqual(page['next_offset'],len(page['rows']))
        self.assertEqual(store.read_page(handle,'wells',offset=20)['rows'],[])
        for options in (dict(limit=33),dict(offset=-1),dict(offset=True),dict(offset=21)):
            with self.assertRaises(ValueError):store.read_page(handle,'wells',**options)
        with self.assertRaises(ValueError):store.read_page(handle,'../../secret')
        huge=store.capture(dict(formulations=['x'*9000]))['formulations']
        with self.assertRaisesRegex(ValueError,'byte budget'):store.read_page(huge['measurement_handle'],'formulations')

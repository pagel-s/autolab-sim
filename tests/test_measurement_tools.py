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

    def test_duplicate_reads_reuse_handle_without_consuming_capacity(self):
        store=PublicMeasurementStore(max_results=1)
        result=dict(job_id='j1',curve=[[0,0,1]])
        first=store.capture(result)
        self.assertEqual(first,store.capture(result))
        with self.assertRaisesRegex(ValueError,'storage budget'):
            store.capture(dict(job_id='j2',curve=[[0,0,2]]))
        self.assertEqual(store.read_page(first['curve']['measurement_handle'],'curve')['rows'],[[0,0,1]])

    def test_invalid_or_large_metadata_does_not_allocate_a_handle(self):
        store=PublicMeasurementStore(max_results=1)
        for result in (dict(curve=[[float('nan')]]),dict(notes='x'*9000),dict(curve={})):
            with self.assertRaises(ValueError):store.capture(result)
        self.assertEqual(store.capture(dict(curve=[]))['curve']['measurement_handle'],'measurement-0')
        tiny=PublicMeasurementStore(max_bytes=20)
        with self.assertRaisesRegex(ValueError,'storage budget'):tiny.capture(dict(curve=[[0,1,2],[3,4,5]]))

import unittest
from labenv.native_jobs import NativeInstrumentJobs


class NativeJobTests(unittest.TestCase):
    def test_independent_inputs_are_batched_and_results_not_swapped(self):
        queue=NativeInstrumentJobs(2)
        b=queue.submit(1,dict(force=-20),0);a=queue.submit(0,dict(force=-10),8)
        calls=[]
        def solve(rows):calls.append(rows);return [r['force']**2 for r in rows]
        self.assertEqual(queue.dispatch(8,solve),[b,a])
        self.assertEqual(calls,[[dict(force=-20),dict(force=-10)]])
        self.assertEqual(queue.result(0,a),100);self.assertEqual(queue.result(1,b),400)
        with self.assertRaises(ValueError):queue.result(0,b)

    def test_a_slow_world_does_not_block_another_instrument(self):
        queue=NativeInstrumentJobs(2,max_delay_steps=16)
        a=queue.submit(0,{'force':-10},0)
        self.assertEqual(queue.dispatch(8,lambda rows:[100]),[])
        self.assertEqual(queue.dispatch(16,lambda rows:[100]),[a])

    def test_reset_cancels_only_owned_jobs_and_results(self):
        queue=NativeInstrumentJobs(2,max_delay_steps=0)
        a=queue.submit(0,{},0);b=queue.submit(1,{},0)
        queue.dispatch(0,lambda rows:[10,20]);c=queue.submit(0,{},1)
        queue.reset(0)
        self.assertNotIn(c,queue.pending);self.assertEqual(queue.result(1,b),20)
        with self.assertRaises(ValueError):queue.result(0,a)
        d=queue.submit(0,{},2);self.assertNotEqual(a,d)

    def test_failed_batch_is_not_partially_published_and_busy_world_rejected(self):
        queue=NativeInstrumentJobs(2,max_delay_steps=0)
        a=queue.submit(0,{},0);b=queue.submit(1,{},0)
        with self.assertRaises(ValueError):queue.submit(0,{},1)
        with self.assertRaises(RuntimeError):queue.dispatch(2,lambda rows:[1])
        self.assertEqual(queue.results,{})
        self.assertEqual(set(queue.pending),{a,b})

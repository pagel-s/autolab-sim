"""A native fast shutdown cannot erase completion, manufacture success or skip audit."""
import gzip
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'scripts'))
from qualify_biology_optical_jobs import execute_plate,validate_worker


class FastClosingEnvironment:
    def reset(self,seed):self.seed=seed
    def evaluator_report(self):return dict(success=True,error=None)
    def close(self):raise SystemExit(0)


class OpticalShutdownTests(unittest.TestCase):
    def test_complete_receipt_and_episode_are_persisted_before_fast_exit(self):
        with tempfile.TemporaryDirectory()as tmp:
            out=Path(tmp);receipt={};env=FastClosingEnvironment()
            def completed():receipt.update(status='physical_completed_unassessed')
            with patch('qualify_biology_optical_jobs.policy',lambda env:None):
                with self.assertRaises(SystemExit):execute_plate(env,out,1403,lambda:None,completed,lambda *a:self.fail('Unexpected failure'))
            self.assertEqual(receipt['status'],'physical_completed_unassessed')
            with gzip.open(out/'episode.json.gz','rt')as stream:self.assertTrue(json.load(stream)['success'])
            self.assertEqual(env.seed,1403)

    def test_fast_exit_zero_does_not_turn_a_failed_workflow_into_completion(self):
        with tempfile.TemporaryDirectory()as tmp:
            out=Path(tmp);receipt={}
            def failed(exc,detail):receipt.update(status='failed',error=str(exc))
            with patch('qualify_biology_optical_jobs.policy',side_effect=RuntimeError('retained diagnostic refusal')):
                with self.assertRaises(SystemExit):execute_plate(FastClosingEnvironment(),out,1,lambda:None,lambda:self.fail('Unexpected success'),failed)
            self.assertEqual(receipt['status'],'failed');self.assertIn('diagnostic refusal',receipt['error'])
            self.assertTrue((out/'failed-episode.json.gz').is_file())
            owner=dict(status='exited',returncode=0,stopped=True,termination_signal=None,command=['native'],owned_pid=42,owned_start_ticks=12)
            with self.assertRaisesRegex(RuntimeError,'pre-shutdown physical receipt'):validate_worker(out,receipt,owner,['native'])

    def test_parent_requires_exact_owned_command_exit_and_complete_receipt(self):
        with tempfile.TemporaryDirectory()as tmp:
            out=Path(tmp);(out/'episode.json.gz').write_bytes(b'fixture');run=dict(status='physical_completed_unassessed')
            owner=dict(status='exited',returncode=0,stopped=True,termination_signal=None,command=['native'],owned_pid=42,owned_start_ticks=12)
            validate_worker(out,run,owner,['native'])
            for change in [dict(returncode=1),dict(stopped=False),dict(interruption_signal=2),dict(command=['other']),dict(owned_start_ticks=None)]:
                with self.assertRaises(RuntimeError):validate_worker(out,run,{**owner,**change},['native'])


if __name__=='__main__':unittest.main()

from copy import deepcopy
import importlib.util
import json
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('paired_token_review', ROOT/'scripts/review_completed_paired_tokens_v1.py')
review = importlib.util.module_from_spec(spec); spec.loader.exec_module(review)


class CompletedPairedTokensTests(unittest.TestCase):
    def test_whole_run_cannot_ignore_pending_failed_or_extra_actual_calls(self):
        rows = [dict(status='completed'), dict(status='completed')]
        calls = [dict(status='completed', inference=dict(text='actual')) for _ in rows]
        self.assertTrue(review.complete_call_boundary(rows, calls))
        for status in ('requesting', 'failed', 'starting'):
            bad = deepcopy(rows); bad[-1]['status'] = status
            self.assertFalse(review.complete_call_boundary(bad, calls))
        self.assertFalse(review.complete_call_boundary(rows+[dict(status='requesting')], calls))
        self.assertFalse(review.complete_call_boundary(rows, calls[:-1]))
        self.assertFalse(review.complete_call_boundary([], []))
        incomplete = deepcopy(calls); incomplete[-1].pop('inference')
        self.assertFalse(review.complete_call_boundary(rows, incomplete))

    def test_actual_completed_world0_actor_and_native_records_match_boundary(self):
        folder = ROOT/'reports/structured-visual-science-001'
        actor = json.loads((folder/'actors/world-0/agent.json').read_text())
        calls = [c for d in actor['decisions'] for c in d.get('science_calls', [])]
        rows = [json.loads(p.read_text()) for p in sorted((folder/'inference/world-0').glob('call-*/record.json'))]
        self.assertTrue(review.complete_call_boundary(rows, calls))
        # A later or omitted native response cannot inherit this world prefix.
        self.assertFalse(review.complete_call_boundary(rows+[dict(status='completed')], calls))


if __name__ == '__main__':
    unittest.main()

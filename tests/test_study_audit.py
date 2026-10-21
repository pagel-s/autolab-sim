import importlib.util
from pathlib import Path
import unittest
spec=importlib.util.spec_from_file_location('study_audit',Path(__file__).resolve().parents[1]/'scripts/audit_study_outcomes.py')
audit=importlib.util.module_from_spec(spec);spec.loader.exec_module(audit)
class StudyAuditTests(unittest.TestCase):
    def test_right_winner_does_not_hide_bad_measurements(self):
        result=dict(status='completed',episodes=[dict(score=dict(operational_success=True,scientifically_valid=False,correct_source_ranking=True,relative_mass_errors={'a':.3},stale_measurement_jobs=['job-1']))])
        self.assertEqual(audit.classify(result),['biased_mass_accepted','stale_measurement_accepted'])
    def test_physical_failure_not_misattributed_to_reasoning(self):
        result=dict(status='completed',episodes=[dict(score=dict(operational_success=False),trace=[dict(feedback=dict(code='agent_stopped'))])])
        self.assertEqual(audit.classify(result,"RuntimeError('blocked motion: 0.1591 m')"),['physical_motion_failure'])
    def test_interrupted_run_not_counted_as_model_failure(self):
        self.assertEqual(audit.classify(dict(status='interrupted')),['incomplete_or_infrastructure_failure'])
if __name__=='__main__':unittest.main()

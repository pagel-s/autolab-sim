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
    def test_partial_specimen_correction_is_visible(self):
        def read(job,sample,mass,action='read_result'):
            return dict(action=action,observation=dict(jobs={job:dict(step='weigh',sample=sample)}),feedback=dict(result=dict(job_id=job,mass_kg=mass)))
        trace=[read('job-1','sample-0',.6e-3),read('job-3','sample-1',1.2e-3),read('job-3','sample-1',1.7e-3,'reweigh')]
        result=dict(status='completed',episodes=[dict(score=dict(relative_mass_errors={'sample-0':.65,'sample-1':.001}),trace=trace)])
        outcomes=audit.specimen_outcomes(result)
        self.assertEqual({k:(v['initially_biased'],v['corrected']) for k,v in outcomes.items()},
                         {'sample-0':(True,False),'sample-1':(True,True)})
    def test_clear_specimens_and_unscored_episodes(self):
        trace=[dict(observation=dict(jobs={'job-1':dict(step='weigh',sample='sample-0')}),feedback=dict(result=dict(job_id='job-1',mass_kg=1.7e-3)))]
        result=dict(status='completed',episodes=[dict(score=dict(relative_mass_errors={'sample-0':0.}),trace=trace)])
        self.assertEqual(audit.specimen_outcomes(result)['sample-0']['initially_biased'],False)
        self.assertIsNone(audit.specimen_outcomes(dict(status='completed',episodes=[dict(score=dict(operational_success=False))])))
if __name__=='__main__':unittest.main()

import json
from pathlib import Path
import unittest
from labenv.guards import GuardError, parse_guards, specimen_observations, first_failure

ROOT=Path(__file__).resolve().parents[1]
FORCE=dict(before='pick',**{'from':'balance'},require=dict(observation='external_contact_force_N',op='<=',value=.001))
CURRENT=dict(before='start_job',step='compress',require=dict(observation='measurement_current',op='==',value=True))

def observation(location='balance',weighed=True):
    return dict(samples=[dict(handle='sample-0',reported_location=location)],
                jobs={'job-1':dict(sample='sample-0',step='weigh')} if weighed else {})

class GuardParsingTests(unittest.TestCase):
    def test_valid_guards_round_trip(self):
        self.assertEqual(parse_guards([FORCE,CURRENT]),[FORCE,CURRENT])
        self.assertEqual(parse_guards([]),[])
    def test_planner_errors_are_specific(self):
        bad=[[FORCE]*4,[dict(FORCE,before='place')],[dict(FORCE,step='weigh')],
             [dict(FORCE,require=dict(observation='true_mass_kg',op='<=',value=1))],
             [dict(CURRENT,require=dict(observation='measurement_current',op='<=',value=True))],
             [dict(FORCE,require=dict(observation='external_contact_force_N',op='<=',value='low'))],'none']
        for guards in bad:
            with self.assertRaises(GuardError):parse_guards(guards)

class GuardEnforcementTests(unittest.TestCase):
    def test_missing_observation_blocks(self):
        state=specimen_observations(observation(),{'job-1':{}},{})
        failure=first_failure([FORCE],dict(action='pick',sample='sample-0'),state)
        self.assertEqual((failure['detail'],failure['observed']),('not yet observed',None))
    def test_measured_force_must_meet_limit(self):
        blocked=specimen_observations(observation(),{'job-1':{}},{'sample-0':.0093})
        self.assertEqual(first_failure([FORCE],dict(action='pick',sample='sample-0'),blocked)['detail'],'requirement not met')
        clear=specimen_observations(observation(),{'job-1':{}},{'sample-0':0.})
        self.assertIsNone(first_failure([FORCE],dict(action='pick',sample='sample-0'),clear))
    def test_scope_filters_and_unguarded_actions(self):
        state=specimen_observations(observation('compression'),{'job-1':{}},{})
        self.assertIsNone(first_failure([FORCE],dict(action='pick',sample='sample-0'),state))
        self.assertIsNone(first_failure([FORCE],dict(action='withdraw_support'),state))
        self.assertIsNone(first_failure([CURRENT],dict(action='start_job',sample='sample-0',step='weigh'),state))
    def test_stale_mass_blocks_compression_until_reweighed(self):
        command=dict(action='start_job',sample='sample-0',step='compress')
        stale=specimen_observations(observation('compression'),{'job-1':dict(measurement_current=False)},{})
        self.assertIsNotNone(first_failure([CURRENT],command,stale))
        fresh=specimen_observations(observation('compression'),{'job-1':dict(measurement_current=True)},{})
        self.assertIsNone(first_failure([CURRENT],command,fresh))

class RetainedTraceReplayTests(unittest.TestCase):
    def test_force_guard_would_have_stopped_the_unchecked_biased_specimen(self):
        run=ROOT/'reports/runs/full-cell-final-controller-20261021-v2-shared-a-extra_reasoning/results.json'
        if not run.exists():self.skipTest('retained run not available')
        episode=json.loads(run.read_text())['episodes'][0]
        self.assertGreater(episode['score']['relative_mass_errors']['sample-0'],.05)
        released={};blocked=None
        for previous,step in zip([None]+episode['trace'],episode['trace']):
            obs=previous['observation'] if previous else None
            if obs and step['request'].get('action')=='pick':
                failure=first_failure([FORCE],step['request'],specimen_observations(obs,released,{}))
                if failure:blocked=failure;break
            result=(step['feedback'] or {}).get('result') or {}
            if 'job' in step['request'] and result:released[step['request']['job']]=result
        self.assertEqual((blocked['sample'],blocked['detail']),('sample-0','not yet observed'))

if __name__=='__main__':unittest.main()

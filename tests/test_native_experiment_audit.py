import unittest
from copy import deepcopy
from labenv.native_experiment_audit import audit


class ExperimentAuditTests(unittest.TestCase):
    def evidence(self,mass=.008):
        commands=[dict(action='weigh'),dict(action='elastic_test',force_N=-10),dict(action='accept_result')]
        energy=.5*100*.04/(2e9*.035*.03)
        events=[dict(action='weigh',step=1,command=dict(requested_action=commands[0])),
                dict(outcome='mass',step=2,mass_kg=mass,revision=0),
                dict(action='assay',step=3,command=dict(requested_action=commands[1])),
                dict(outcome='assay',step=4,job_id='world-0-epoch-0-job-1',result=dict(elastic_strain_energy_J=energy,within_declared_small_strain_domain=True)),
                dict(outcome='assay_submitted',step=3,job_id='world-0-epoch-0-job-1',parameters=dict(force_N=-10)),
                dict(action='accept',step=5,command=dict(requested_action=commands[2])),
                dict(outcome='result_accepted',step=5,mass_kg=mass,revision=0,energy_J=energy),dict(outcome='balance_complete',step=6)]
        return dict(status='evaluated',operations_completed=True,execution_mode='custom_plan_evaluation',gpu_dynamics_enabled=True,
            num_envs=1,requested_stage='balance',scientific_plan=dict(commands=commands),peak_workstation_contact_N=[0.],
            worlds=[dict(id=0,operations_completed=True,events=events,scientific_evaluation=dict(scientifically_valid=abs(mass/.008-1)<=.05))])
    def test_invalid_science_can_complete_operations_without_being_promoted(self):
        a=audit(self.evidence(.003))
        self.assertTrue(a['operation_integrity_passed']);self.assertEqual(a['status'],'invalid_science')
        self.assertEqual(a['scientific_valid_worlds'],0)
    def test_valid_plan_does_not_need_a_prescribed_recovery(self):
        self.assertEqual(audit(self.evidence())['status'],'passed')
    def test_refused_new_acquisition_cannot_be_scored_using_an_older_valid_mass(self):
        report=self.evidence();events=report['worlds'][0]['events']
        for e in events:
            if e['step']>=5:e['step']+=5
        repeat=dict(action='weigh');report['scientific_plan']['commands'].insert(2,repeat)
        events[-3:-3]=[dict(action='weigh',step=6,command=dict(requested_action=repeat)),
            dict(outcome='measurement_quality_failed',step=8,quality=dict(force_span_fraction=.033,max_force_span_fraction=.02))]
        assessed=audit(report)
        self.assertEqual(assessed['status'],'failed')
        lineage=next(c for c in assessed['checks'] if c['name']=='world_0_fresh_measurement_lineage')
        self.assertFalse(lineage['passed'])
    def test_unfinished_operations_are_unscored_not_invalid_accepted_conclusions(self):
        report=self.evidence(.003);world=report['worlds'][0]
        world['events']=world['events'][:5];world.pop('scientific_evaluation');world['operations_completed']=False
        report.update(status='failed',operations_completed=False)
        assessed=audit(report)
        self.assertEqual(assessed['status'],'failed');self.assertEqual(assessed['scientific_invalid_worlds'],0)
        self.assertEqual(assessed['scientific_unscored_worlds'],1)
    def test_unrequested_recovery_stale_mass_or_swapped_job_fails(self):
        good=self.evidence()
        bad=deepcopy(good);bad['worlds'][0]['events'].insert(2,dict(action='withdraw',step=2,command=dict(requested_action=dict(action='withdraw_support'))))
        self.assertFalse(audit(bad)['operation_integrity_passed'])
        bad=deepcopy(good);bad['worlds'][0]['events'][3]['job_id']='world-1-epoch-0-job-1'
        self.assertFalse(audit(bad)['operation_integrity_passed'])
        bad=deepcopy(good);bad['worlds'][0]['scientific_evaluation']['scientifically_valid']=False
        self.assertFalse(audit(bad)['operation_integrity_passed'])
    def test_wrong_requested_force_or_energy_is_not_trusted(self):
        for mode in ('force','energy'):
            bad=self.evidence()
            if mode=='force':next(e for e in bad['worlds'][0]['events'] if e.get('outcome')=='assay_submitted')['parameters']['force_N']=-20
            else:next(e for e in bad['worlds'][0]['events'] if e.get('outcome')=='assay')['result']['elastic_strain_energy_J']*=2
            self.assertFalse(audit(bad)['operation_integrity_passed'])

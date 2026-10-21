import copy
import unittest
from labenv.native_lab_audit import audit


def fixture():
    worlds=[]
    for i in range(2):
        events=[dict(outcome='bilateral_grasp',finger_forces_N=[2.,2.]) for _ in range(2)]
        events += [dict(outcome='lift_verified',measured_lift_m=.1) for _ in range(2)]
        events += [dict(outcome='verified_deposit',station=s,error_m=.001,support_force_N=.078) for s in ('measurement','archive')]
        events += [dict(outcome='mass',label='initial',revision=0,mass_kg=.004,step=100),
                   dict(action='withdraw',step=110),dict(outcome='mass',label='fresh',revision=1,mass_kg=.008,step=120)]
        events += [dict(outcome='assay',job_id=f'world-{i}-assay',result=dict(
            elastic_strain_energy_J=.5*100*.04/(2e9*.035*.03),within_declared_small_strain_domain=True))]
        events += [dict(outcome='docked'),dict(outcome='docked'),dict(outcome='workflow_complete')]
        worlds.append(dict(id=i,status='passed',events=events,scientific_evaluation=dict(scientifically_valid=True)))
    return dict(status='passed',workflow_qualified=True,requested_stage='workflow',num_envs=2,
        gpu_dynamics_enabled=True,is_fixed_base=False,contact_matrix_shape=[2,1,5,3],
        peak_workstation_contact_N=[0.,0.],worlds=worlds,
        reset_isolation=dict(passed=True,reset_world=0,untouched_worlds=[1],commands_unchanged=True,results_unchanged=True))


class NativeAuditTests(unittest.TestCase):
    def test_finite_strain_provider_is_checked_against_independent_constitutive_reference(self):
        p=fixture();p['process_provider']='hyperelastic'
        for w in p['worlds']:
            w['assay_force_N']=-320.25
            assay=next(e for e in w['events'] if e.get('outcome')=='assay')
            assay['result']=dict(stretch=.8,elastic_strain_energy_J=1.176,within_declared_domain=True)
        self.assertEqual(audit(p)['status'],'passed')
        p['worlds'][0]['events'][-4]['result']['elastic_strain_energy_J']=2.
        self.assertEqual(audit(p)['status'],'failed')
    def test_complete_bounded_evidence_passes(self):
        self.assertEqual(audit(fixture())['status'],'passed')

    def test_scene_or_pickup_is_not_complete_lab(self):
        for stage in ('scene','pickup','drive','balance'):
            p=fixture();p['requested_stage']=stage;p['workflow_qualified']=False
            self.assertEqual(audit(p)['status'],'failed')

    def test_wrong_contact_partition_missing_grasp_and_stale_mass_fail(self):
        cases=[]
        p=fixture();p['contact_matrix_shape']=[1,2,5,3];cases.append(p)
        p=fixture();p['worlds'][0]['events']=[e for e in p['worlds'][0]['events'] if e.get('outcome')!='bilateral_grasp'];cases.append(p)
        p=fixture();next(e for e in p['worlds'][0]['events'] if e.get('label')=='fresh')['revision']=0;cases.append(p)
        p=fixture();p['peak_workstation_contact_N'][0]=float('nan');cases.append(p)
        for p in cases:
            with self.subTest(p=p):self.assertEqual(audit(p)['status'],'failed')

    def test_cross_world_job_reuse_and_reset_interference_fail(self):
        for mode in ('job','reset'):
            p=fixture()
            if mode=='reset':p['reset_isolation']['commands_unchanged']=False
            else:next(e for e in p['worlds'][1]['events'] if e.get('outcome')=='assay')['job_id']='world-0-assay'
            self.assertEqual(audit(p)['status'],'failed')

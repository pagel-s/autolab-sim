from copy import deepcopy
import unittest
from labenv.native_reward_contract_v1 import RewardLedger,terminal_outcome,terminal_assessment

NETWORK={'spatial_instrument':{'archive_station':'archive'},'stations':[{'id':'archive','sample_position_m':[1,2,3]}]}
def valid_events():
 rows=[dict(outcome='mass',mass_kg=.008,revision=0),dict(outcome='assay_submitted',job_id='world-0-epoch-1-job-1',parameters={'mass_kg':.008,'specimen_id':'world-0-epoch-1-specimen'}),
       dict(outcome='assay',job_id='world-0-epoch-1-job-1',result={'elastic_strain_energy_J':.01,'within_declared_domain':True,'specimen_id':'world-0-epoch-1-specimen'}),
       dict(outcome='result_accepted',mass_kg=.008,revision=0,energy_J=.01),
       dict(outcome='verified_deposit',station='archive',sample_position_m=[1,2,3],error_m=0.,finger_contact_N=0.,support_force_N=.07848),dict(outcome='workflow_complete')]
 return [dict(world=0,epoch=1,step=i,**row)for i,row in enumerate(rows)]
class NativeRewardTests(unittest.TestCase):
 def test_archive_and_self_reported_success_do_not_make_biased_mass_valid(self):
  state=dict(epoch=1,done=True,scientific_valid=True)
  self.assertEqual(terminal_outcome(state,valid_events(),.008,NETWORK,0),'valid')
  for mutation in ('mass','stale','contact','job_mass','numerics','world','job_world','specimen','infinite_contact','negative_contact','unfinished_weigh','unfinished_assay','stale_assay'):
   rows=valid_events()
   if mutation=='infinite_contact':rows[-2]['support_force_N']=float('inf')
   elif mutation=='negative_contact':rows[-2]['finger_contact_N']=-1.
   elif mutation=='unfinished_weigh':rows.insert(3,dict(world=0,epoch=1,step=2,action='weigh'))
   elif mutation=='unfinished_assay':rows.insert(3,dict(world=0,epoch=1,step=2,action='assay'))
   elif mutation=='stale_assay':
    rows.insert(3,dict(world=0,epoch=1,step=2,outcome='support_withdrawal_started',revision=1))
    rows.insert(4,dict(world=0,epoch=1,step=2,outcome='mass',mass_kg=.008,revision=1));rows[5]['revision']=1
   elif mutation=='mass':rows[0]['mass_kg']=rows[3]['mass_kg']=.003
   elif mutation=='stale':rows.insert(3,dict(world=0,epoch=1,step=2,outcome='support_withdrawal_started',revision=1))
   elif mutation=='contact':rows[-2]['support_force_N']=0.
   elif mutation=='job_mass':rows[1]['parameters']['mass_kg']=.003
   elif mutation=='numerics':rows[2]['result']['within_declared_domain']=False
   elif mutation=='job_world':rows[1]['job_id']=rows[2]['job_id']='world-1-epoch-1-job-1'
   elif mutation=='specimen':rows[1]['parameters']['specimen_id']=rows[2]['result']['specimen_id']='world-1-epoch-1-specimen'
   else:rows[0]['world']=1
   self.assertEqual(terminal_outcome(state,rows,.008,NETWORK,0),'invalid',mutation)
 def test_scientific_measurement_and_archive_contact_are_not_conflated(self):
  rows=valid_events();rows[-2]['support_force_N']=3*.008*9.81
  assessment=terminal_assessment(dict(epoch=1,done=True),rows,.008,NETWORK,0)
  self.assertTrue(assessment['measurement_valid']);self.assertFalse(assessment['archive_custody_qualified'])
  self.assertEqual(assessment['reward_class'],'invalid')
  rows=valid_events();rows[0]['mass_kg']=rows[3]['mass_kg']=.003
  assessment=terminal_assessment(dict(epoch=1,done=True),rows,.008,NETWORK,0)
  self.assertFalse(assessment['measurement_valid']);self.assertTrue(assessment['archive_custody_qualified'])
  self.assertEqual(assessment['reward_class'],'invalid')
 def test_unresolved_and_missing_terminal_do_not_earn_success(self):
  self.assertIsNone(terminal_outcome({'done':False},[],None,NETWORK,0))
  self.assertEqual(terminal_outcome({'done':True,'unresolved':True},[],None,NETWORK,0),'unresolved')
  self.assertEqual(terminal_outcome({'epoch':1,'done':True,'unresolved':True},valid_events(),.003,NETWORK,0),'invalid')
 def test_repeated_reads_cannot_farm_reward_or_pay_terminal_twice(self):
  ledger=RewardLedger(1)
  first=ledger.update(0,1,8,1/30,0);same=ledger.update(0,1,8,1/30,0)
  self.assertLess(first['total'],0.);self.assertEqual(same['total'],0.)
  for step in range(16,80,8):self.assertLess(ledger.update(0,1,step,1/30,0)['total'],0.)
  final=ledger.update(0,1,80,1/30,1,'valid');self.assertAlmostEqual(final['total'],1-.01-.0001/30)
  self.assertEqual(ledger.update(0,1,88,1/30,1,'valid')['terminal'],0.)
  with self.assertRaises(ValueError):ledger.update(0,1,96,1/30,1,'invalid')
 def test_partial_reset_preserves_neighbor_and_requires_new_epoch(self):
  ledger=RewardLedger(2);ledger.update(0,1,8,1/30,1,'valid');ledger.update(1,1,8,1/30,1)
  with self.assertRaises(ValueError):ledger.update(0,2,16,1/30,0)
  neighbor=deepcopy(ledger.states[1]);ledger.reset([0]);self.assertEqual(ledger.states[1],neighbor)
  with self.assertRaises(ValueError):ledger.update(0,1,16,1/30,0)
  result=ledger.update(0,2,16,1/30,0);self.assertEqual(result['terminal'],0.);self.assertEqual(ledger.states[1],neighbor)
 def test_costs_have_physical_units_and_inactive_worlds_do_not_pay_neighbors_time(self):
  a,b=RewardLedger(1),RewardLedger(1)
  total_a=sum(a.update(0,1,i,.05,0)['time_cost']for i in range(1,21))
  total_b=sum(b.update(0,1,i,.025,0)['time_cost']for i in range(1,41))
  self.assertAlmostEqual(total_a,total_b);self.assertAlmostEqual(total_a,-.0001)
  self.assertEqual(a.update(0,1,21,.05,0,active=False)['total'],0.)
  with self.assertRaises(ValueError):a.update(0,1,20,.05,0)
if __name__=='__main__':unittest.main()

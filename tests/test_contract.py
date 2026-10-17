import sys, unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from workflow_runtime import Workflow, Sample, Evidence, Rejected
class ContractTests(unittest.TestCase):
 def evidence(self,s,d,error=0):return Evidence(s,d,True,True,error,'test_fixture')
 def test_nominal_both_configurations(self):
  for name,kind,pairs,out in [('materials','specimen',[('weigh','balance'),('compress','compression')],'tested_rack'),('biology','plate384_carrier',[('incubate','incubator'),('read','reader')],'output_rack')]:
   w=Workflow(name,[Sample('A',kind)]);w.identify('A','A')
   for step,d in pairs:
    w.transfer('A',d,self.evidence('A',d));j=w.start('A',step,d,{g:True for g in w.devices[d]['gates']},10)
    with self.assertRaises(Rejected):w.finish(j,{'sample_id':'A','job_id':j,'provenance':'synthetic_debug'})
    w.advance(10);w.finish(j,{'sample_id':'A','job_id':j,'provenance':'synthetic_debug'})
   w.archive('A',out,self.evidence('A',out));self.assertTrue(w.success('A'))
 def test_failure_and_recovery(self):
  w=Workflow('materials',[Sample('A','specimen'),Sample('B','specimen')]);w.identify('A','A');w.identify('B','B')
  with self.assertRaises(Rejected):w.identify('A','B')
  with self.assertRaises(Rejected):w.transfer('A','balance',self.evidence('A','balance',.02))
  self.assertEqual(w.samples['A'].location,'input')
  w.transfer('A','balance',self.evidence('A','balance'))
  with self.assertRaises(Rejected):w.transfer('B','balance',self.evidence('B','balance'))
  with self.assertRaises(Rejected):w.start('A','weigh','balance',{},10)
  j=w.start('A','weigh','balance',{g:True for g in w.devices['balance']['gates']},10)
  with self.assertRaises(Rejected):w.transfer('A','compression',self.evidence('A','compression'))
  w.advance(10)
  with self.assertRaises(Rejected):w.finish(j,{'sample_id':'B','job_id':j,'provenance':'synthetic_debug'})
  w.finish(j,{'sample_id':'A','job_id':j,'provenance':'synthetic_debug'})
  w.transfer('A','compression',self.evidence('A','compression'));w.transfer('B','balance',self.evidence('B','balance'))
 def test_physics_evidence_required(self):
  w=Workflow('materials',[Sample('A','specimen')],mode='isaac');w.identify('A','A')
  with self.assertRaises(Rejected):w.transfer('A','balance',self.evidence('A','balance'))
 def test_dependencies_and_compatibility(self):
  w=Workflow('biology',[Sample('A','plate384_carrier')]);w.identify('A','A')
  with self.assertRaises(Rejected):w.transfer('A','compression',self.evidence('A','compression'))
  w.transfer('A','reader',self.evidence('A','reader'))
  with self.assertRaises(Rejected):w.start('A','read','reader',{g:True for g in w.devices['reader']['gates']},1)
if __name__=='__main__':unittest.main()

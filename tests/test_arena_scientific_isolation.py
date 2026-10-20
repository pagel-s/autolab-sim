import unittest
from types import SimpleNamespace as NS
import torch
from integrations.arena.scientific_interface import ScientificBalanceInterface
class Scene(dict):pass
class Isolation(unittest.TestCase):
 def setUp(self):
  scene=Scene();scene.env_origins=torch.zeros(3,3);self.pose=torch.zeros(3,7)
  def write(pose,env_ids):self.pose[env_ids]=pose
  scene['support']=NS(data=NS(root_pose_w=NS(torch=self.pose)),write_root_pose_to_sim=write)
  self.forces=torch.zeros(3,1,2,3);self.forces[:,0,0,2]=.008*9.81
  scene.sensors={'sample_contact':NS(data=NS(normal_force_matrix_w=NS(torch=self.forces)))}
  self.api=ScientificBalanceInterface(NS(num_envs=3,device='cpu',scene=scene))
 def test_intervention_and_reset_do_not_leak_across_worlds(self):
  self.api.command('reweigh');self.api.command('accept')
  self.api.command('withdraw_support',[1]);self.assertEqual(self.api.command('accept',[1])['accepted'],[False])
  self.assertEqual(self.api.evaluate(.008)['scientifically_valid'],[True,False,True])
  self.assertEqual(self.pose[:,2].tolist()[::2],[0.,0.])
  self.api.command('reweigh',[1]);self.api.command('accept',[1]);self.api.reset(torch.tensor([2]))
  self.assertEqual(self.api.evaluate(.008)['scientifically_valid'],[True,True,False])
 def test_invalid_selection_cannot_partially_mutate_world(self):
  for ids in ([0,0],[-1],[3],[True],[]):
   with self.assertRaises(ValueError):self.api.command('withdraw_support',ids)
  self.assertEqual(self.pose.count_nonzero().item(),0)
if __name__=='__main__':unittest.main()

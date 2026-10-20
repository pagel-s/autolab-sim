import unittest
import torch
from labenv.choice_reasoning import ReasonThenChoice
class ReasoningBoundaryTests(unittest.TestCase):
 def setUp(self):self.processor=ReasonThenChoice(2,9,8,2,[[1,2],[1,3]])
 def allowed(self,suffix):
  scores=self.processor(torch.tensor([[4,4,*suffix]]),torch.zeros(1,10))
  return torch.isfinite(scores[0]).nonzero().flatten().tolist()
 def test_budget_and_grammar_are_separate(self):
  self.assertEqual(self.allowed([5]),[0,1,2,3,4,5,6,7,9])
  self.assertEqual(self.allowed([5,6]),[9])
  self.assertEqual(self.allowed([5,9]),[1])
  self.assertEqual(self.allowed([5,9,1]),[2,3])
  self.assertEqual(self.allowed([5,9,1,2]),[8])
 def test_invalid_answer_prefix_is_rejected(self):
  with self.assertRaises(ValueError):self.allowed([9,7])
if __name__=='__main__':unittest.main()

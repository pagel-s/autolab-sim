"""Bounded reasoning followed by an exact choice grammar for a local Qwen model.

The cap is explicit harness assistance. Reasoning tokens count against the same
output limit; no hidden extra inference call or post-hoc repair is performed.
"""
import torch
from transformers import LogitsProcessor

class ReasonThenChoice(LogitsProcessor):
    def __init__(self,prompt_length,end_think_id,eos_id,thought_cap,options=None):
        self.prompt_length=prompt_length;self.end_think_id=end_think_id;self.eos_id=eos_id
        self.thought_cap=thought_cap;self.options=options
    def __call__(self,input_ids,scores):
        if input_ids.shape[0]!=1:raise ValueError('Only one greedy sequence is supported')
        suffix=input_ids[0,self.prompt_length:].tolist()
        if self.end_think_id not in suffix:
            if len(suffix)>=self.thought_cap:allowed=[self.end_think_id]
            else:
                scores[:,self.eos_id]=-float('inf');return scores
        elif self.options is None:return scores
        else:
            prefix=suffix[suffix.index(self.end_think_id)+1:]
            matches=[x for x in self.options if x[:len(prefix)]==prefix]
            allowed=sorted({x[len(prefix)] if len(x)>len(prefix) else self.eos_id for x in matches})
            if not allowed:raise ValueError('Choice prefix violates grammar')
        masked=torch.full_like(scores,-float('inf'));masked[:,allowed]=scores[:,allowed]
        return masked

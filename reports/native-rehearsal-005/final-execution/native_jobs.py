"""Bounded asynchronous instrument microbatches with per-world reset epochs.

The queue dispatches numerical providers only; physical loading is checked by
the caller. Reset cancels pending jobs and invalidates only that world's results.
"""
from copy import deepcopy


class NativeInstrumentJobs:
    def __init__(self, num_worlds, max_delay_steps=64):
        if type(num_worlds)is not int or num_worlds<1 or type(max_delay_steps)is not int or max_delay_steps<0:
            raise ValueError('Positive world count and nonnegative dispatch delay required')
        self.num_worlds=num_worlds;self.max_delay_steps=max_delay_steps
        self.epochs=[0]*num_worlds;self.sequence=[0]*num_worlds
        self.pending={};self.results={};self.batches=[]

    def _world(self, world):
        if type(world)is not int or not 0<=world<self.num_worlds:raise ValueError('Unknown world')

    def submit(self, world, parameters, step):
        self._world(world)
        if any(p['world']==world for p in self.pending.values()):raise ValueError('World instrument already busy')
        self.sequence[world]+=1
        key=f'world-{world}-epoch-{self.epochs[world]}-job-{self.sequence[world]}'
        self.pending[key]=dict(world=world,epoch=self.epochs[world],parameters=deepcopy(parameters),submitted_step=step)
        return key

    def dispatch(self, step, solve):
        if not self.pending:return []
        if len(self.pending)<self.num_worlds and step-min(p['submitted_step'] for p in self.pending.values())<self.max_delay_steps:
            return []
        keys=list(self.pending);jobs=[self.pending[k] for k in keys]
        values=solve([deepcopy(p['parameters']) for p in jobs])
        if len(values)!=len(keys):raise RuntimeError('Provider returned wrong batch length')
        # Do not partially publish a failed/malformed provider batch.
        for job in jobs:
            if job['epoch']!=self.epochs[job['world']]:raise RuntimeError('Reset epoch changed during provider execution')
        prepared={key:deepcopy(value) for key,value in zip(keys,values)}
        self.results.update(prepared)
        for key in keys:del self.pending[key]
        self.batches.append(dict(step=step,job_ids=keys,size=len(keys)))
        return keys

    def result(self, world, key):
        self._world(world)
        if not key.startswith(f'world-{world}-epoch-{self.epochs[world]}-'):
            raise ValueError('Cross-world or stale-epoch result access')
        return deepcopy(self.results.get(key))

    def reset(self, world):
        self._world(world)
        self.pending={k:p for k,p in self.pending.items() if p['world']!=world}
        prefix=f'world-{world}-'
        self.results={k:v for k,v in self.results.items() if not k.startswith(prefix)}
        self.epochs[world]+=1;self.sequence[world]=0

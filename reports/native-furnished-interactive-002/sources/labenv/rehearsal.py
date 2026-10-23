"""Bounded operational rehearsals constructed independently of the final world."""
from copy import deepcopy
import hashlib
import json
import random
import time
from .facility import Facility


class NoScientificOutcomes:
    def result(self, provider, sample, job):
        return dict(sample_id=sample['id'], job_id=job,
                    provenance='rehearsal_process_only', scientific_prediction=False)


def rehearse(domain, level, plan, trials, recover, batch):
    from .protocol_benchmark import make_case
    from scripts.run_facility import run_reference
    start=time.monotonic()
    results=[]
    for trial in range(trials):
        seed=81000+trial  # Common rehearsal worlds make candidate-plan comparisons paired.
        rng=random.Random(seed)
        # Never clone the evaluation case, its source bindings or its injected fault.
        case=make_case(domain,level,'development')
        c=deepcopy(case['configuration'])
        for sample in c['samples']:
            sample.pop('inspection_fixture',None)
            sample.pop('source',None)
            # Validator requires provider bindings; switch all rehearsal outcomes below.
        for step in c['workflow']['steps']:
            if step['kind']=='process':step['provider']='process_event'
        if domain=='materials':
            for sample in c['samples']:
                sample['inspection_fixture']=dict(residual_mm=rng.choice([0.,.2,1.,2.5]),recoverable=True)
        else:
            readers=[s for s in c['layout']['stations'].values() if s['device']=='reader']
            for reader in readers:reader['downtime_s']=[]
            unavailable=rng.choice(readers)
            duration=rng.choice([0,600,1100])
            unavailable['downtime_s']=[[0,duration]] if duration else []
        env=Facility(c,providers=NoScientificOutcomes())
        failure=None
        try:
            run_reference(env,recover=recover,bindings={s['id']:s['stations'] for s in plan['steps'] if s['stations']})
        except RuntimeError as exc:
            failure='executor stopped after a rejected action or scheduling deadlock'
        observation=env.observe()
        results.append(dict(seed=seed,completed=env.success,within_deadline=env.time<=case['deadline_s'],
                            elapsed_s=env.time,actions=env.actions,
                            release_retries=sum(s['release_retries'] for s in env.samples.values()),
                            sample_observations=observation['samples'],
                            recent_feedback=deepcopy(env.trace[-6:]),failure=failure,
                            world_sha256=hashlib.sha256(json.dumps(c,sort_keys=True).encode()).hexdigest()))
    return dict(evidence_mode='operational_contract_rehearsal',physical_rollouts=False,
                scientific_outcomes_available=False,distribution='authored-release-and-reader-availability-v1',
                executor='public-observation reference scheduler; optional release retry',
                trials=results,wall_time_s=time.monotonic()-start,
                limitation='Independent template worlds, not calibrated uncertainty or a physical digital twin.')

"""Fresh endpoint observations from an explicit, unvalidated stochastic surrogate.

Source triplicates estimate endpoint mean/variance only. This is not a kinetic
model or a new empirical experiment. A new preparation ID creates independent
random innovations; rereading one preparation returns exactly the same values.
"""
from copy import deepcopy
import hashlib
import json
import math
import random
from statistics import mean, stdev

class SimulatedRepeatPlate:
    def __init__(self, source, *, preparation_id, seed, batch_cv=.08, noise_floor_cv=.02):
        if not isinstance(preparation_id,str) or not preparation_id:raise ValueError('Preparation identity required')
        if type(seed) is not int or seed<0:raise ValueError('Nonnegative integer seed required')
        if not all(type(v) in (int,float) and math.isfinite(v) and 0<=v<=1 for v in (batch_cv,noise_floor_cv)):raise ValueError('CV must be finite in [0,1]')
        self.preparation_id=preparation_id
        base=source.result('source','source')
        digest=hashlib.sha256(f'{seed}:{preparation_id}'.encode()).digest()
        rng=random.Random(int.from_bytes(digest,'big'))
        def factor(cv):
            sigma=math.sqrt(math.log1p(cv*cv))
            return rng.lognormvariate(-sigma*sigma/2,sigma)
        batch=factor(batch_cv)
        self.result_data=deepcopy(base)
        for row in self.result_data['formulations']:
            values=[r['fluorescence_au'] for r in row['readings'] if r['quality']=='reported']
            if len(values)<2:raise ValueError('At least two source observations required')
            center=mean(values)
            cv=max(stdev(values)/center if center>0 else 0,noise_floor_cv)
            row['readings']=[dict(well=None,replicate_id=f'{preparation_id}:{row["id"]}:{i}',fluorescence_au=center*batch*factor(cv),quality='reported') for i in range(3)]
            row['mapping_status']='simulated_new_preparation; no empirical well assignment'
        self.result_data.update(provenance='simulated_repeat',preparation_id=preparation_id,
            parent_source=dict(sha256=base['sha256'],source=base['source'],doi=base['doi']),
            model=dict(name='source_conditioned_lognormal_endpoint_v1',batch_cv=batch_cv,noise_floor_cv=noise_floor_cv,source_code_sha256=hashlib.sha256(__import__('pathlib').Path(__file__).read_bytes()).hexdigest()),
            limitation='Unvalidated stochastic endpoint surrogate. Source mean/variance estimated from 2–3 observations; authored batch variability. No new empirical measurements, kinetic or fluid simulation.',
            timing='New prepared-plate endpoint after programmed incubation; no temperature/time response model.')
        for key in ('source','doi','revision'):
            self.result_data.pop(key,None)
        self.result_data['sha256']=hashlib.sha256(json.dumps(self.result_data['formulations'],sort_keys=True).encode()).hexdigest()
    def result(self,sample_id,job_id):
        return dict(deepcopy(self.result_data),sample_id=sample_id,job_id=job_id)


def analyze_independent_repeats(plates):
    """Normalize within each preparation; preparation is the independent unit."""
    from recorded_biology_controls import normalize
    ids=[p.get('preparation_id') for p in plates]
    if len(plates)<2 or any(not isinstance(x,str) or not x for x in ids) or len(set(ids))!=len(ids):
        raise ValueError('At least two distinct preparations required; rereads are not repeats')
    if any(p.get('provenance')!='simulated_repeat' for p in plates):raise ValueError('This analysis is for explicitly simulated repeats')
    groups={}
    for plate in plates:
        def values(row):return [r['fluorescence_au'] for r in row['readings'] if r['quality']=='reported']
        def control(role):
            rows=[r for r in plate['formulations'] if r['role']==role]
            if len(rows)!=1:raise ValueError('Exactly one '+role+' control required')
            return values(rows[0])
        background,reference=control('background'),control('reference')
        seen=set()
        for row in plate['formulations']:
            if row['role']!='formulation':continue
            if row['id'] in seen:raise ValueError('Duplicate formulation within preparation')
            seen.add(row['id'])
            normalized=normalize(values(row),background,reference)
            groups.setdefault(row['id'],[]).append(dict(preparation_id=plate['preparation_id'],mean=normalized['mean']))
    if not groups or any(len(rows)!=len(plates) for rows in groups.values()):raise ValueError('Matched formulations across all preparations required')
    rows=[]
    for formulation,preparations in groups.items():
        means=[r['mean'] for r in preparations]
        rows.append(dict(formulation=formulation,preparations=preparations,n_independent_preparations=len(means),mean=mean(means),between_preparation_sd=stdev(means),mean_standard_error=stdev(means)/math.sqrt(len(means))))
    return dict(rows=rows,normalization='Within-preparation reference-minus-background; distinct from global ORI source ranking',independent_unit='prepared plate, not well or reread',limitation='Descriptive statistics from an unvalidated endpoint surrogate; small-n uncertainty and biological validity unestablished')

"""Predeclared isolation controls for the unqualified cyclic MPM provider."""
from copy import deepcopy
from .mpm_compression import validate_job


def coordinate_cases(jobs):
    if not isinstance(jobs,list)or len(jobs)!=3:raise ValueError('Three recorded elastic/plastic/elastic jobs required')
    jobs=[validate_job(j)for j in jobs]
    without_id=lambda j:{k:v for k,v in j.items()if k!='id'}
    if without_id(jobs[0])!=without_id(jobs[2]):raise ValueError('Identical elastic duplicate required')
    changed=deepcopy(jobs);changed[1].update(young_pa=100000.,yield_stress_pa=100.)
    if changed[1]==jobs[1]:raise ValueError('Neighbor control must actually perturb material parameters')
    for j in changed:validate_job(j)
    return [dict(name='single-elastic',jobs=[jobs[0]],coordinate_layout='translated'),
        dict(name='translated-control',jobs=deepcopy(jobs),coordinate_layout='translated'),
        dict(name='coincident-worlds',jobs=deepcopy(jobs),coordinate_layout='coincident'),
        dict(name='coincident-neighbor-perturbed',jobs=changed,coordinate_layout='coincident')]

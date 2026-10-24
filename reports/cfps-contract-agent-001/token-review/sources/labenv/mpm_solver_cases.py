"""Predeclared solver-only MPM isolation interventions; no acceptance changes."""
from copy import deepcopy

from .mpm_coordinate_cases import coordinate_cases

SOLVERS=('gs-batched','gs','jacobi')


def solver_cases(jobs):
    controls=coordinate_cases(jobs)
    base=controls[2]['jobs'];neighbor=controls[3]['jobs'];result=[]
    for mode in SOLVERS:
        for suffix,inputs in (('single',[base[0]]),('duplicate',base),('neighbor',neighbor)):
            result.append(dict(name=mode+'-'+suffix,jobs=deepcopy(inputs),coordinate_layout='coincident',
                dt_s=1/240,diagnostics=True,rheology_solver=mode,solver_iterations=1000,
                integration_scheme='pic',collider_basis='pic8'))
    return result

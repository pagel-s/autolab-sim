"""Replaceable numerical process behind physically loaded native instrument jobs.

These are explicitly authored constitutive parameters, not fitted material data.
Both providers are event-level numerical instruments, not deformable contacts.
"""


def parameters(provider,force_N):
    if provider=='linear':
        return dict(young_Pa=2e9,area_m2=.035*.03,length_m=.04,area_taper=0.,force_N=force_N)
    if provider=='hyperelastic':
        return dict(shear_Pa=4e5,area_m2=.035*.03,length_m=.04,force_N=force_N)
    raise ValueError('Unknown process provider')


def solve(provider,specimens):
    if provider=='linear':
        from .elastic_process import solve_specimens
        return solve_specimens(specimens)
    if provider=='hyperelastic':
        from .hyperelastic_process import solve_coupons
        return solve_coupons(specimens)
    raise ValueError('Unknown process provider')


def within_domain(result):
    return result.get('within_declared_domain',result.get('within_declared_small_strain_domain')) is True

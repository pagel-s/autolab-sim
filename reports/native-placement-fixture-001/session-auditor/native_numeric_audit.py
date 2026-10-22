"""Independent SI constitutive checks for the authored native coupon providers.

Linear closed form and neo-Hookean Newton iteration are independent of the Warp
FEM/bisection implementations. These checks do not establish empirical fidelity.
"""
import math


def result_matches(provider,force,result,*,require_valid_domain=True):
    if type(force)not in(int,float) or not math.isfinite(force) or force>=0:return False
    area=.035*.03;length=.04
    if provider=='linear':
        expected=.5*force**2*length/(2e9*area)
        domain=abs(force/(2e9*area))<=.01
        flag=result.get('within_declared_small_strain_domain')
    elif provider=='hyperelastic':
        mu=4e5;scale=mu*area
        if not -3.5*scale<=force<0:return False
        stretch=1.
        for _ in range(40):
            residual=stretch-stretch**-2-force/scale
            stretch=max(.5,min(1.5,stretch-residual/(1+2*stretch**-3)))
        value=result.get('stretch')
        if type(value)not in(int,float) or not math.isfinite(value) or abs(value-stretch)>1e-9:return False
        expected=.5*mu*area*length*(stretch**2+2/stretch-3)
        domain=.5<=stretch<=1.5;flag=result.get('within_declared_domain')
    else:return False
    actual=result.get('elastic_strain_energy_J')
    return (type(actual)in(int,float) and math.isfinite(actual) and expected>0
            and abs(actual/expected-1)<=5e-5 and flag is domain
            and (domain or not require_valid_domain))

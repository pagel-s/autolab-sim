"""Warp finite-deformation uniaxial incompressible neo-Hookean coupon provider.

Homogeneous, quasistatic, traction-free lateral faces; stretch 0.5..1.5. This is
a reduced constitutive solve, NOT a 3-D contact/deformation or fracture solver.
No dissipation, viscoelasticity, buckling, porous-structure or discovery claim.
Reference: A. F. Bower, Applied Mechanics of Solids, section 3.5:
https://solidmechanics.org/Text/Chapter3_5/Chapter3_5.php
"""
import math
import warp as wp


@wp.kernel
def _uniaxial(mu:wp.array(dtype=wp.float64),area:wp.array(dtype=wp.float64),
              length:wp.array(dtype=wp.float64),force:wp.array(dtype=wp.float64),
              stretch:wp.array(dtype=wp.float64),energy:wp.array(dtype=wp.float64)):
    i=wp.tid()
    lo=wp.float64(.5);hi=wp.float64(1.5)
    for iteration in range(80):
        x=(lo+hi)*wp.float64(.5)
        e=x-wp.float64(1.)
        # Stable equivalent of mu * A0 * (lambda - lambda**-2).
        reaction=mu[i]*area[i]*e*(x*x+x+wp.float64(1.))/(x*x)
        if reaction<force[i]:lo=x
        else:hi=x
    x=(lo+hi)*wp.float64(.5)
    e=x-wp.float64(1.)
    stretch[i]=x
    # Stable equivalent of mu/2 * (lambda**2 + 2/lambda - 3).
    energy[i]=wp.float64(.5)*mu[i]*area[i]*length[i]*e*e*(x+wp.float64(2.))/x


def solve_coupons(specimens, *, device='cuda:0'):
    """Solve independent force-controlled coupons; reject out-of-domain loads."""
    if not specimens:raise ValueError('At least one coupon required')
    keys=('shear_Pa','area_m2','length_m','force_N')
    for s in specimens:
        if any(type(s.get(k))not in(int,float) or not math.isfinite(s[k]) for k in keys):
            raise ValueError('Finite SI parameters required')
        if min(s['shear_Pa'],s['area_m2'],s['length_m'])<=0:
            raise ValueError('Positive modulus, reference area and length required')
        scale=s['shear_Pa']*s['area_m2']
        if not math.isfinite(scale) or scale<=0 or not -3.5*scale<=s['force_N']<=(1.5-1/1.5**2)*scale:
            raise ValueError('Force outside declared stretch domain 0.5..1.5')
    inputs=[wp.array([s[k] for s in specimens],dtype=wp.float64,device=device) for k in keys]
    outputs=[wp.zeros(len(specimens),dtype=wp.float64,device=device) for _ in range(2)]
    wp.launch(_uniaxial,dim=len(specimens),inputs=inputs,outputs=outputs,device=device)
    wp.synchronize_device(device)
    stretches,energies=[v.numpy().tolist() for v in outputs]
    results=[]
    for s,x,energy in zip(specimens,stretches,energies):
        e=x-1.;reaction=s['shear_Pa']*s['area_m2']*e*(x*x+x+1)/(x*x)
        if not all(math.isfinite(v) for v in (x,energy,reaction)) or energy<0:
            raise RuntimeError('Nonfinite or negative constitutive result')
        results.append(dict(stretch=x,engineering_strain=e,displacement_m=e*s['length_m'],
            lateral_stretch=1/math.sqrt(x),elastic_strain_energy_J=energy,reaction_force_N=reaction,
            within_declared_domain=.5<=x<=1.5,provider='warp_incompressible_neohookean_uniaxial_v1',
            device=device,validity=__doc__))
    return results

"""GPU axial elastic specimen model with linear 1-D finite elements.

Quasistatic, small-strain, positive linearly tapered area; no fracture, buckling,
plasticity, lateral contact, or BEAR energy-absorption prediction. Each element's
constant strain follows equilibrium with an applied axial force. Independent
analytical compliance is used only by qualification, never as its own output.
"""
import math
import warp as wp


@wp.kernel
def _solve(young:wp.array(dtype=wp.float64),area:wp.array(dtype=wp.float64),
           length:wp.array(dtype=wp.float64),taper:wp.array(dtype=wp.float64),
           force:wp.array(dtype=wp.float64),elements:int,
           displacement:wp.array(dtype=wp.float64),energy:wp.array(dtype=wp.float64),
           max_strain:wp.array(dtype=wp.float64)):
    i=wp.tid()
    dx=length[i]/wp.float64(elements)
    u=wp.float64(0.0); work=wp.float64(0.0); peak=wp.float64(0.0)
    for j in range(elements):
        a=area[i]*(wp.float64(1.0)+taper[i]*(wp.float64(j)+wp.float64(0.5))/wp.float64(elements))
        strain=force[i]/(young[i]*a)
        u=u+strain*dx
        work=work+wp.float64(0.5)*young[i]*strain*strain*a*dx
        peak=wp.max(peak,wp.abs(strain))
    displacement[i]=u; energy[i]=work; max_strain[i]=peak


def solve_specimens(specimens, *, elements=64, device='cuda:0'):
    if type(elements)is not int or not 2<=elements<=65536:
        raise ValueError('elements must be 2..65536')
    if not specimens:raise ValueError('At least one specimen required')
    keys=('young_Pa','area_m2','length_m','area_taper','force_N')
    for s in specimens:
        if any(type(s.get(k))not in(int,float) or not math.isfinite(s[k]) for k in keys):
            raise ValueError('Finite SI parameters required')
        if min(s['young_Pa'],s['area_m2'],s['length_m'])<=0 or s['area_taper']<=-1:
            raise ValueError('Positive modulus, length and area everywhere required')
    inputs=[wp.array([s[k] for s in specimens],dtype=wp.float64,device=device) for k in keys]
    outputs=[wp.zeros(len(specimens),dtype=wp.float64,device=device) for _ in range(3)]
    wp.launch(_solve,dim=len(specimens),inputs=[*inputs,elements],outputs=outputs,device=device)
    wp.synchronize_device(device)
    u,energy,strain=[v.numpy().tolist() for v in outputs]
    return [dict(displacement_m=u[i],elastic_strain_energy_J=energy[i],max_axial_strain=strain[i],
                 within_declared_small_strain_domain=strain[i]<=.01,
                 elements=elements,device=device,provider='warp_linear_axial_fem_v1',
                 validity='Quasistatic axial elastic model only; no failure or dissipated-energy prediction')
            for i in range(len(specimens))]

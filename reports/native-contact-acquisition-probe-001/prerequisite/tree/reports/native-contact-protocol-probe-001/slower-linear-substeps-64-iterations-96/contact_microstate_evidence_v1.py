"""Independent CPU accounting from retained every-substep Newton state arrays.

The residual includes unmeasured algorithmic/damping effects and contact-history
changes. It is deliberately not labelled measured physical dissipation.
"""
import numpy as np

from .spatial_fem import lame_parameters


def elastic_series(rest, positions, tetrahedra, young_pa, poisson, *, chunk_size=128):
    rest=np.asarray(rest,dtype=float);positions=np.asarray(positions,dtype=float)
    tets=np.asarray(tetrahedra,dtype=int)
    if (rest.ndim!=2 or rest.shape[1]!=3 or positions.ndim!=3 or positions.shape[1:]!=rest.shape
            or not np.isfinite(rest).all() or not np.isfinite(positions).all()
            or tets.ndim!=2 or tets.shape[1]!=4 or np.any(tets<0) or np.any(tets>=len(rest))
            or type(chunk_size)is not int or chunk_size<1):
        raise ValueError('Finite substep nodal states and valid tetrahedra required')
    r=rest[tets];dm=np.swapaxes(r[:,1:]-r[:,:1],1,2)
    det=np.linalg.det(dm)
    if np.any(np.abs(det)<1e-15):raise ValueError('Nondegenerate rest tetrahedra required')
    inverse=np.linalg.inv(dm);volumes=np.abs(det)/6
    mu,lam=lame_parameters(young_pa,poisson);lam_nh=lam+mu;alpha=1+mu/lam_nh
    energies=[];minimum=[];maximum=[]
    for start in range(0,len(positions),chunk_size):
        p=positions[start:start+chunk_size,tets]
        ds=np.swapaxes(p[:,:,1:]-p[:,:,:1],2,3)
        f=ds@inverse[None,:,:,:];j=np.linalg.det(f)
        density=.5*(mu*(np.sum(f*f,axis=(2,3))-3)+lam_nh*((j-alpha)**2-(1-alpha)**2))
        energies.extend(np.sum(volumes[None,:]*density,axis=1).tolist())
        minimum.extend(np.min(j,axis=1).tolist());maximum.extend(np.max(j,axis=1).tolist())
    return np.asarray(energies),np.asarray(minimum),np.asarray(maximum)


def account_world(*,rest,positions,velocities,tetrahedra,masses,young_pa,poisson,
                  upper_positions,upper_forces,recorded_work,initial_upper_z,
                  contact_potential,maximum_depth,contact_count,unsupported_count,
                  penalty_min,penalty_max,dt_s):
    q=np.asarray(positions,dtype=float);v=np.asarray(velocities,dtype=float)
    mass=np.asarray(masses,dtype=float);upper=np.asarray(upper_positions,dtype=float)
    force=np.asarray(upper_forces,dtype=float);saved=np.asarray(recorded_work,dtype=float)
    contact=np.asarray(contact_potential,dtype=float);depth=np.asarray(maximum_depth,dtype=float)
    count=np.asarray(contact_count);unsupported=np.asarray(unsupported_count)
    pmin=np.asarray(penalty_min,dtype=float);pmax=np.asarray(penalty_max,dtype=float)
    n=len(q)
    if (n<1 or v.shape!=q.shape or mass.shape!=(q.shape[1],) or upper.shape!=(n,3)
            or force.shape!=(n,3) or any(a.shape!=(n,) for a in (saved,contact,depth,count,unsupported,pmin,pmax))
            or not all(np.isfinite(a).all() for a in (q,v,mass,upper,force,saved,contact,depth,pmin,pmax,count,unsupported))
            or count.dtype.kind not in 'iu' or unsupported.dtype.kind not in 'iu'
            or np.any(mass<=0) or np.any(contact<0) or np.any(depth<0)
            or np.any(count<0) or np.any(unsupported<0) or np.any(unsupported>count)
            or not np.isfinite(dt_s) or dt_s<=0 or not np.isfinite(initial_upper_z)):
        raise ValueError('Finite shape-consistent substep state and accounting arrays required')
    energy,jmin,jmax=elastic_series(rest,q,tetrahedra,young_pa,poisson)
    kinetic=.5*np.sum(mass[None,:]*np.sum(v*v,axis=2),axis=1)
    previous_z=np.concatenate(([initial_upper_z],upper[:-1,2]))
    previous_f=np.concatenate(([0.],force[:-1,2]))
    increments=.5*(previous_f+force[:,2])*(previous_z-upper[:,2])
    work=np.cumsum(increments)
    # Initial specimen velocity is zero and rest geometry is undeformed. The
    # nominal initial contact potential is zero (verified separately by the
    # actual initial geometry); no later contact or preload work is subtracted.
    residual=work-energy-kinetic-contact
    scale=max(1e-9,float(np.max(np.abs(work))))
    work_match=bool(np.allclose(saved,work,rtol=2e-5,atol=2e-8))
    finite=bool(all(np.isfinite(x).all() for x in (energy,kinetic,work,residual,jmin,jmax)))
    summaries=dict(all_states_finite=finite,all_substep_work_matches=work_match,
                   maximum_work_reconstruction_error_J=float(np.max(np.abs(saved-work))),
                   work_reconstruction_relative_max=float(np.max(np.abs(saved-work))/scale),
                   unsupported_nonvertex_contact_records=int(np.sum(unsupported)),
                   maximum_kinetic_energy_J=float(np.max(kinetic)),
                   maximum_contact_penalty_potential_J=float(np.max(contact)),
                   maximum_penetration_m=float(np.max(depth)),
                   final_external_work_J=float(work[-1]),final_elastic_energy_J=float(energy[-1]),
                   final_kinetic_energy_J=float(kinetic[-1]),final_contact_penalty_potential_J=float(contact[-1]),
                   final_unexplained_energy_residual_J=float(residual[-1]),
                   residual_interpretation='unaccounted work minus elastic, kinetic and instantaneous contact-law potential; not measured physical dissipation',
                   contact_potential_interpretation='poststep harvested instantaneous 0.5*k*penetration^2; adaptive penalty/contact history may change',
                   material_empirically_validated=False)
    return dict(time_s=((np.arange(n)+1)*dt_s).tolist(),elastic_energy_J=energy.tolist(),
                kinetic_energy_J=kinetic.tolist(),independent_external_work_J=work.tolist(),
                contact_penalty_potential_J=contact.tolist(),unexplained_energy_residual_J=residual.tolist(),
                min_volume_ratio=jmin.tolist(),max_volume_ratio=jmax.tolist(),
                upper_reaction_N=force.tolist(),upper_platen_center_m=upper.tolist(),
                contact_count=count.tolist(),unsupported_contact_count=unsupported.tolist(),
                maximum_penetration_m=depth.tolist(),penalty_min_N_per_m=pmin.tolist(),
                penalty_max_N_per_m=pmax.tolist(),summary=summaries)

"""CPU reconstruction of the pinned flat-platen vertex contact sensor law.

This independently implements the declared penalty/damping/regularized Coulomb
arithmetic from retained per-contact inputs. It does not calibrate a real load
cell or validate an empirical constitutive model. Rotating/barycentric contacts
are refused instead of silently applying this bounded formula to them.
"""
import numpy as np


def vertex_contact_forces(*,particle_q,particle_prev,body_q,body_prev,indices,barycentric,
                          shape,body_pos,body_vel,normal,penalty,kd,mu,counts,
                          particle_radius,shape_body,shape_margin,dt_s,friction_epsilon,body_com=None):
    q=np.asarray(particle_q);oldq=np.asarray(particle_prev);bq=np.asarray(body_q);oldb=np.asarray(body_prev)
    ind=np.asarray(indices);bary=np.asarray(barycentric);sh=np.asarray(shape);local=np.asarray(body_pos);bv=np.asarray(body_vel)
    n=np.asarray(normal);ke=np.asarray(penalty);damping=np.asarray(kd);friction=np.asarray(mu);counts=np.asarray(counts)
    radius=np.asarray(particle_radius);sb=np.asarray(shape_body);margin=np.asarray(shape_margin)
    com=np.zeros((bq.shape[1],3)) if body_com is None else np.asarray(body_com)
    steps=len(q);capacity=sh.shape[1] if sh.ndim==2 else 0
    if (q.ndim!=3 or q.shape[-1]!=3 or oldq.shape!=q.shape or bq.ndim!=3 or bq.shape[-1]!=7 or oldb.shape!=bq.shape
            or bq.shape[0]!=steps or sh.shape!=(steps,capacity) or capacity<1 or ind.shape!=(steps,capacity,3)
            or any(a.shape!=(steps,capacity,3) for a in (bary,local,bv,n))
            or any(a.shape!=(steps,capacity) for a in (ke,damping,friction)) or counts.shape!=(steps,)
            or radius.shape!=(q.shape[1],) or sb.ndim!=1 or margin.shape!=sb.shape or com.shape!=(bq.shape[1],3)
            or any(a.dtype.kind not in 'iu' for a in (ind,sh,counts,sb))
            or np.any(counts<0) or np.any(counts>capacity)
            or not np.isfinite(dt_s) or dt_s<=0 or not np.isfinite(friction_epsilon) or friction_epsilon<=0
            or not all(np.isfinite(a).all() for a in (q,oldq,bq,oldb,bary,local,bv,n,ke,damping,friction,radius,margin,com))):
        raise ValueError('Finite, bounded and shape-consistent retained contact inputs required')
    if not np.all(bq[:,:,3:]==[0.,0.,0.,1.]) or not np.all(oldb[:,:,3:]==[0.,0.,0.,1.]):
        raise ValueError('This independent contact sensor is bounded to nonrotating flat platens')
    active=np.arange(capacity)[None,:]<counts[:,None]
    if (np.any(ind[active,0]<0) or np.any(ind[active,0]>=q.shape[1]) or np.any(ind[active,1:]!=-1)
            or np.any(bary[active]!=[1.,0.,0.]) or np.any(sh[active]<0) or np.any(sh[active]>=len(sb))
            or np.any(ke[active]<0) or np.any(damping[active]<0) or np.any(friction[active]<0)
            or not np.allclose(np.linalg.norm(n[active],axis=1),1.,rtol=0.,atol=1e-6)):
        raise ValueError('Only complete vertex contacts with physical normal/material fields are supported')
    shape_safe=np.where(active,sh,0);bodies=sb[shape_safe]
    if np.any(bodies[active]<0) or np.any(bodies[active]>=bq.shape[1]):raise ValueError('Contact references unknown native body')
    vertex=np.where(active,ind[:,:,0],0);rows=np.arange(steps)[:,None]
    # Preserve the source float32 geometric arithmetic before an independent
    # float64 reduction. Small penetrations otherwise magnify cancellation in
    # a comparison against a 1e6 N/m per-vertex penalty.
    current=q[rows,vertex].astype(np.float32);previous=oldq[rows,vertex].astype(np.float32)
    point=(bq[rows,bodies,:3].astype(np.float32)+local.astype(np.float32)).astype(np.float32)
    previous_point=(oldb[rows,bodies,:3].astype(np.float32)+local.astype(np.float32)).astype(np.float32)
    normals=n.astype(np.float32)
    difference=(current-point).astype(np.float32)
    normal_distance=np.sum(normals*difference,axis=2,dtype=np.float32)
    depth=(-(normal_distance-radius[vertex].astype(np.float32)-margin[shape_safe].astype(np.float32))).astype(np.float32)
    engaged=active & (depth>0)
    relative=((current-previous)-((point-previous_point)/np.float32(dt_s)+bv.astype(np.float32))*np.float32(dt_s)).astype(np.float32)
    normal_motion=np.sum(normals*relative,axis=2,dtype=np.float32)
    normal_load=depth*ke.astype(np.float32)
    normal_force=normals*normal_load[:,:,None]
    damping_force=-normals*((damping.astype(np.float32)/np.float32(dt_s))*np.minimum(normal_motion,0.))[:,:,None]
    tangent=relative-normals*normal_motion[:,:,None]
    length=np.linalg.norm(tangent,axis=2);epsilon=np.float32(friction_epsilon)*np.float32(dt_s)
    regularization=np.zeros_like(length,dtype=np.float32)
    sliding=length>epsilon;sticking=(length>0)&~sliding
    regularization[sliding]=1./length[sliding]
    regularization[sticking]=(-length[sticking]/epsilon+2.)/epsilon
    friction_force=-tangent*(friction.astype(np.float32)*normal_load*regularization)[:,:,None]
    force=np.where(engaged[:,:,None],normal_force+damping_force+friction_force,0.)
    potential=np.where(engaged,.5*ke.astype(np.float32)*depth*depth,0.)
    body_forces=np.zeros((steps,bq.shape[1],3),dtype=float)
    body_torques=np.zeros_like(body_forces)
    torque=np.cross(local.astype(np.float32)-com[bodies].astype(np.float32),-force)
    for body in range(bq.shape[1]):
        body_forces[:,body]=-np.sum(np.where((active & (bodies==body))[:,:,None],force,0.),axis=1,dtype=float)
        body_torques[:,body]=np.sum(np.where((active & (bodies==body))[:,:,None],torque,0.),axis=1,dtype=float)
    return dict(body_force_N=body_forces,body_wrench_N_Nm=np.concatenate((body_forces,body_torques),axis=2),contact_force_on_particle_N=force,
                penalty_potential_J=potential.astype(float),penetration_m=np.where(engaged,depth,0.),active=active,
                scope='Independent bounded vertex/flat-platen sensor arithmetic; no empirical load-cell validation')

"""Batched instrument actuators/work acquisition; never prescribe specimen nodes."""
import warp as wp


@wp.func
def travel(t:float,initial:float,final:float):
    z=initial
    if t>.2 and t<.7:z=initial+(final-initial)*(t-.2)/.5
    elif t>=.7 and t<1.1:z=final
    elif t>=1.1 and t<1.6:z=final+(initial-final)*(t-1.1)/.5
    return z


@wp.kernel
def drive(clock:wp.array[int],dt:float,upper:wp.array[int],origins:wp.array[wp.vec3],initial:wp.array[float],final:wp.array[float],
          poses:wp.array[wp.transform],velocities:wp.array[wp.spatial_vector]):
    i=wp.tid();t=float(clock[0])*dt
    z=travel(t,initial[i],final[i]);next_z=travel(t+dt,initial[i],final[i])
    poses[upper[i]]=wp.transform(origins[i]+wp.vec3(0.,0.,z),wp.quat_identity())
    velocities[upper[i]]=wp.spatial_vector(wp.vec3(0.,0.,(next_z-z)/dt),wp.vec3(0.,0.,0.))


@wp.kernel
def work(upper:wp.array[int],poses:wp.array[wp.transform],forces:wp.array[wp.spatial_vector],history:wp.array2d[float]):
    i=wp.tid();f=forces[upper[i]][2];z=wp.transform_get_translation(poses[upper[i]])[2]
    history[i,2]=history[i,2]+.5*(history[i,0]+f)*(history[i,1]-z)
    history[i,0]=f;history[i,1]=z


@wp.kernel
def tick(clock:wp.array[int]):
    clock[0]=clock[0]+1

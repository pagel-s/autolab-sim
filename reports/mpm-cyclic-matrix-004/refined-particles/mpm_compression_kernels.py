"""Drive only rigid platens in a synthetic MPM compression/unloading cycle."""
import warp as wp


@wp.func
def height(t:float,h:float,strain:float):
    initial=h+.004;loaded=h*(1.-strain)
    if t<=.5:return initial
    if t<=1.5:return initial+(loaded-initial)*(t-.5)
    if t<=2.:return loaded
    if t<=3.:return loaded+(initial-loaded)*(t-2.)
    return initial


@wp.kernel
def drive(t:float,dt:float,upper:wp.array[int],origin:wp.array[wp.vec3],h:wp.array[float],strain:wp.array[float],poses:wp.array[wp.transform],velocities:wp.array[wp.spatial_vector]):
    i=wp.tid();z=height(t,h[i],strain[i]);next_z=height(t+dt,h[i],strain[i])
    poses[upper[i]]=wp.transform(origin[i]+wp.vec3(0.,0.,z+.005),wp.quat_identity())
    velocities[upper[i]]=wp.spatial_vector(wp.vec3(0.,0.,(next_z-z)/dt),wp.vec3(0.,0.,0.))


@wp.kernel
def integrate_material_frames(dt:float,gradient:wp.array[wp.mat33],previous:wp.array[wp.mat33],current:wp.array[wp.mat33]):
    i=wp.tid();current[i]=(wp.identity(n=3,dtype=float)+dt*gradient[i])@previous[i]

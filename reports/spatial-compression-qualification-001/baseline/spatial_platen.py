"""Prescribed instrument actuator only; specimen particles remain solver-owned."""
import warp as wp


@wp.kernel
def advance_clock(clock:wp.array[int]):
    clock[0]=clock[0]+1


@wp.func
def platen_z(t:float,initial:float,half_thickness:float,rest_height:float):
    # Settle, compress to 25% nominal strain, hold, unload, recover.
    final=half_thickness+rest_height*.75
    z=initial
    if t>.2 and t<.7:z=initial+(final-initial)*(t-.2)/.5
    elif t>=.7 and t<1.1:z=final
    elif t>=1.1 and t<1.6:z=final+(initial-final)*(t-1.1)/.5
    return z


@wp.kernel
def drive_platen(clock:wp.array[int],dt:float,index:int,initial:float,half_thickness:float,rest_height:float,
                  poses:wp.array[wp.transform],velocities:wp.array[wp.spatial_vector]):
    t=float(clock[0])*dt
    z=platen_z(t,initial,half_thickness,rest_height)
    zn=platen_z(t+dt,initial,half_thickness,rest_height)
    poses[index]=wp.transform(wp.vec3(0.,0.,z),wp.quat_identity())
    velocities[index]=wp.spatial_vector(wp.vec3(0.,0.,(zn-z)/dt),wp.vec3(0.,0.,0.))

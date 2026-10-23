"""Motion alternatives and read-only every-substep diagnostic acquisition."""
import warp as wp
from .spatial_process_kernels import travel as original_travel


@wp.func
def blend(x:float,smooth:int):
    s=wp.clamp(x,0.,1.)
    if smooth!=0:return s*s*s*(10.+s*(-15.+6.*s))
    return s


@wp.func
def travel(t:float,initial:float,seat:float,final:float,times:wp.array[float],smooth:int):
    tau=t-times[0]
    if tau<=0.:return initial
    start=initial
    if times[1]>0.:
        if tau<times[1]:return initial+(seat-initial)*blend(tau/times[1],smooth)
        tau=tau-times[1]
        if tau<times[2]:return seat
        tau=tau-times[2]
        start=seat
    if tau<times[3]:return start+(final-start)*blend(tau/times[3],smooth)
    tau=tau-times[3]
    if tau<times[4]:return final
    tau=tau-times[4]
    if tau<times[5]:return final+(initial-final)*blend(tau/times[5],smooth)
    return initial


@wp.kernel
def drive(clock:wp.array[int],dt:float,upper:wp.array[int],origins:wp.array[wp.vec3],initial:wp.array[float],seat:wp.array[float],final:wp.array[float],
          times:wp.array[float],smooth:int,poses:wp.array[wp.transform],velocities:wp.array[wp.spatial_vector]):
    i=wp.tid();t=float(clock[0])*dt
    z=travel(t,initial[i],seat[i],final[i],times,smooth)
    next_z=travel(t+dt,initial[i],seat[i],final[i],times,smooth)
    # The baseline uses the exact prior Warp motion function and arithmetic;
    # re-expressing its clock subtraction can change first-contact roundoff.
    if smooth==2:
        z=original_travel(t,initial[i],final[i])
        next_z=original_travel(t+dt,initial[i],final[i])
    poses[upper[i]]=wp.transform(origins[i]+wp.vec3(0.,0.,z),wp.quat_identity())
    velocities[upper[i]]=wp.spatial_vector(wp.vec3(0.,0.,(next_z-z)/dt),wp.vec3(0.,0.,0.))


@wp.kernel
def record_nodes(clock:wp.array[int],q:wp.array[wp.vec3],qd:wp.array[wp.vec3],
                 node_q:wp.array2d[wp.vec3],node_qd:wp.array2d[wp.vec3]):
    node=wp.tid();row=clock[0]
    node_q[row,node]=q[node];node_qd[row,node]=qd[node]


@wp.kernel
def record_bodies(clock:wp.array[int],q:wp.array[wp.transform],qd:wp.array[wp.spatial_vector],forces:wp.array[wp.spatial_vector],
                  body_q:wp.array2d[wp.transform],body_qd:wp.array2d[wp.spatial_vector],body_f:wp.array2d[wp.spatial_vector]):
    body=wp.tid();row=clock[0]
    body_q[row,body]=q[body];body_qd[row,body]=qd[body];body_f[row,body]=forces[body]


@wp.kernel
def record_work(clock:wp.array[int],history:wp.array2d[float],values:wp.array2d[float]):
    world=wp.tid();values[clock[0],world]=history[world,2]


@wp.kernel
def record_contacts(clock:wp.array[int],count:wp.array[int],indices:wp.array[wp.vec3i],bary:wp.array[wp.vec3],
                    shape:wp.array[int],body_pos:wp.array[wp.vec3],normal:wp.array[wp.vec3],
                    q:wp.array[wp.vec3],radius:wp.array[float],body_q:wp.array[wp.transform],
                    shape_margin:wp.array[float],shape_body:wp.array[int],body_world:wp.array[int],penalty:wp.array[float],
                    potential:wp.array2d[float],maximum_depth:wp.array2d[float],contact_count:wp.array2d[int],
                    unsupported_count:wp.array2d[int],penalty_min:wp.array2d[float],penalty_max:wp.array2d[float]):
    c=wp.tid()
    if c>=count[0]:return
    sh=shape[c]
    if sh<0 or sh>=shape_body.shape[0]:return
    body=shape_body[sh]
    if body<0 or body>=body_q.shape[0]:return
    world=body_world[body]
    if world<0 or world>=potential.shape[1]:return
    row=clock[0];corners=indices[c]
    if corners[0]<0:return
    wp.atomic_add(contact_count,row,world,1)
    if corners[1]>=0:
        wp.atomic_add(unsupported_count,row,world,1)
        return
    particle=corners[0]
    point=wp.transform_point(body_q[body],body_pos[c])
    depth=wp.max(-wp.dot(normal[c],q[particle]-point)+radius[particle]+shape_margin[sh],0.)
    k=penalty[c]
    wp.atomic_add(potential,row,world,.5*k*depth*depth)
    wp.atomic_max(maximum_depth,row,world,depth)
    wp.atomic_min(penalty_min,row,world,k)
    wp.atomic_max(penalty_max,row,world,k)

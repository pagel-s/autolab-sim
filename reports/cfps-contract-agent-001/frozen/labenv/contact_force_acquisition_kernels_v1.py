"""Read-only per-contact evidence for three force-acquisition paths."""
import warp as wp


@wp.kernel
def record_notify(clock:wp.array[int],before_pose:wp.array[wp.transform],after_pose:wp.array[wp.transform],
                  before_velocity:wp.array[wp.spatial_vector],after_velocity:wp.array[wp.spatial_vector],
                  before_pose_rows:wp.array2d[wp.transform],after_pose_rows:wp.array2d[wp.transform],
                  before_velocity_rows:wp.array2d[wp.spatial_vector],after_velocity_rows:wp.array2d[wp.spatial_vector]):
    body=wp.tid();row=clock[0]
    before_pose_rows[row,body]=before_pose[body];after_pose_rows[row,body]=after_pose[body]
    before_velocity_rows[row,body]=before_velocity[body];after_velocity_rows[row,body]=after_velocity[body]


@wp.kernel
def record_channels(clock:wp.array[int],previous_body:wp.array[wp.transform],legacy:wp.array[wp.spatial_vector],corrected:wp.array[wp.spatial_vector],
                    previous_rows:wp.array2d[wp.transform],legacy_rows:wp.array2d[wp.spatial_vector],corrected_rows:wp.array2d[wp.spatial_vector]):
    body=wp.tid();row=clock[0]
    previous_rows[row,body]=previous_body[body];legacy_rows[row,body]=legacy[body];corrected_rows[row,body]=corrected[body]


@wp.kernel
def record_contacts(clock:wp.array[int],count:wp.array[int],indices:wp.array[wp.vec3i],bary:wp.array[wp.vec3],shape:wp.array[int],
                    body_pos:wp.array[wp.vec3],body_vel:wp.array[wp.vec3],normal:wp.array[wp.vec3],
                    penalty:wp.array[float],kd:wp.array[float],mu:wp.array[float],
                    counts:wp.array[int],index_rows:wp.array2d[wp.vec3i],bary_rows:wp.array2d[wp.vec3],shape_rows:wp.array2d[int],
                    pos_rows:wp.array2d[wp.vec3],vel_rows:wp.array2d[wp.vec3],normal_rows:wp.array2d[wp.vec3],
                    penalty_rows:wp.array2d[float],kd_rows:wp.array2d[float],mu_rows:wp.array2d[float]):
    contact=wp.tid();row=clock[0]
    if contact==0:counts[row]=count[0]
    if contact>=count[0] or contact>=shape_rows.shape[1]:return
    index_rows[row,contact]=indices[contact];bary_rows[row,contact]=bary[contact];shape_rows[row,contact]=shape[contact]
    pos_rows[row,contact]=body_pos[contact];vel_rows[row,contact]=body_vel[contact];normal_rows[row,contact]=normal[contact]
    penalty_rows[row,contact]=penalty[contact];kd_rows[row,contact]=kd[contact];mu_rows[row,contact]=mu[contact]

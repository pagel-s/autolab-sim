"""Independent CPU assessment of retained flat-platen contact acquisitions.

This module never imports the producer's contact reconstruction or accounting.
It expands the pinned Newton penalty/damping/regularized Coulomb law from actual
per-contact records, preserving float32 geometric arithmetic before float64
reductions. It is bounded to vertex contacts and nonrotating flat platens. No
empirical load-cell or constitutive calibration follows from this comparison.
"""
import numpy as np

from .contact_protocol_assessment_v1 import require, close_array, ARRAY_FIELDS


EXTRA_FIELDS = {
    'history_body_q_prev', 'legacy_body_f', 'corrected_private_body_f',
    'before_notify_body_history', 'after_notify_body_history',
    'before_notify_body_qd', 'after_notify_body_qd', 'body_flags',
    'legacy_work_J', 'corrected_private_work_J', 'contact_record_count',
    'contact_indices', 'contact_barycentric', 'contact_shape', 'contact_body_pos',
    'contact_body_vel', 'contact_normal', 'contact_penalty_N_m',
    'contact_kd_N_s_m', 'contact_mu', 'body_com_m', 'friction_epsilon'}
ALL_FIELDS = ARRAY_FIELDS | EXTRA_FIELDS
TOLERANCES = dict(public_corrected_wrench_rtol=1e-5, public_corrected_wrench_atol=2e-5,
    independent_force_rtol=2e-4, independent_force_atol_N=.002,
    independent_torque_rtol=2e-4, independent_torque_atol_Nm=2e-6,
    independent_work_rtol=1e-3, independent_work_atol_J=1e-6,
    public_corrected_work_rtol=1e-5, public_corrected_work_atol_J=2e-8)
PRODUCER_CHECKS = (
    'nodal_previous_history_verified_from_actual_BDF1',
    'public_snapshot_matches_actual_post_notify_history',
    'public_and_corrected_private_wrenches_match',
    'independent_corrected_force_matches_public',
    'independent_corrected_torque_matches_public',
    'independent_legacy_force_matches_private',
    'independent_public_work_matches',
    'public_and_corrected_private_work_match')


def _force_chunk(a, start, end, dt_s, previous_bodies):
    """Vectorized per-contact arithmetic; no producer helpers or GPU calls."""
    count = a['contact_record_count'][start:end]
    capacity = a['contact_shape'].shape[1]
    valid = np.arange(capacity)[None, :] < count[:, None]
    ids = a['contact_indices'][start:end]
    shapes = a['contact_shape'][start:end]
    vertices = np.where(valid, ids[:, :, 0], 0)
    shapes = np.where(valid, shapes, 0)
    bodies = a['shape_body'][shapes]
    row = np.arange(end-start)[:, None]
    q = a['node_q_m'][start:end]
    prior_q = np.concatenate((a['initial_node_q_m'][None] if start == 0
        else a['node_q_m'][start-1:start], a['node_q_m'][start:end-1]), axis=0)
    now = q[row, vertices].astype(np.float32)
    previous = prior_q[row, vertices].astype(np.float32)
    local = a['contact_body_pos'][start:end].astype(np.float32)
    point = (a['body_q'][start:end][row, bodies, :3].astype(np.float32) + local).astype(np.float32)
    old_point = (previous_bodies[row, bodies, :3].astype(np.float32) + local).astype(np.float32)
    normals = a['contact_normal'][start:end].astype(np.float32)
    distance = np.sum(normals*(now-point), axis=2, dtype=np.float32)
    depth = (-(distance-a['particle_radius_m'][vertices].astype(np.float32)
        - a['shape_margin_m'][shapes].astype(np.float32))).astype(np.float32)
    engaged = valid & (depth > 0)
    relative = ((now-previous)-((point-old_point)/np.float32(dt_s)
        + a['contact_body_vel'][start:end].astype(np.float32))*np.float32(dt_s)).astype(np.float32)
    normal_shift = np.sum(normals*relative, axis=2, dtype=np.float32)
    load = depth*a['contact_penalty_N_m'][start:end].astype(np.float32)
    normal_force = normals*load[:, :, None]
    compression = np.minimum(normal_shift, np.float32(0.))
    damped = normal_force - normals*((a['contact_kd_N_s_m'][start:end].astype(np.float32)
        / np.float32(dt_s))*compression)[:, :, None]
    tangential_shift = relative - normals*normal_shift[:, :, None]
    magnitude = np.sqrt(np.sum(tangential_shift*tangential_shift, axis=2, dtype=np.float32))
    epsilon = np.float32(a['friction_epsilon'])*np.float32(dt_s)
    scale = np.zeros_like(magnitude)
    slip = magnitude > epsilon
    stick = (magnitude > 0) & ~slip
    scale[slip] = 1./magnitude[slip]
    scale[stick] = (2.-magnitude[stick]/epsilon)/epsilon
    particle_force = np.where(engaged[:, :, None], damped-tangential_shift*(
        a['contact_mu'][start:end].astype(np.float32)*load*scale)[:, :, None], np.float32(0.))
    torque = np.cross(local-a['body_com_m'][bodies].astype(np.float32), -particle_force)
    wrench = np.zeros((end-start, a['body_q'].shape[1], 6), dtype=float)
    for body in range(wrench.shape[1]):
        mask = valid & (bodies == body)
        wrench[:, body, :3] = -np.sum(np.where(mask[:, :, None], particle_force, 0.), axis=1, dtype=float)
        wrench[:, body, 3:] = np.sum(np.where(mask[:, :, None], torque, 0.), axis=1, dtype=float)
    potential = np.where(engaged, .5*a['contact_penalty_N_m'][start:end].astype(np.float32)*depth*depth, 0.)
    return wrench, potential, np.where(engaged, depth, 0.), valid, bodies, engaged


def reconstruct_contact_channels(a, dt_s, *, chunk_rows=96, expected_capacity=512, platen_half_extents=None):
    """Validate per-contact identities/history and return independent comparisons.

    Malformed or cross-world evidence raises. A faithfully retained sensor
    disagreement is an explicit false comparison, rather than a forged success
    or a claim that the raw artifact itself was absent.
    """
    require(set(a) == ALL_FIELDS, 'All-and-only corrected acquisition NPZ fields required')
    n, particles, _ = a['node_q_m'].shape
    bodies = a['body_q'].shape[1]; worlds = len(a['upper_ids'])
    capacity = expected_capacity
    half_extents=np.full((worlds,2),.08)if platen_half_extents is None else np.asarray(platen_half_extents,dtype=float)
    require(half_extents.shape==(worlds,2)and np.isfinite(half_extents).all()and np.all(half_extents>0),
            'Finite actual platen half-extents required')
    require(type(chunk_rows) is int and chunk_rows > 0 and np.isfinite(dt_s) and dt_s > 0,
            'Positive bounded CPU chunk and timestep required')
    shapes = dict(history_body_q_prev=(n,bodies,7), before_notify_body_history=(n,bodies,7),
        after_notify_body_history=(n,bodies,7), before_notify_body_qd=(n,bodies,6),
        after_notify_body_qd=(n,bodies,6), legacy_body_f=(n,bodies,6),
        corrected_private_body_f=(n,bodies,6), legacy_work_J=(n,worlds),
        corrected_private_work_J=(n,worlds), contact_record_count=(n,),
        contact_indices=(n,capacity,3), contact_shape=(n,capacity),
        body_flags=(bodies,), body_com_m=(bodies,3), friction_epsilon=())
    shapes.update({k:(n,capacity,3) for k in ('contact_barycentric','contact_body_pos','contact_body_vel','contact_normal')})
    shapes.update({k:(n,capacity) for k in ('contact_penalty_N_m','contact_kd_N_s_m','contact_mu')})
    for key, shape in shapes.items():
        value=np.asarray(a[key])
        require(value.shape == shape and value.dtype.kind in 'iuf' and np.isfinite(value).all(),
                'Malformed/nonfinite corrected contact input:'+key)
    for key in ('contact_record_count','contact_indices','contact_shape','body_flags'):
        require(a[key].dtype.kind in 'iu', 'Actual integer contact identity/count required:'+key)
    require(np.all(a['body_flags']==2), 'Only actually kinematic platen bodies supported')
    close_array(a['body_com_m'],np.zeros((bodies,3)), 'Declared platen body COM changed',rtol=0,atol=0)
    require(float(a['friction_epsilon']) > 0, 'Positive actual friction regularization required')
    require(np.all((a['contact_record_count']>=0)&(a['contact_record_count']<=capacity)),
            'Actual active contact count exceeds complete retained capacity')
    for key in ('history_body_q_prev','before_notify_body_history','after_notify_body_history'):
        close_array(a[key][:,:,3:],np.broadcast_to([0.,0.,0.,1.],(n,bodies,4)),
            'Rotating platen history outside independent contact-law domain',rtol=0,atol=0)
    corrected=np.empty((n,bodies,6));legacy=np.empty_like(corrected)
    potential=np.zeros((n,worlds));maxdepth=np.zeros_like(potential)
    contact_counts=np.zeros((n,worlds),dtype=np.int64)
    penalty_min=np.zeros_like(potential);penalty_max=np.zeros_like(potential)
    engaged_counts=np.zeros(worlds,dtype=np.int64)
    bdf1=True
    for start in range(0,n,chunk_rows):
        end=min(start+chunk_rows,n);rows=np.arange(end-start)[:,None]
        active=np.arange(capacity)[None,:]<a['contact_record_count'][start:end,None]
        indices=a['contact_indices'][start:end];shape=a['contact_shape'][start:end]
        require(np.all((indices[:,:,0][active]>=0)&(indices[:,:,0][active]<particles))
            and np.all(indices[:,:,1:][active]==-1)
            and np.all(a['contact_barycentric'][start:end][active]==[1.,0.,0.]),
            'Complete vertex-only contact indices/barycentric identity required')
        require(np.all((shape[active]>=0)&(shape[active]<len(a['shape_body']))),
                'Active contact references unknown actual shape')
        safe_shape=np.where(active,shape,0);body=a['shape_body'][safe_shape]
        vertex=np.where(active,indices[:,:,0],0)
        require(np.all((body[active]>=0)&(body[active]<bodies)) and
            np.all(a['particle_world'][vertex][active]==a['body_world'][body][active]),
            'Active particle and platen contact cross native world boundaries')
        normals=a['contact_normal'][start:end]
        expected_normal=np.zeros_like(normals);expected_normal[:,:,2]=np.where(body%2==0,1.,-1.)
        close_array(normals[active],expected_normal[active], 'Contact does not address declared facing flat platen',rtol=0,atol=1e-6)
        local=a['contact_body_pos'][start:end]
        close_array(local[:,:,2][active],np.where(body[active]%2==0,.003,-.003),
            'Actual contact point is not on the declared platen surface',rtol=0,atol=1e-7)
        require(np.all(np.abs(local[:,:,:2][active])<=half_extents[a['body_world'][body]][active]+1e-7),
                'Contact point outside the actual declared platen')
        for key,value,tol in [('contact_penalty_N_m',1e6,.1),('contact_kd_N_s_m',.001,1e-9),('contact_mu',.05,1e-8)]:
            close_array(a[key][start:end][active],np.full(np.count_nonzero(active),value),
                'Actual per-contact material changed:'+key,rtol=0,atol=tol)
        # A dynamic contact with the same shape/vertex pair must not be doubled.
        for r in range(end-start):
            pairs=np.stack((vertex[r,active[r]],safe_shape[r,active[r]]),axis=1)
            require(len(np.unique(pairs,axis=0))==len(pairs), 'Duplicate active shape/vertex contact')
        corrected[start:end],pots,depths,valid,bodyids,engaged=_force_chunk(a,start,end,dt_s,a['history_body_q_prev'][start:end])
        legacy[start:end],_,_,_,_,_=_force_chunk(a,start,end,dt_s,a['body_q'][start:end])
        prior=np.concatenate((a['initial_node_q_m'][None]if start==0 else a['node_q_m'][start-1:start],a['node_q_m'][start:end-1]),axis=0)
        bdf1 &= bool(np.allclose(a['node_qd_m_s'][start:end],(a['node_q_m'][start:end].astype(float)-prior.astype(float))/dt_s,rtol=2e-5,atol=2e-8))
        for world in range(worlds):
            mask=valid&(a['body_world'][bodyids]==world)
            contact_counts[start:end,world]=mask.sum(axis=1)
            potential[start:end,world]=np.sum(np.where(mask,pots,0.),axis=1,dtype=float)
            maxdepth[start:end,world]=np.max(np.where(mask,depths,0.),axis=1)
            penalty=a['contact_penalty_N_m'][start:end]
            any_contact=mask.any(axis=1)
            penalty_min[start:end,world]=np.where(any_contact,np.min(np.where(mask,penalty,np.inf),axis=1),0.)
            penalty_max[start:end,world]=np.max(np.where(mask,penalty,0.),axis=1)
            engaged_counts[world]+=np.count_nonzero(mask&engaged)
    def work(wrench):
        result=np.zeros((n,worlds))
        for world,upper in enumerate(a['upper_ids']):
            z=a['body_q'][:,upper,2].astype(float);force=wrench[:,upper,2]
            result[:,world]=np.cumsum(.5*(np.r_[0.,force[:-1]]+force)*(np.r_[float(a['initial_body_q'][upper,2]),z[:-1]]-z))
        return result
    t=TOLERANCES;independent_work=work(corrected)
    compare=lambda x,y,r,at:bool(np.allclose(x,y,rtol=r,atol=at))
    checks=dict(nodal_previous_history_verified_from_actual_BDF1=bool(bdf1),
        public_snapshot_matches_actual_post_notify_history=bool(np.array_equal(a['history_body_q_prev'],a['after_notify_body_history'])),
        public_and_corrected_private_wrenches_match=compare(a['body_f'],a['corrected_private_body_f'],t['public_corrected_wrench_rtol'],t['public_corrected_wrench_atol']),
        independent_corrected_force_matches_public=compare(a['body_f'][:,:,:3],corrected[:,:,:3],t['independent_force_rtol'],t['independent_force_atol_N']),
        independent_corrected_torque_matches_public=compare(a['body_f'][:,:,3:],corrected[:,:,3:],t['independent_torque_rtol'],t['independent_torque_atol_Nm']),
        independent_legacy_force_matches_private=compare(a['legacy_body_f'][:,:,:3],legacy[:,:,:3],t['independent_force_rtol'],t['independent_force_atol_N']),
        independent_public_work_matches=compare(a['work_J'],independent_work,t['independent_work_rtol'],t['independent_work_atol_J']),
        public_and_corrected_private_work_match=compare(a['work_J'],a['corrected_private_work_J'],t['public_corrected_work_rtol'],t['public_corrected_work_atol_J']))
    checks.update(independent_legacy_torque_matches_private=compare(a['legacy_body_f'][:,:,3:],legacy[:,:,3:],t['independent_torque_rtol'],t['independent_torque_atol_Nm']),
        independent_legacy_work_matches=compare(a['legacy_work_J'],work(legacy),t['independent_work_rtol'],t['independent_work_atol_J']),
        independent_corrected_private_work_matches=compare(a['corrected_private_work_J'],independent_work,t['independent_work_rtol'],t['independent_work_atol_J']),
        contact_potential_reconstructed=compare(a['contact_potential_J'],potential,2e-5,2e-9),
        contact_maximum_depth_reconstructed=compare(a['maximum_penetration_m'],maxdepth,2e-5,2e-9),
        actual_contact_counts_reconstructed=bool(np.array_equal(a['contact_count'],contact_counts)),
        actual_contact_penalty_bounds_reconstructed=compare(a['penalty_min_N_m'],penalty_min,0.,.1)and compare(a['penalty_max_N_m'],penalty_max,0.,.1),
        all_contacts_supported=bool(np.all(a['unsupported_contact_count']==0)),
        both_worlds_have_nonvacuous_engaged_contacts=bool(np.all(engaged_counts>0)))
    prior_bodies=np.concatenate((a['initial_body_q'][None],a['body_q'][:-1]),axis=0)
    checks.update(actual_before_notify_history_matches_previous_state=bool(np.array_equal(a['before_notify_body_history'],prior_bodies)),
        actual_kinematic_notify_preserves_history=bool(np.array_equal(a['before_notify_body_history'],a['after_notify_body_history'])),
        actual_kinematic_notify_preserves_velocity=bool(np.array_equal(a['before_notify_body_qd'],a['after_notify_body_qd'])),
        # Newton finalization overwrites even kinematic body velocities with
        # finite differences; drive/notify velocities are separate input data.
        actual_poststep_body_velocity_matches_BDF1_history=bool(np.allclose(a['body_qd'][:,:,:3],
            (a['body_q'][:,:,:3].astype(float)-a['history_body_q_prev'][:,:,:3].astype(float))/dt_s,
            rtol=2e-5,atol=2e-8)and np.all(a['body_qd'][:,:,3:]==0)))
    producer=dict((key,checks[key])for key in PRODUCER_CHECKS)
    producer.update(maximum_independent_force_error_N=float(np.max(np.abs(a['body_f'][:,:,:3]-corrected[:,:,:3]))),
        maximum_independent_torque_error_Nm=float(np.max(np.abs(a['body_f'][:,:,3:]-corrected[:,:,3:]))),
        maximum_public_legacy_force_difference_N=float(np.max(np.abs(a['body_f'][:,:,:3]-a['legacy_body_f'][:,:,:3]))),
        maximum_notify_history_pose_change=float(np.max(np.abs(a['before_notify_body_history']-a['after_notify_body_history']))),
        maximum_notify_input_velocity_change=float(np.max(np.abs(a['before_notify_body_qd']-a['after_notify_body_qd']))),
        maximum_independent_public_work_error_J=float(np.max(np.abs(a['work_J']-independent_work))),
        all_declared_sensor_comparisons_verified=all(checks[k]for k in PRODUCER_CHECKS))
    return dict(checks=checks,producer_projection=producer,engaged_contact_records_per_world=engaged_counts.tolist(),
        all_independent_sensor_checks_passed=all(checks.values()),
        maximum_active_contact_records=int(a['contact_record_count'].max()),
        contact_world_and_shape_identities_verified=True,per_contact_material_and_geometry_verified=True,
        independent_corrected_wrench=corrected,independent_legacy_wrench=legacy,
        independent_contact_potential_J=potential,independent_work_J=independent_work)

"""Independently assess native furnished-workflow custody, jobs, science and reset."""
import hashlib
import json
import math
from pathlib import Path
import numpy as np
from labenv.spatial_fem import elastic_evidence


def audit(folder, root):
    folder, root = Path(folder).resolve(), Path(root).resolve()
    checks=[];inputs={}
    def read(path):
        path=Path(path).resolve()
        if not path.is_relative_to(folder):raise ValueError('Native workflow artifact left its owned directory')
        raw=path.read_bytes();inputs[str(path.relative_to(folder))]=hashlib.sha256(raw).hexdigest();return json.loads(raw)
    def check(name, passed):checks.append(dict(name=name,passed=bool(passed)))
    admission=read(folder/'admission.json');record=read(folder/'execution.json');worker=read(folder/'worker/owner.json')
    network=read(folder/'network.json');source_intact=True
    for name,sha in admission['source_sha256'].items():
        source_intact=source_intact and all(hashlib.sha256(path.read_bytes()).hexdigest()==sha for path in(root/name,folder/'sources'/name))
    check('current_and_copied_execution_sources_unchanged',source_intact)
    check('upstream_manager_and_runner_sdk_sources_unchanged',all(hashlib.sha256(path.read_bytes()).hexdigest()==sha for name,sha in admission['sdk_sha256'].items()for path in(root/name,folder/'sdk'/name)))
    check('frozen_inputs_unchanged',all(hashlib.sha256((folder/name).read_bytes()).hexdigest()==sha for name,sha in admission['frozen_input_sha256'].items()))
    check('worker_finished_with_unsignalled_zero_exit',worker.get('status')=='exited' and worker.get('returncode')==0 and not worker.get('termination_signal') and not worker.get('interruption_signal'))
    check('actual_native_manager_class_and_action',record.get('environment_class')=='IsaacLabArenaManagerBasedRLEnv' and record.get('action_terms')==['laboratory'])
    check('actual_workflow_execution_completed',record.get('status')=='completed' and record.get('num_envs')==admission['num_envs'])
    n=admission['num_envs'];episodes=record.get('completed_episodes',[])
    check('exact_requested_episode_count',len(episodes)==n*2 and record.get('metrics',{}).get('num_episodes')==n*2)
    check('each_native_world_completed_two_distinct_epochs',all(len([e for e in episodes if e['id']==i])==2 and len({e['epoch']for e in episodes if e['id']==i})==2 for i in range(n)))
    check('upstream_native_success_rate',record.get('metrics',{}).get('success_rate')==1.)
    check('robot_workstation_contact_limits_preserved',len(record.get('peak_workstation_contact_N',[]))==n and all(math.isfinite(v)and 0<=v<=1 for v in record['peak_workstation_contact_N']))
    identifiers=[];valid=0
    for episode in episodes:
        world=episode['id'];epoch=episode['epoch'];prefix=f'world-{world}-epoch-{epoch}:';events=episode['events']
        deposits=[e for e in events if e.get('outcome')=='verified_deposit']
        grasps=[e for e in events if e.get('outcome')=='bilateral_grasp'];lifts=[e for e in events if e.get('outcome')=='lift_verified']
        check(prefix+'three_actual_custody_transfers',len(grasps)==len(lifts)==len(deposits)==3 and
              [e['station']for e in deposits]==[network['transfer']['destination'],network['spatial_instrument']['station'],network['spatial_instrument']['archive_station']]
              and all(min(e['finger_forces_N'])>=.01 for e in grasps)and all(e['measured_lift_m']>=.07 for e in lifts)
              and all(e['error_m']<=.01 and e['support_force_N']>=.04 and e['finger_contact_N']<=.001 for e in deposits))
        masses=[e for e in events if e.get('outcome')=='mass'];accepted=[e for e in events if e.get('outcome')=='result_accepted']
        check(prefix+'new_stable_acquisitions_and_single_acceptance',len(masses)>=2 and len(accepted)==1 and all(e['quality']['stable_samples']>=15 and e['quality']['finger_force_N']<.001 and e['quality']['force_span_fraction']<=.02 for e in masses))
        submitted=[e for e in events if e.get('outcome')=='assay_submitted'];assays=[e for e in events if e.get('outcome')=='assay'];loads=[e for e in events if e.get('outcome')=='spatial_loading_observation']
        check(prefix+'one_fresh_physically_loaded_assay',len(submitted)==len(assays)==len(loads)==1)
        if len(submitted)!=1 or len(assays)!=1 or len(loads)!=1 or len(accepted)!=1 or not masses:continue
        job=submitted[0];result=assays[0]['result'];load=loads[0];identifiers.append(job['job_id'])
        check(prefix+'job_world_and_epoch_bound',job['job_id'].startswith(f'world-{world}-epoch-{epoch}-')and assays[0]['job_id']==job['job_id'])
        check(prefix+'fresh_newton_solver_and_qualified_loading',result['provider']=='newton_spatial_neo_hookean_v1' and result['device']=='cuda:0'
              and load['robot_clear']is True and load['pad_contact_N']>.005 and load['finger_contact_N']<=.001 and load['position_error_m']<=.01
              and math.isclose(load['body_mass_kg'],.008,rel_tol=1e-5)and result['max_strain']==.08)
        closed=[e for e in events if e.get('outcome')=='compression_guard_closed'];opened=[e for e in events if e.get('outcome')=='compression_guard_opened']
        check(prefix+'actual_guard_actuator_cycle',len(closed)==len(opened)==1 and load['step']<closed[0]['step']<job['step']<opened[0]['step']<=assays[0]['step'] and
              abs(closed[0]['guard_z_m']-network['compression_guard']['closed_z_m'])<.001 and abs(opened[0]['guard_z_m']-network['compression_guard']['open_z_m'])<.001)
        path=Path(result['trace_artifact']);trace=read(path)
        check(prefix+'new_trace_bytes_bound',inputs[str(path.relative_to(folder))]==result['trace_sha256'])
        parameters=job['parameters'];hold=[f for f in trace['frames']if .85<=f['time_s']<=1.05]
        energies=[elastic_evidence(trace['rest_positions_m'],f['positions_m'],trace['tetrahedra'],parameters['young_pa'],parameters['poisson'])['energy_J']for f in hold]
        energy=float(np.mean(energies))if energies else float('nan')
        check(prefix+'independent_elastic_energy_and_numerical_domain',len(hold)>0 and math.isclose(energy,result['elastic_strain_energy_J'],rel_tol=1e-6)
              and all(f['min_volume_ratio']>.1 for f in trace['frames'])and .8<result['external_platen_work_J']/energy<1.2
              and all(abs(f['upper_reaction_N'][2]+f['lower_reaction_N'][2])/max(abs(f['upper_reaction_N'][2]),1e-12)<=.05 for f in hold))
        readbacks=[c for c in record['material_readbacks']if c['world']==world and c['job_id']==job['job_id']]
        check(prefix+'six_actual_native_mesh_actuator_readbacks',{c['frame']for c in readbacks}=={0,21,27,32,48,60})
        applied=True
        for capture in readbacks:
            data=read(folder/capture['path']);frame=trace['frames'][capture['frame']];station=next(s for s in network['stations']if s['id']==network['spatial_instrument']['station'])
            points=np.asarray(frame['positions_m'])+[station['sample_position_m'][0],station['sample_position_m'][1],network['spatial_instrument']['lower_surface_z_m']]
            applied=applied and inputs[capture['path']]==capture['sha256']and data['world']==world and data['job_id']==job['job_id']and np.allclose(points,data['points_m'],atol=1e-6)
            applied=applied and abs(data['crosshead_pose_m_xyzw'][2]-(network['spatial_instrument']['lower_surface_z_m']+frame['upper_platen_center_m'][2]-network['spatial_instrument']['upper_offset_z_m']))<.001
        check(prefix+'fresh_solver_nodes_and_actuator_positions_applied',applied and bool(readbacks))
        latest=masses[-1];accept=accepted[0];truth=episode['terminal_evaluation']['true_body_mass_kg']
        validity=abs(accept['mass_kg']/truth-1)<=.05 and latest['revision']==accept['revision'] and math.isclose(accept['energy_J'],energy,rel_tol=1e-6)
        check(prefix+'science_independently_scored',validity and episode['terminal_evaluation']['scientifically_valid']is True and episode['operational_success']is True)
        check(prefix+'archive_verified_before_terminal',any(e.get('outcome')=='workflow_complete'for e in events)and deposits[-1]['step']>accept['step'])
        valid+=int(validity)
    check('new_job_identity_for_every_episode',len(identifiers)==n*2 and len(set(identifiers))==len(identifiers))
    resets=record.get('resets',[])
    check('partial_native_reset_exercised',any(row['other_worlds'] for row in resets))
    check('unrelated_world_physical_state_preserved_at_reset',all(row['neighbor_state_and_jobs_unchanged']is True and all(row['before'][name][world]==row['after'][name][world]for name in row['before']for world in row['other_worlds'])for row in resets))
    frames=read(folder/'trajectories.json')
    check('actual_pose_samples_and_grounded_chassis',len(frames)>10 and all(.12<pose[2]<.25 for frame in frames for pose in frame['robot_root_pose_m_xyzw']))
    return dict(status='passed'if all(c['passed']for c in checks)else'failed_checks',checks=checks,input_sha256=inputs,
                native_complete_bounded_workflow_qualified=all(c['passed']for c in checks),scientifically_valid_episodes=valid,
                learned_control=False,empirical_fidelity=False,arbitrary_layout_qualification=False,scope=__doc__)

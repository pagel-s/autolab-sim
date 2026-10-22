"""Independent custody, loading, mesh application and science audit for room jobs."""
import hashlib
import json
import math
from pathlib import Path
import numpy as np
from .spatial_fem import elastic_evidence
from .room_scientific import public_room_evidence,compile_room_plan
from .native_control_audit import source_snapshots_intact,contains_private_fields


def audit_run(folder):
    folder=Path(folder).resolve();session=folder/'session';base=session/'physical'
    root=json.loads((folder/'qualification.json').read_text());owner=json.loads((session/'session.json').read_text());physical=json.loads((base/'qualification.json').read_text())
    network=json.loads((base/'station-network.json').read_text());cfg=network['spatial_instrument'];stations={s['id']:s for s in network['stations']}
    checks=[];inputs={}
    def read(path):
        path=Path(path);raw=path.read_bytes();inputs[str(path.relative_to(folder))]=hashlib.sha256(raw).hexdigest();return json.loads(raw)
    def check(name,passed):checks.append(dict(name=name,passed=bool(passed)))
    for path in (folder/'qualification.json',session/'session.json',base/'qualification.json',base/'station-network.json'):read(path)
    check('actual_native_gpu_room_completed',root['status']=='executed' and owner['status']=='completed' and owner['shutdown']['stopped'] is True and owner['returncode']==0 and physical['status']=='evaluated' and physical['gpu_dynamics_enabled'] is True)
    check('explicit_spatial_room_profile',physical['process_provider']=='spatial' and network['room']['physical_route']==['preparation','measurement','compression','archive'])
    for label,path,manifest in [('controller',folder,root['source_sha256']),('session',session,owner['source_sha256']),('native',base,physical['source_sha256'])]:
        check(label+'_executed_sources_preserved',source_snapshots_intact(path,manifest))
        for name in manifest:inputs[str((path/name).relative_to(folder))]=hashlib.sha256((path/name).read_bytes()).hexdigest()
    check('full_actuator_and_furniture_contact_monitoring',physical['contact_monitoring']['partners']==network['contact_partners'] and all(p in network['contact_partners'] for p in ('CompressionPad','CompressionCrosshead','CompressionGuard','TargetTray','TransferPad1','DiagnosticSupport'))
        and len(physical['contact_monitoring']['bodies'])==19 and all(0<=peak<=1 for peak in physical['peak_workstation_contact_N']))
    valid=0
    for episode in physical.get('completed_episodes',[]):
        i=episode['id'];events=episode['events'];prefix=f'world-{i}-'
        trace=read(session/f'client-world-{i}.json');actions=[e for e in trace['events'] if e['kind']=='action'];gates=[k for k,e in enumerate(events) if e.get('action')=='await_scientific_action']
        commands=episode['requested_commands'];compile_room_plan(dict(schema_version='native-scientific-plan-1',commands=commands))
        check(prefix+'exact_public_commands',len(actions)==len(commands) and [a['command'] for a in actions]==commands)
        check(prefix+'public_contexts_no_evaluator_leak',len(gates)>=len(actions) and all(a['observation']['observations']==public_room_evidence(dict(control_protocol_version=2,worlds=[dict(id=i,events=events[:gates[k]+1])]))['worlds'][0]['observations'] and not contains_private_fields(a['observation']) for k,a in enumerate(actions)))
        requests=[e['command']['requested_action'] for e in events if e.get('command',{}).get('requested_action')]
        finished=[e for e in events if e.get('outcome')=='operation_finished']
        check(prefix+'all_attempts_have_exact_outcomes',requests==commands and len(finished)==len(commands) and [e['attempt_id'] for e in finished]==[f'world-{i}-epoch-{episode["epoch"]}-command-{k+1}' for k in range(len(commands))])
        check(prefix+'wrong_port_process_refused',any(e.get('outcome')=='spatial_loading_refused' for e in events) and any(e.get('status')=='refused' and e.get('reason')=='compression_port_loading_and_robot_clearance_required' for e in finished))
        if root.get('probe_limits'):
            check(prefix+'unsupported_strain_refused_without_aborting_sibling',any(e.get('outcome')=='spatial_request_refused' and e.get('maximum_supported_strain')==.1 for e in events)
                and any(e.get('status')=='refused' and e.get('reason')=='architected_strain_limit_0_10' for e in finished))
        deposits=[e for e in events if e.get('outcome')=='verified_deposit'];grasps=[e for e in events if e.get('outcome')=='bilateral_grasp'];lifts=[e for e in events if e.get('outcome')=='lift_verified']
        expected=3 if physical['requested_stage']=='workflow' else 1
        compression=cfg['station'];measurement=network['transfer']['destination'];archive=cfg['archive_station']
        expected_stations={measurement,compression,archive} if expected==3 else {compression}
        check(prefix+'actual_custody_to_every_workstation',len(grasps)==expected and len(lifts)==expected and {e['station'] for e in deposits}==expected_stations and all(min(e['finger_forces_N'])>.01 for e in grasps) and all(e['measured_lift_m']>.07 for e in lifts) and all(e['error_m']<=.01 and e['support_force_N']>.005 for e in deposits))
        submitted=[e for e in events if e.get('outcome')=='assay_submitted'];assays=[e for e in events if e.get('outcome')=='assay'];loads=[e for e in events if e.get('outcome')=='spatial_loading_observation']
        check(prefix+'single_loaded_spatial_job',len(submitted)==len(assays)==len(loads)==1)
        if len(submitted)!=1 or len(assays)!=1 or len(loads)!=1:continue
        job=submitted[0];result=assays[0]['result'];load=loads[0];parameters=job['parameters']
        target_mass=physical.get('specimens',{}).get('specimens',[dict(mass_kg=.008) for _ in range(physical['num_envs'])])[i]['mass_kg']
        architecture=None
        if network.get('spatial_architectures')is not None:
            from .architected_geometry import build_mesh
            row=network['spatial_architectures'][i];architecture=build_mesh(load['dimensions_m'],row['geometry'])
            target_mass=architecture['volume_m3']*row['solid_density_kg_m3']
            handling=read(base/f'architecture-world-{i}.json')
            desired_inertia=np.asarray(architecture['inertia_per_kg_m2']).reshape(9)*target_mass
            check(prefix+'architected_mass_inertia_and_identity',parameters['specimen_id']==row['id'] and parameters['geometry']==row['geometry'] and parameters['solid_density_kg_m3']==row['solid_density_kg_m3']
                and math.isclose(physical['specimens']['specimens'][i]['mass_kg'],target_mass,rel_tol=1e-6)
                and np.allclose(physical['specimen_dynamics']['body_inertia_kg_m2'][i],desired_inertia,rtol=1e-5,atol=1e-12)
                and handling['mesh_sha256']==architecture['mesh_sha256']==result['mesh_sha256'])
        check(prefix+'geometry_mass_identity_match_loaded_proxy',parameters['specimen_id']==result['specimen_id'] and parameters['dimensions_m']==load['dimensions_m']==result['dimensions_m'] and parameters['mass_kg']==load['body_mass_kg'] and math.isclose(load['body_mass_kg'],target_mass,rel_tol=1e-5) and load['station']==compression and load['robot_clear'] is True and load['finger_contact_N']<=.001 and load['pad_contact_N']>.005 and load['position_error_m']<=.01)
        first_deposit=next(e for e in deposits if e['station']==compression)
        closed=next(e for e in events if e.get('outcome')=='compression_guard_closed');opened=next(e for e in events if e.get('outcome')=='compression_guard_opened')
        check(prefix+'physical_guard_cycle_before_publishing_assay',first_deposit['step']<=load['step']<closed['step']<job['step']<opened['step']<=assays[0]['step'] and abs(closed['guard_z_m']-network['compression_guard']['closed_z_m'])<.001 and abs(opened['guard_z_m']-network['compression_guard']['open_z_m'])<.001)
        artifact=Path(result['trace_artifact']);check(prefix+'trace_stays_within_owned_run',artifact.resolve().is_relative_to(base.resolve()))
        data=read(artifact);check(prefix+'online_solver_trace_bound',inputs[str(artifact.relative_to(folder))]==result['trace_sha256'])
        if architecture is not None:
            check(prefix+'actual_solver_uses_declared_porous_tetrahedra',np.allclose(data['rest_positions_m'],np.asarray(architecture['vertices_m'])+[0,0,.0003],atol=1e-7)
                and np.array_equal(data['tetrahedra'],architecture['tetrahedra']) and data['architecture']['mesh_sha256']==architecture['mesh_sha256'])
        hold=[f for f in data['frames'] if .85<=f['time_s']<=1.05]
        check(prefix+'every_hold_snapshot_force_equilibrium',all(abs(f['upper_reaction_N'][2]+f['lower_reaction_N'][2])/max(abs(f['upper_reaction_N'][2]),1e-12)<=.05 for f in hold))
        energies=[elastic_evidence(data['rest_positions_m'],f['positions_m'],data['tetrahedra'],parameters['young_pa'],parameters['poisson'])['energy_J'] for f in hold]
        energy=float(np.mean(energies))
        check(prefix+'independent_3d_energy_and_domain',math.isclose(result['elastic_strain_energy_J'],energy,rel_tol=1e-6) and all(f['min_volume_ratio']>.1 for f in data['frames']) and .8<result['external_platen_work_J']/energy<1.2 and result['within_declared_domain'] is True)
        captures=episode.get('spatial_camera_records',[])
        check(prefix+'actual_native_process_camera_frames',{c['frame'] for c in captures}=={0,21,27,32,48,60})
        mapped=True;image_bound=True
        for capture in captures:
            raw=read(base/capture['state_path']);image=base/capture['path'];inputs[str(image.relative_to(folder))]=hashlib.sha256(image.read_bytes()).hexdigest()
            image_bound=image_bound and inputs[str(image.relative_to(folder))]==capture['image_sha256'] and inputs[str((base/capture['state_path']).relative_to(folder))]==capture['state_sha256']
            f=data['frames'][capture['frame']];port=stations[compression]['sample_position_m'];wanted=np.asarray(f['positions_m'])+[port[0],port[1],cfg['lower_surface_z_m']]
            mapped=mapped and raw.get('mesh_visibility')=='inherited' and raw.get('proxy_visibility')=='invisible' and np.allclose(raw['mesh_points_m'],wanted,atol=1e-6) and abs(raw['crosshead_pose_m'][2]-(cfg['lower_surface_z_m']+f['upper_platen_center_m'][2]-cfg['upper_offset_z_m']))<.001
        check(prefix+'captured_images_and_raw_mesh_states_bound',image_bound)
        check(prefix+'solver_nodes_and_platen_actually_applied_in_room',mapped and bool(captures))
        if network.get('instrument_detail'):
            detail_captures=episode.get('instrument_camera_records',[]);display_bound=True
            check(prefix+'actual_native_instrument_and_panel_views',len(detail_captures)==2 and {c.get('view') for c in detail_captures}=={'instrument_context','instrument_panel'} and all(c['frame']==27 for c in detail_captures))
            for capture in detail_captures:
                raw=read(base/capture['state_path']);image=base/capture['path'];inputs[str(image.relative_to(folder))]=hashlib.sha256(image.read_bytes()).hexdigest()
                f=data['frames'][capture['frame']];force=f['upper_reaction_N'][2];height=f['height_m']
                expected=dict(force=dict(digits=f'{abs(force):05.2f}'.replace('.',''),decimal_after=[1]),
                    height=dict(digits=f'{height*1000:05.1f}'.replace('.',''),decimal_after=[2]),phase=['testing'])
                values=raw['process_readout']
                display_bound=display_bound and inputs[str(image.relative_to(folder))]==capture['image_sha256'] and inputs[str((base/capture['state_path']).relative_to(folder))]==capture['state_sha256']
                display_bound=display_bound and raw['rendered_readout']==expected and math.isclose(values['force_N'],force,rel_tol=1e-8,abs_tol=1e-10) and math.isclose(values['height_m'],height,abs_tol=1e-10)
            check(prefix+'actual_scene_display_segments_bound_to_own_solver_frame',display_bound and bool(detail_captures))
            phases=[e['phase'] for e in events if e.get('outcome')=='instrument_display_phase']
            check(prefix+'display_refusal_test_and_completion_states_executed',all(phase in phases for phase in ('fault','testing','complete')) and phases[-1]=='complete')
        masses=[e for e in events if e.get('outcome')=='mass'];accepted=next(e for e in events if e.get('outcome')=='result_accepted')
        independent_valid=abs(accepted['mass_kg']/load['body_mass_kg']-1)<=.05 and math.isclose(accepted['energy_J'],energy,rel_tol=1e-6)
        check(prefix+'scientific_conclusion_independently_scored',independent_valid and episode['terminal_evaluation']['scientifically_valid'] is True and episode['terminal_evaluation']['reward']==1. and masses[-1]['revision']>masses[0]['revision'])
        valid+=int(independent_valid)
    check('every_requested_world_closed_valid',len(physical.get('completed_episodes',[]))==physical['num_envs'] and valid==physical['num_envs'])
    return dict(status='passed' if all(c['passed'] for c in checks) else 'failed',checks=checks,input_sha256=inputs,scientific_valid_episodes=valid,
        requested_stage=physical['requested_stage'],scope='Independent four-port room instrument coupling audit; fixture and full workflow remain distinct. Synthetic elastic material; no empirical fidelity or soft-body manipulation claim.')


def write_audit(folder):
    folder=Path(folder).resolve();report=audit_run(folder)
    files=[Path(__file__),Path(__file__).with_name('spatial_fem.py'),Path(__file__).with_name('room_scientific.py'),Path(__file__).with_name('architected_geometry.py')]
    if json.loads((folder/'session/physical/station-network.json').read_text()).get('instrument_detail'):files.append(Path(__file__).with_name('native_instrument_detail.py'))
    destination=folder/'spatial-room-auditor';destination.mkdir(exist_ok=True)
    for p in files:(destination/p.name).write_bytes(p.read_bytes())
    report['audit_sources_sha256']={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in files}
    (folder/'spatial-room-audit.json').write_text(json.dumps(report,indent=2)+'\n');return report

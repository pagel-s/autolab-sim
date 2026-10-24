"""Independent corrected-contact acquisition assessment.

The frozen producer is never used for contact force, nodal energy, kinetic
energy, work, hold or refinement arithmetic. The original independent 112
energy/topology helpers are reused unchanged; the batch projection below is a
versioned copy of its raw-binding checks extended to full per-contact records.
Source/ownership integrity, sensor agreement and numerical eligibility are
separate. No empirically calibrated material or full native lab is certified.
"""
from collections import Counter
import json
from pathlib import Path
import numpy as np

from .contact_protocol_assessment_v1 import (
    require, digest, confined, close_array, protocol_spec, assess_arrays,
    ARRAY_FIELDS, ACCEPTANCE, PARAMETERS, RUNTIME, PROFILES, PROTOCOL_IDS,
    SOURCES as OLD_SOURCES)
from .contact_acquisition_law_assessment_v1 import (
    reconstruct_contact_channels, TOLERANCES, PRODUCER_CHECKS)

SCHEMA='contact-acquisition-independent-assessment-1'
SOURCES=OLD_SOURCES|{'scripts/probe_native_contact_acquisition_v1.py',
    'scripts/probe_native_contact_protocols_v1.py', 'labenv/contact_protocol_assessment_v1.py',
    'labenv/contact_acquisition_baseline_v1.py', 'labenv/spatial_process_acquisition_v1.py',
    'labenv/contact_force_acquisition_kernels_v1.py', 'labenv/contact_force_reconstruction_v1.py'}
PRODUCER_FILES={'spatial_process_acquisition_v1.py','spatial_process_kernels.py','spatial_fem.py',
    'spatial_protocol_kernels_v1.py','contact_protocol_v1.py','contact_microstate_evidence_v1.py',
    'contact_force_acquisition_kernels_v1.py','contact_force_reconstruction_v1.py'}


def verify_acquisition_projection(batch,sensor):
    acquisition=batch.get('force_acquisition',{})
    require(acquisition==dict(schema_version='native-public-contact-force-acquisition-1',
        primary='SolverVBD.coupling_notify_input_state_update BEFORE step + coupling_harvest_proxy_wrenches AFTER step',
        previous_pose_snapshot='actual body history after public notify and before step',
        legacy_comparison='private body-particle harvest with already-advanced poststep body_q_prev; not qualified',
        corrected_private_comparison='same private harvest with retained pre-step history',
        full_active_contact_input_records=True,contact_record_capacity=512,extra_physics_steps=0,
        initial_public_api_warmup_preserved_physical_state=True,
        public_notify_may_change_effective_solve_history=True,pure_readback_only_change_claimed=False,
        comparison_tolerances=TOLERANCES,
        acquisition_time_convention='row r stores poststep particles with kinematic platen explicitly driven at r*dt; row timestamp is (r+1)*dt'),
        'Actual acquisition protocol/capacity/tolerances/causal scope changed')
    saved=batch.get('force_path_comparison',{})
    expected=sensor['producer_projection']
    require(set(saved)==set(expected)|{'scope'} and saved['scope']==
        'Three sensor paths on the same actual poststep state; cross-run physics identity is not assumed',
        'Exact sensor comparison projection required')
    for key,value in expected.items():
        if isinstance(value,bool):require(saved[key]is value,'Producer sensor flag contradicts independently reconstructed data:'+key)
        else:
            # Different independently expanded float32 reductions may differ by
            # rounding; these diagnostic extrema are not acceptance thresholds.
            tolerance=2e-5 if key.endswith('_N') else 2e-8
            close_array(saved[key],value,'Producer sensor diagnostic contradicts raw state:'+key,rtol=2e-4,atol=tolerance)
    require(batch.get('contact_record_overflow')is False,'An overflowed per-contact acquisition cannot be assessed as complete')
    require(batch.get('maximum_active_contact_records')==sensor['maximum_active_contact_records'],
            'Reported peak contact count differs from complete actual per-contact records')


def assess_acquisition_batch(folder, jobs, protocol_id, substeps, *, root=None):
    """Read every raw acquisition, compare saved arithmetic and return summaries."""
    folder = Path(folder).resolve(); root = Path(root).resolve() if root else folder
    artifacts = {}
    def capture(path):
        path = confined(path, folder)
        artifacts[str(path.relative_to(root))] = digest(path)
        return path
    def read_json(path):
        return json.loads(capture(path).read_bytes(), parse_constant=lambda value: (_ for _ in ()).throw(ValueError('Nonfinite JSON:' + value)))
    batch = read_json(folder / 'batch.json'); spec = protocol_spec(protocol_id)
    require(batch.get('inputs') == jobs and batch.get('runtime') == RUNTIME
        and batch.get('loading_protocol') == spec and batch.get('world_count') == batch.get('newton_world_count') == 2,
        'Actual batch inputs, runtime, protocol or world count changed')
    require(batch.get('numerical_profile') == dict(substeps_per_frame=substeps, solver_iterations=96,
        contact_penalty=1e6, material_contact_unchanged=True, graph_capture_substeps=2), 'Actual numerical controls changed')
    require(set(batch.get('source_sha256', {})) == PRODUCER_FILES,
        'Exact copied producer source inventory required')
    for name, sha in batch['source_sha256'].items():
        require(digest(capture(folder / name)) == sha, 'Fresh batch copied source changed:' + name)
    for key, filename in [('substep_state_artifact', 'substep-states.npz'), ('initial_state_artifact', 'initial-states.npz')]:
        item = batch[key]; path = capture(folder / filename)
        require(confined(item['path'], folder) == path and item['sha256'] == digest(path)
            and item['bytes'] == path.stat().st_size, 'Actual raw NPZ binding changed:' + key)
    with np.load(folder / 'substep-states.npz', allow_pickle=False) as stored:
        arrays = {key: stored[key] for key in stored.files}
    with np.load(folder / 'initial-states.npz', allow_pickle=False) as stored:
        initial = {key: stored[key] for key in stored.files}
    initial_aliases = {'node_q_m': 'initial_node_q_m', 'node_qd_m_s': 'initial_node_qd_m_s',
        'body_q': 'initial_body_q', 'body_qd': 'initial_body_qd'}
    expected_initial = set(initial_aliases) | {'rest_positions_m', 'particle_mass_kg', 'particle_radius_m',
        'shape_body', 'shape_margin_m', 'upper_ids', 'lower_ids', 'particle_world', 'body_world'}
    require(set(initial) == expected_initial, 'Exact retained initial-state array inventory required')
    for key, value in initial.items():
        require(np.array_equal(value, arrays[initial_aliases.get(key, key)]), 'Initial-state NPZ copies disagree:' + key)
    require(np.isclose(float(arrays['friction_epsilon']),.01,rtol=1e-7,atol=0),
            'Actual friction regularization differs from pinned SolverVBD default')
    sensor = reconstruct_contact_channels(arrays, 1./(60*substeps),
        platen_half_extents=[[max(.035,j['dimensions_m'][axis])for axis in (0,1)]for j in jobs])
    verify_acquisition_projection(batch, sensor)
    worlds = assess_arrays({k:arrays[k] for k in ARRAY_FIELDS}, jobs, protocol_id, substeps)
    require(batch.get('world_ids') == [0] * 216 + [1] * 216 and len(batch['results']) == 2,
        'Actual particle grouping/results changed')
    require(batch['substep_state_artifact'].get('steps') == worlds[0]['actual_substeps']
        and batch['substep_state_artifact'].get('extra_physics_steps') == 0
        and batch['substep_state_artifact'].get('initial_state_included') is True,
        'Acquisition step count/reference changed')
    require(len(batch.get('initial_state_reference', [])) == 2,
            'Both actual initial-state reference records required')
    summaries = []
    for world, (computed, job, result) in enumerate(zip(worlds, jobs, batch['results'])):
        lo, hi = 216 * world, 216 * (world + 1); upper, lower = 2 * world + 1, 2 * world
        trace_path = capture(folder / f'job-{world}/spatial-trace.json')
        account_path = capture(folder / f'job-{world}/substep-accounting.json')
        require(confined(result['trace_artifact'], folder) == trace_path and digest(trace_path) == result['trace_sha256']
            and digest(account_path) == result['substep_accounting_sha256'], 'Saved result-to-raw binding changed')
        trace, accounting = read_json(trace_path), read_json(account_path)
        require(trace.get('schema_version') == 'spatial-compression-1' and trace.get('specimen_id') == job['specimen_id']
            and trace.get('loading_protocol') == accounting.get('loading_protocol') == spec
            and accounting.get('schema_version') == 'native-contact-substeps-1'
            and accounting.get('specimen_id') == job['specimen_id'], 'Actual trace/accounting identity changed')
        require(trace['numerics'] == dict(dt_s=computed['dt_s'], iterations=96, substeps_per_frame=substeps,
            self_contact=False, per_vertex_contact_stiffness_N_per_m=1e6, graph_capture_substeps=2),
            'Trace numerical controls changed')
        require(trace['material'] == dict(young_pa=job['young_pa'], poisson=job['poisson'],
            density_kg_m3=job['mass_kg'] / float(np.prod(job['dimensions_m']))), 'Trace material/density changed')
        origin = np.array([world * .25, 0., 0.]); rest = arrays['rest_positions_m'][lo:hi].astype(float) - origin
        close_array(trace['rest_positions_m'], rest, 'Trace rest nodes are not the NPZ nodes', rtol=0, atol=1e-12)
        tets = arrays['tetrahedra'][world * 625:(world + 1) * 625] - lo
        require(np.array_equal(trace['tetrahedra'], tets), 'Trace connectivity differs from actual NPZ')
        faces = Counter(tuple(sorted(face)) for tet in tets for face in
            ((tet[0], tet[1], tet[2]), (tet[0], tet[1], tet[3]), (tet[0], tet[2], tet[3]), (tet[1], tet[2], tet[3])))
        require({tuple(sorted(face)) for face in trace['surface_triangles']} == {f for f, count in faces.items() if count == 1},
            'Trace surface is not the actual tetrahedral boundary')
        require(trace['substep_state_artifact'] == batch['substep_state_artifact']
            and trace['substep_accounting_artifact']['sha256'] == digest(account_path)
            and confined(trace['substep_accounting_artifact']['path'], folder) == account_path
            and accounting['substep_state_sha256'] == batch['substep_state_artifact']['sha256']
            and accounting['actual_substeps'] == computed['actual_substeps'] and accounting['extra_physics_steps'] == 0,
            'Raw trace/accounting transitive binding changed')
        proof = batch['initial_state_reference'][world]
        require(accounting.get('initial_state_reference') == proof and proof.get('specimen_id') == job['specimen_id']
            and proof.get('nodes_exactly_rest') is True
            and proof.get('initial_penetration_tolerance_m') == 1e-8
            and proof.get('initial_contact_energy_tolerance_J') == 1e-10
            and proof.get('maximum_initial_node_speed_m_s') == 0
            and proof.get('maximum_initial_body_speed') == 0
            and proof.get('lower_shape') == lower and proof.get('upper_shape') == upper,
            'Producer initial-state reference differs from actual initial arrays')
        close_array(proof['initial_contact_penalty_potential_J'], computed['initial_contact_penalty_potential_J'],
                    'Initial contact-potential record differs from independent geometry', rtol=0, atol=1e-10)
        for key in ('lower_top_m', 'upper_bottom_m', 'maximum_initial_penetration_m'):
            close_array(proof[key], computed[key], 'Initial geometry reference differs from actual arrays:' + key,
                        rtol=0, atol=3e-9)
        require(type(proof.get('maximum_initial_penetration_m')) in (int, float)
            and 0 <= proof['maximum_initial_penetration_m'] <= 1e-8,
            'Initial penetration reference is outside its declared bound')
        close_array(trace['platen_size_m'], [2 * max(.035, job['dimensions_m'][0]),
            2 * max(.035, job['dimensions_m'][1]), .006], 'Declared actual platen dimensions changed', rtol=0, atol=0)
        series = computed['series']; n = computed['actual_substeps']; dt = computed['dt_s']
        for key in ('elastic_energy_J', 'kinetic_energy_J', 'independent_external_work_J',
                    'min_volume_ratio', 'max_volume_ratio', 'unexplained_energy_residual_J'):
            close_array(accounting[key], series[key], 'Saved accounting differs from independent arithmetic:' + key, atol=1e-10)
        for key, actual in dict(time_s=(np.arange(n) + 1) * dt,
            upper_reaction_N=arrays['body_f'][:, upper, :3], upper_platen_center_m=arrays['body_q'][:, upper, :3],
            contact_penalty_potential_J=arrays['contact_potential_J'][:, world],
            maximum_penetration_m=arrays['maximum_penetration_m'][:, world],
            penalty_min_N_per_m=arrays['penalty_min_N_m'][:, world],
            penalty_max_N_per_m=arrays['penalty_max_N_m'][:, world]).items():
            close_array(accounting[key], actual, 'Saved accounting is not actual substep data:' + key, rtol=0, atol=1e-12)
        for key, array_key in [('contact_count', 'contact_count'), ('unsupported_contact_count', 'unsupported_contact_count')]:
            require(np.array_equal(accounting[key], arrays[array_key][:, world]), 'Saved integer contacts changed')
        require(trace.get('force_acquisition') == batch['force_acquisition']
            and trace.get('force_path_comparison') == batch['force_path_comparison'],
            'Trace sensor metadata differs from actual batch')
        frames = trace['frames']; frame_count = round(spec['total_s'] * 60)
        expected_frames = list(range(0, frame_count, 2))
        if expected_frames[-1] != frame_count - 1: expected_frames.append(frame_count - 1)
        require([f['frame'] for f in frames] == expected_frames, 'Actual sparse frames are missing, duplicated or reordered')
        for f in frames:
            index = (f['frame'] + 1) * substeps - 1
            require(f['time_s'] == (f['frame'] + 1) / 60, 'Sparse frame clock changed')
            close_array(f['positions_m'], arrays['node_q_m'][index, lo:hi].astype(float) - origin,
                        'Sparse nodes do not map to retained actual substep', rtol=0, atol=1e-12)
            close_array(f['upper_platen_center_m'], arrays['body_q'][index, upper, :3].astype(float) - origin,
                        'Sparse platen does not map to actual substep', rtol=0, atol=1e-12)
            for key, value in [('upper_reaction_N', arrays['body_f'][index, upper, :3]),
                               ('lower_reaction_N', arrays['body_f'][index, lower, :3]),
                               ('external_platen_work_J', arrays['work_J'][index, world]),
                               ('energy_J', series['elastic_energy_J'][index]),
                               ('min_volume_ratio', series['min_volume_ratio'][index]),
                               ('max_volume_ratio', series['max_volume_ratio'][index])]:
                close_array(f[key], value, 'Sparse physical scalar does not match actual substep:' + key, atol=1e-10)
            for key, axis in [('height_m', 2), ('width_x_m', 0), ('width_y_m', 1)]:
                close_array(f[key], float(np.ptp(arrays['node_q_m'][index, lo:hi, axis].astype(float))),
                            'Sparse specimen extent does not match actual substep:' + key, rtol=0, atol=1e-12)
        for frame in frames:
            r=(frame['frame']+1)*substeps-1
            for key,actual in [('legacy_upper_reaction_N',arrays['legacy_body_f'][r,upper,:3]),
                    ('corrected_private_upper_reaction_N',arrays['corrected_private_body_f'][r,upper,:3]),
                    ('legacy_external_platen_work_J',arrays['legacy_work_J'][r,world]),
                    ('corrected_private_external_platen_work_J',arrays['corrected_private_work_J'][r,world])]:
                close_array(frame[key],actual,'Sparse secondary sensor channel differs from retained actual data:'+key,rtol=0,atol=1e-12)
        hold = [f for f in frames if spec['hold_sample_window_s'][0] <= f['time_s'] <= spec['hold_sample_window_s'][1]]
        require(bool(hold), 'Actual declared hold window is empty')
        indices = [(f['frame'] + 1) * substeps - 1 for f in hold]
        energy = float(series['elastic_energy_J'][indices].mean())
        reaction = float(arrays['body_f'][indices, upper, 2].astype(float).mean())
        work = float(arrays['work_J'][indices[-1], world])
        mass = float(arrays['particle_mass_kg'][lo:hi].sum())
        mean_imbalance = float(np.linalg.norm(np.mean(arrays['body_f'][indices, upper, :3].astype(float)
            + arrays['body_f'][indices, lower, :3].astype(float), axis=0)) / max(abs(reaction), 1e-12))
        maximum_imbalance = float(np.max(np.abs(arrays['body_f'][indices, upper, 2].astype(float)
            + arrays['body_f'][indices, lower, 2].astype(float)) / np.maximum(np.abs(arrays['body_f'][indices, upper, 2]), 1e-12)))
        sparse_min = float(min(series['min_volume_ratio'][(f['frame'] + 1) * substeps - 1] for f in frames))
        minimum = float(series['min_volume_ratio'].min()); ratio = work / energy if energy > 0 else None
        acquisition = computed['all_substep_work_matches'] and computed['unsupported_nonvertex_contact_records'] == 0
        provider_valid = bool(sparse_min > .1 and energy > 0 and .8 < ratio < 1.2
            and abs(mass / job['mass_kg'] - 1) < 1e-5 and mean_imbalance <= .05 and acquisition
            and sensor['producer_projection']['all_declared_sensor_comparisons_verified'])
        accepted = bool(provider_valid and maximum_imbalance <= .05 and minimum > .1 and acquisition)
        for key, value in [('elastic_strain_energy_J', energy), ('hold_reaction_N', reaction),
            ('external_platen_work_J', work), ('min_volume_ratio', sparse_min), ('hold_force_imbalance', mean_imbalance)]:
            close_array(result[key], value, 'Batch scalar differs from independent actual acquisition:' + key, atol=1e-10)
        require(result.get('specimen_id') == job['specimen_id'] and result.get('provider') == 'newton_spatial_neo_hookean_v1'
            and result.get('dimensions_m') == job['dimensions_m'] and result.get('max_strain') == job['max_strain']
            and result.get('device') == 'cuda:0' and result.get('particle_count') == 216 and result.get('tetrahedron_count') == 625
            and result.get('within_declared_domain') is provider_valid, 'Provider identity or numerical result flag differs')
        summary = accounting['summary']
        require(summary.get('all_states_finite') is True
            and summary.get('all_substep_work_matches') is computed['all_substep_work_matches']
            and summary.get('unsupported_nonvertex_contact_records') == computed['unsupported_nonvertex_contact_records']
            and result['substep_accounting_summary'] == summary, 'Producer acquisition summary differs from raw data')
        for key, value in [('maximum_work_reconstruction_error_J', computed['maximum_work_reconstruction_error_J']),
            ('work_reconstruction_relative_max', computed['maximum_work_reconstruction_error_J'] /
                max(1e-9, float(np.max(np.abs(series['independent_external_work_J']))))),
            ('maximum_kinetic_energy_J', float(series['kinetic_energy_J'].max())),
            ('maximum_contact_penalty_potential_J', float(arrays['contact_potential_J'][:, world].max())),
            ('maximum_penetration_m', float(arrays['maximum_penetration_m'][:, world].max())),
            ('final_external_work_J', float(series['independent_external_work_J'][-1])),
            ('final_elastic_energy_J', float(series['elastic_energy_J'][-1])),
            ('final_kinetic_energy_J', float(series['kinetic_energy_J'][-1])),
            ('final_contact_penalty_potential_J', float(arrays['contact_potential_J'][-1, world])),
            ('final_unexplained_energy_residual_J', float(series['unexplained_energy_residual_J'][-1]))]:
            close_array(summary[key], value, 'Producer diagnostic summary differs from independent evidence:' + key, atol=1e-10)
        hold_end = int(np.flatnonzero((np.arange(n) + 1) * dt <= spec['hold_sample_window_s'][1] + 1e-9)[-1])
        detected = np.flatnonzero(np.abs(arrays['body_f'][:, upper, 2]) > .01)
        summaries.append(dict(world=world, specimen_id=job['specimen_id'], energy_J=energy,
            reaction_N=reaction, work_J=work, work_energy_ratio=ratio, minimum_J=minimum,
            force_imbalance=maximum_imbalance, accepted=accepted, substep_acquisition_verified=bool(acquisition),
            trace_sha256=digest(trace_path), accounting_sha256=digest(account_path),
            substep_state_sha256=batch['substep_state_artifact']['sha256'], actual_substeps=n,
            initial_contact_penalty_potential_J=computed['initial_contact_penalty_potential_J'],
            hold_end_kinetic_J=float(series['kinetic_energy_J'][hold_end]),
            hold_end_contact_potential_J=float(arrays['contact_potential_J'][hold_end, world]),
            hold_end_unexplained_energy_residual_J=float(series['unexplained_energy_residual_J'][hold_end]),
            first_detected_contact_time_s=float((int(detected[0]) + 1) * dt) if len(detected) else None,
            substep_summary=summary,
            maximum_kinetic_J=float(series['kinetic_energy_J'].max()),
            final_unexplained_energy_residual_J=float(series['unexplained_energy_residual_J'][-1])))
    require(batch.get('status') == ('passed' if all(r['within_declared_domain'] for r in batch['results'])
        else 'invalid_numerical_domain'), 'Batch status contradicts actual numerical acceptance')
    return dict(raw_integrity_verified=True, numerical_domain_accepted=all(w['accepted'] for w in summaries),
        worlds=summaries, raw_artifact_sha256=artifacts, sensor_assessment={
            k:v for k,v in sensor.items() if not k.startswith('independent_')},
        independent_sensor_path_verified=sensor['all_independent_sensor_checks_passed'])


def assess_acquisition_probe(root, probe, *, owner_record=None):
    """Reopen the complete actual 113 matrix, raw records and terminal lineage.

    ``status=passed`` certifies raw/source/projection integrity only. Sensor-law
    agreement and unchanged numerical acceptance are separate fields. Eligibility
    additionally requires the explicit exact terminal owner and its genuine
    preterminal host observation; no liveness is inferred from a receipt.
    """
    root=Path(root).resolve();probe=confined(probe,root/'reports')
    artifacts,checks,profiles={ },[],[]
    result=dict(schema_version=SCHEMA,status='failed_raw_integrity',raw_integrity_verified=False,
        outer_ownership_verified=False,preterminal_generation_and_cwd_verified=False,
        force_history_acquisition_qualified=False,independent_per_contact_law_reconstruction=False,
        qualified_protocol_ids=[],numerically_accepted_protocol_ids=[],per_protocol={},
        checks=checks,raw_artifact_sha256=artifacts,full_native_lab_qualified=False,
        material_empirically_validated=False,empirical_sensor_calibration_qualified=False,
        pure_sensor_only_cross_run_causal_claim=False,public_notify_may_change_effective_solve_history=True,
        scope=__doc__)
    def capture(path):
        path=confined(path,root);artifacts[str(path.relative_to(root))]=digest(path);return path
    def read(path):
        return json.loads(capture(path).read_bytes(),parse_constant=lambda value:(_ for _ in()).throw(ValueError('Nonfinite JSON:'+value)))
    def check(name,value):
        checks.append(dict(name=name,passed=bool(value)));require(value,name)
    try:
        admission=read(probe/'admission.json');saved=read(probe/'qualification.json')
        loaded=read(probe/'loaded-inputs.json');jobs=loaded['inputs']
        check('exact_predeclared_matrix_and_sensor_contract',
            admission.get('schema_version')=='native-contact-acquisition-probe-1'
            and admission.get('profiles')==[dict(substeps=s,iterations=i)for s,i in PROFILES]
            and admission.get('protocols')==[protocol_spec(p)for p in PROTOCOL_IDS]
            and admission.get('acceptance')==ACCEPTANCE and admission.get('runtime')==RUNTIME
            and admission.get('graph_capture_substeps')==2 and admission.get('fixed_contact_stiffness_N_per_m')==1e6
            and admission.get('physical_motion_changed_explicitly')is True
            and admission.get('material_contact_unchanged')is True and admission.get('all_initial_contact_work_retained')is True
            and admission.get('contact_record_capacity')==512 and admission.get('sensor_comparison_tolerances')==TOLERANCES
            and admission.get('same_state_sensor_channels')==['legacy_private_poststep_history','corrected_private_prestep_history','public_upstream_coupling']
            and admission.get('cross_run_sensor_only_causal_comparison')is False
            and admission.get('public_notify_may_change_effective_solve_history')is True
            and admission.get('state_replay_diagnostic_tolerances')==dict(node_position_atol_m=2e-7,body_pose_atol=2e-7))
        check('exact_loaded_physical_inputs',digest(probe/'loaded-inputs.json')==admission['input_batch_sha256']
            and loaded.get('runtime')==RUNTIME and len(jobs)==2 and len({j['specimen_id']for j in jobs})==2
            and all({k:j[k]for k in PARAMETERS}=={k:jobs[0][k]for k in PARAMETERS}for j in jobs))
        check('complete_current_and_retained_owned_sources',set(admission.get('source_sha256',{}))==SOURCES)
        for name,sha in sorted(admission['source_sha256'].items()):
            require(not Path(name).is_absolute() and '..'not in Path(name).parts,'Canonical owned source required')
            check('source:'+name,digest(capture(root/name))==sha==digest(capture(confined(probe/'sources'/name,probe/'sources'))))
        runtime=admission['runtime_source_sha256']
        check('five_actual_pinned_Newton_sources',len(runtime)==5 and {Path(p).name for p in runtime}==
            {'solver_vbd.py','rigid_vbd_kernels.py','vbd_coupling_kernels.py','particle_vbd_kernels.py','builder.py'}
            and all(name.startswith('vendor/IsaacLab-Arena/.venv/lib/python3.12/site-packages/newton/')and'..'not in Path(name).parts for name in runtime))
        for name,sha in sorted(runtime.items()):
            check('Newton_source:'+name,digest(capture(root/name))==sha==digest(capture(confined(probe/'runtime-sources'/name,probe/'runtime-sources'))))
        from .contact_acquisition_baseline_v1 import verify_protocol_baseline,observed_generation
        receipt=verify_protocol_baseline(root,probe,admission['baseline_prerequisite_sha256'])
        capture(probe/'baseline-prerequisite.json');capture(probe/'baseline-independent-assessment.json')
        check('typed_107_and_completed_112_retained_without_inheriting_sensor_or_numerical_success',
            receipt['baseline']==admission['baseline_probe'] and receipt['inherited_force_history_acquisition_qualified']is False
            and receipt['inherited_numerical_profile_qualified']is False and receipt['full_native_lab_qualified']is False)
        for item in receipt['artifacts']:
            capture(root/item['original_path']);capture(probe/item['copied_path'])
        original_baseline=confined(root/admission['baseline_probe'],root/'reports')
        check('baseline_used_identical_physical_input_bytes',digest(capture(original_baseline/'loaded-inputs.json'))==admission['input_batch_sha256'])
        lease=read(probe/'gpu-lease.json')
        check('actual_standard_coordinator_lease',lease.get('path')==str(root/'reports/.lab-gpu-owner.lock')
            and type(lease.get('holder_pid'))is int and lease['holder_pid']>0
            and type(lease.get('descriptor'))is int and lease['descriptor']>=0)
        expected_rows=[(p,s,i)for p in PROTOCOL_IDS for s,i in PROFILES]
        check('all_and_only_eight_ordered_workers',[(r['protocol_id'],r['substeps'],r['iterations'])for r in saved.get('protocol_profiles',[])]==expected_rows)
        native_python=str(root/'vendor/IsaacLab-Arena/.venv/bin/python')
        for row,(protocol,substeps,iterations)in zip(saved['protocol_profiles'],expected_rows):
            name=f'{protocol}-substeps-{substeps:02d}-iterations-{iterations:02d}'
            relative_owner=f'owned-workers/{name}/owner.json'
            check('worker_receipt:'+name,row.get('worker_receipt')==relative_owner and row.get('worker_sha256')==digest(capture(probe/relative_owner)))
            owner=read(probe/relative_owner)
            command=[native_python,'-X','faulthandler','-u',str(root/'scripts/probe_native_contact_acquisition_v1.py'),
                '--worker','--output',str(probe),'--protocol',protocol,'--substeps',str(substeps),'--iterations',str(iterations)]
            check('exact_clean_worker:'+name,owner.get('command')==command and owner.get('gpu_lease')==lease
                and owner.get('coordinator_pid')==lease['holder_pid'] and owner.get('status')=='exited'
                and owner.get('returncode')==0 and owner.get('stopped')is True and not owner.get('termination_signal')
                and not owner.get('interruption_signal') and type(owner.get('owned_pid'))is int and owner['owned_pid']>0
                and type(owner.get('owned_start_ticks'))is int and owner['owned_start_ticks']>0 and row.get('worker_clean_exit')is True)
            assessed=assess_acquisition_batch(probe/name,jobs,protocol,substeps,root=root)
            artifacts.update(assessed['raw_artifact_sha256']);batch=read(probe/name/'batch.json')
            check('fresh_sources_and_sensor_projection:'+name,all(sha==admission['source_sha256']['labenv/'+filename]
                for filename,sha in batch['source_sha256'].items())and row.get('force_path_comparison')==batch['force_path_comparison']
                and row.get('force_acquisition')==batch['force_acquisition'])
            check('both_worlds_projected:'+name,len(row.get('worlds',[]))==2)
            for actual,independent in zip(row['worlds'],assessed['worlds']):
                for key in ('specimen_id','accepted','substep_acquisition_verified','trace_sha256','accounting_sha256','substep_state_sha256','actual_substeps','first_detected_contact_time_s','substep_summary'):
                    check(f'projection:{name}:{independent["world"]}:{key}',actual.get(key)==independent[key])
                for key in ('energy_J','reaction_N','work_J','minimum_J','force_imbalance','hold_end_kinetic_J','hold_end_contact_potential_J','hold_end_unexplained_energy_residual_J'):
                    close_array(actual[key],independent[key],'Saved world scalar contradicts independently reconstructed actual substeps:'+key,atol=1e-10)
                if independent['work_energy_ratio']is not None:close_array(actual['work_energy_ratio'],independent['work_energy_ratio'],'Saved work/energy ratio changed')
            profiles.append(dict(protocol_id=protocol,substeps=substeps,iterations=iterations,worlds=assessed['worlds'],
                sensor_assessment=assessed['sensor_assessment'],independent_sensor_path_verified=assessed['independent_sensor_path_verified']))
        baseline_states=admission['baseline_states']
        check('all_eight_107_state_diagnostic_inputs',[(r['protocol_id'],r['substeps'],r['iterations'])for r in baseline_states]==expected_rows)
        state_comparisons=[]
        for item,(protocol,substeps,iterations)in zip(baseline_states,expected_rows):
            relative=f'{protocol}-substeps-{substeps:02d}-iterations-{iterations:02d}/substep-states.npz'
            original=original_baseline/relative;copy=probe/'prerequisite/tree'/original.relative_to(root)
            check('exact_old_state_identity:'+relative,item['original_path']==str(original.relative_to(root))
                and item['copied_path']==str(copy.relative_to(probe))and digest(capture(original))==digest(capture(copy))==item['sha256'])
            delta={}
            with np.load(copy,allow_pickle=False)as old,np.load(probe/relative,allow_pickle=False)as new:
                for key in ('node_q_m','node_qd_m_s','body_q','body_qd'):
                    a,b=old[key],new[key]
                    require(a.shape==b.shape and np.isfinite(a).all()and np.isfinite(b).all(),'Old/new diagnostic states malformed')
                    delta[key]=float(np.max(np.abs(a.astype(float)-b.astype(float))))
            state_comparisons.append(dict(protocol_id=protocol,substeps=substeps,iterations=iterations,maximum_absolute_state_changes=delta,
                positions_within_declared_diagnostic_tolerance=bool(delta['node_q_m']<=2e-7 and delta['body_q']<=2e-7),pure_sensor_only_cross_run_causal_claim=False))
        check('cross_run_state_diagnostic_reproduced_without_causal_overclaim',state_comparisons==saved.get('state_comparisons'))
        result['state_comparisons']=state_comparisons
        protocol_checks,producer_candidates,numerical_candidates={ },[],[]
        all_producer_sensors=all(r['sensor_assessment']['producer_projection']['all_declared_sensor_comparisons_verified']for r in profiles)
        all_independent_sensors=all(r['independent_sensor_path_verified']for r in profiles)
        for protocol in PROTOCOL_IDS:
            coarse,fine=[r for r in profiles if r['protocol_id']==protocol];gates={}
            for world in range(2):
                c,f=coarse['worlds'][world],fine['worlds'][world]
                gates[f'both_profiles_pass_unchanged_gates:world-{world}']=c['accepted']and f['accepted']
                for key in ('energy_J','reaction_N','work_J'):
                    gates[f'finest_pair_converges:world-{world}:{key}']=bool(f[key]!=0 and abs(c[key]/f[key]-1)<.02)
            protocol_checks[protocol]=gates
            if all(gates.values()):
                numerical_candidates.append(protocol)
                if all_producer_sensors:producer_candidates.append(protocol)
            result['per_protocol'][protocol]=dict(profiles=[coarse,fine],checks=gates,numerical_domain_accepted=all(gates.values()))
        check('all_saved_numerical_and_candidate_gates_independently_reproduced',saved.get('protocol_checks')==protocol_checks
            and saved.get('source_sha256')==admission['source_sha256']
            and saved.get('candidate_protocol_ids')==producer_candidates and saved.get('qualified_protocol_ids')==[]
            and saved.get('force_history_acquisition_qualified')is False and saved.get('full_native_lab_qualified')is False
            and saved.get('material_empirically_validated')is False and saved.get('status')==('passed'if producer_candidates else'failed_checks')
            and saved.get('run_state')=='completed'and saved.get('numerical_assessment')==('candidate_passed'if producer_candidates else'rejected')
            and saved.get('sources_unchanged')is True and saved.get('original_inputs_unchanged')is True
            and saved.get('checks')==dict(all_eight_isolated_workers_completed_cleanly=True,
                all_same_state_sensor_comparisons_verified=all_producer_sensors,
                typed_old_raw_baseline_retained_without_inheriting_force_qualification=True,sources_unchanged=True,original_inputs_unchanged=True))
        if owner_record is not None:
            owner_record=confined(owner_record,root/'reports');launch=read(owner_record)
            require(len(launch.get('jobs',[]))==1,'One exact outer113 supervisor required')
            job=launch['jobs'][0];command=job['command'];divider=command.index('--');child=command[divider+1:]
            require(all(type(job.get(key))is int and job[key]>0 for key in ('pid','start_ticks')),
                    'Positive exact outer supervisor generation required')
            prefix=[str(root/'vendor/IsaacLab/.venv/bin/python'),'-X','faulthandler','-u',str(root/'scripts/run_owned_command.py'),
                '--output',str(owner_record.parent/'command'),'--']
            require(command[:divider+1]==prefix and child[:5]==[native_python,'-X','faulthandler','-u',str(root/'scripts/probe_native_contact_acquisition_v1.py')],
                    'Actual outer113 command changed')
            options=child[5:];require(len(options)==12 and len(set(options[::2]))==6,'All-and-only explicit113 input/output/prerequisite flags required')
            options=dict(zip(options[::2],options[1::2]));review=receipt['independent_review']
            expected={'--input-batch':None,'--output':str(probe),'--baseline-probe':str(original_baseline),
                '--after-owner-record':str(root/receipt['owner_record']),'--baseline-review':str(root/review['folder']),
                '--baseline-review-owner':str(root/review['owner_record'])}
            require(set(options)==set(expected)and all(options[k]==v for k,v in expected.items()if v is not None),
                    'Actual113 arguments do not bind exact baseline/input/review')
            check('actual_input_bytes_bound_to_outer113_command',digest(capture(Path(options['--input-batch'])))==admission['input_batch_sha256'])
            terminal=read(owner_record.parent/'command/owner.json');proof=read(owner_record.parent/'preterminal-live-generations.json')
            check('exact_terminal_outer113_generation',terminal.get('command')==child and terminal.get('coordinator_pid')==job['pid']
                and terminal.get('owned_pid')==lease['holder_pid'] and terminal.get('status')=='exited'and terminal.get('stopped')is True
                and type(terminal.get('owned_start_ticks'))is int and terminal['owned_start_ticks']>0
                and terminal.get('returncode')==(0 if producer_candidates else 1)and not terminal.get('termination_signal')and not terminal.get('interruption_signal'))
            observed_generation(proof.get('supervisor'),job['pid'],job['start_ticks'],command,root)
            observed_generation(proof.get('child'),terminal['owned_pid'],terminal['owned_start_ticks'],child,root,parent_pid=job['pid'])
            snapshot=proof.get('child_owner_record',{})
            check('genuine_preterminal113_generation_argv_cwd_bound',snapshot.get('status')=='running'and snapshot.get('command')==child
                and snapshot.get('coordinator_pid')==job['pid'] and snapshot.get('owned_pid')==terminal['owned_pid']and snapshot.get('owned_start_ticks')==terminal['owned_start_ticks'])
            result.update(outer_ownership_verified=True,preterminal_generation_and_cwd_verified=True,owner_record=str(owner_record.relative_to(root)))
        for name in ('labenv/contact_acquisition_assessment_v1.py','labenv/contact_acquisition_law_assessment_v1.py'):
            capture(root/name)
        qualified=bool(all_independent_sensors and result['outer_ownership_verified'])
        result.update(status='passed',raw_integrity_verified=True,independent_per_contact_law_reconstruction=True,
            sensor_path_comparison_verified=all_independent_sensors,force_history_acquisition_qualified=qualified,
            numerically_accepted_protocol_ids=numerical_candidates,qualified_protocol_ids=numerical_candidates if qualified else [])
    except (OSError,ValueError,KeyError,TypeError,IndexError,ZeroDivisionError)as exc:
        result.update(error=repr(exc),qualified_protocol_ids=[],force_history_acquisition_qualified=False)
    return result


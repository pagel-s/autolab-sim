"""Read-only descriptive analysis of actual135; no new SDK import or step."""
from pathlib import Path
import hashlib
import json
import re
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent
PROBE = ROOT / 'reports/native-contact-conditioning-cpu-001'
REVIEW = ROOT / 'reports/native-contact-conditioning-cpu-independent-review-001'
pins = {}


def sha(path):
    with Path(path).open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def pin(path):
    pins[str(path.relative_to(ROOT))] = sha(path)
    return path


def read(path):
    return json.loads(pin(path).read_text())


def load(path):
    with np.load(pin(path), allow_pickle=False) as a:
        return {name: a[name] for name in a.files}


review = read(REVIEW / 'review.json')
assert review['status'] == 'passed_retained_diagnostic_evidence' and review['check_count'] == 378
assert all(item['passed'] is True for item in review['checks'])
assert all(sha(ROOT / name) == value for name, value in review['input_sha256'].items())
terminal = read(REVIEW / 'postterminal-review.json')
assert terminal['status'] == 'passed'
assert all(sha(ROOT / name) == value for name, value in terminal['input_sha256'].items())
host = read(OUT / 'postterminal-host.json')
assert host['no_owned_generation_running'] is True
aggregate = read(PROBE / 'qualification.json')
assert aggregate['diagnostic_capture_complete'] is True
assert aggregate['solver_step_invocations_issued'] == aggregate['actual_solver_step_calls'] == 6
results = {}
for label in ('alpha-1', 'alpha-0p5', 'alpha-0p25'):
    folder = PROBE / label
    q = read(folder / 'qualification.json')
    model = load(folder / 'actual-model.npz')
    assert q['actual_solver_step_calls'] == q['solver_step_invocations_issued'] == 2
    assert q['original_particle_iteration_calls'] == 192
    assert q['numerical_underrelaxation_stage_calls'] == (0 if label == 'alpha-1' else 192)
    assert label != 'alpha-1' or q['reference_factor1_bit_parity_complete'] is True
    def depths(raw, positions):
        index = raw['contact_indices'][:, 0]
        shapes = raw['contact_shape']
        bodies = model['shape_body'][shapes]
        assert np.all(raw['body_q'][:, 3:] == [0., 0., 0., 1.])
        assert np.all(raw['contact_normal'][:, :2] == 0.)
        point = np.add(raw['body_q'][bodies, :3], raw['contact_body_pos'], dtype=np.float32)
        distance = np.sum(raw['contact_normal'] * np.subtract(positions[index], point, dtype=np.float32), axis=1, dtype=np.float32)
        d = -np.subtract(np.subtract(distance, model['particle_radius'][index], dtype=np.float32), model['shape_margin'][shapes], dtype=np.float32)
        return d, bodies
    rows = []
    for sample in q['samples']:
        if sample['step'] != 1:
            continue
        raw = load(folder / sample['path'])
        before, bodies = depths(raw, raw['original_q_before_m'])
        unrelaxed, _ = depths(raw, raw['original_q_after_m'])
        after, _ = depths(raw, raw['relaxed_q_m'])
        upper = bodies == 1
        rows.append(dict(iteration=sample['iteration'], **sample['metrics'],
            upper_contacts=int(upper.sum()), upper_active_before=int(np.count_nonzero(before[upper] > 0)),
            upper_active_after_original=int(np.count_nonzero(unrelaxed[upper] > 0)),
            upper_active_after_applied=int(np.count_nonzero(after[upper] > 0)),
            active_to_inactive_applied=int(np.count_nonzero(upper & (before > 0) & (after <= 0))),
            inactive_to_active_applied=int(np.count_nonzero(upper & (before <= 0) & (after > 0))),
            active_status_changed_by_relaxation=int(np.count_nonzero(upper & ((unrelaxed > 0) != (after > 0))))))
    step0 = load(folder / 'actual-step-0.npz'); step1 = load(folder / 'actual-step-1.npz')
    last = load(folder / 'step-1-iteration-095.npz')
    first = load(folder / 'step-0-iteration-000.npz')
    tets = model['tetrahedra']; rest_inverse = model['tet_poses'].astype(float)
    volume = 1. / (6. * np.linalg.det(rest_inverse))
    mu, lam = model['tet_materials'][:, :2].astype(float).T
    def U(positions):
        p = positions.astype(float)[tets]
        F = np.stack([p[:, i] - p[:, 0] for i in (1, 2, 3)], axis=2) @ rest_inverse
        J = np.linalg.det(F)
        return float(np.dot(volume, .5 * mu * (np.sum(F * F, axis=(1, 2)) - 3.) - mu * (J - 1.) + .5 * (lam + mu) * (J - 1.) ** 2))
    def K(velocity):
        return float(.5 * np.sum(model['particle_mass'].astype(float)[:, None] * velocity.astype(float) ** 2))
    def V(raw, positions):
        d, _ = depths(raw, positions)
        return float(.5 * np.sum(raw['body_particle_contact_penalty_k'].astype(float) * np.maximum(d.astype(float), 0.) ** 2))
    initial = dict(elastic_J=U(step0['input_q_m']), kinetic_J=K(step0['input_qd_m_s']), contact_J=V(first, step0['input_q_m']))
    final = dict(elastic_J=U(step1['output_q_m']), kinetic_J=K(step1['output_qd_m_s']), contact_J=V(last, step1['output_q_m']))
    dx = step1['output_body_q'][:, :3].astype(float) - step0['output_body_q'][:, :3].astype(float)
    work = float(-.5 * np.sum((step0['public_wrench'][:, :3].astype(float) + step1['public_wrench'][:, :3].astype(float)) * dx))
    storage_change = sum(final.values()) - sum(initial.values())
    log = pin(PROBE / f'owner-{label}/stdout-stderr.log').read_text()
    load_s = sum(float(x) / 1000 for x in re.findall(r'took ([0-9.]+) ms', log))
    time0 = (folder / 'original-step-1-iteration-000.npz').stat().st_mtime_ns
    time1 = (folder / 'actual-step-1.npz').stat().st_mtime_ns
    results[label] = dict(factor=q['factor'], iterations=rows,
        final=rows[-1], reference132_bit_parity=q['reference_factor1_bit_parity_complete'],
        upper_public_reaction_N=float(step1['public_wrench'][1, 2]),
        lower_public_reaction_N=float(step1['public_wrench'][0, 2]),
        initial_energy=initial, final_energy=final,
        local_endpoint_quadrature_external_work_J=work,
        local_total_storage_change_J=storage_change,
        local_work_minus_storage_change_J=work - storage_change,
        local_work_scope='Two-step checkpoint-start endpoint quadrature only; no within-iteration force/work or measured dissipation; no full-protocol acceptance inferred',
        wall_seconds=q['wall_seconds'], sum_reported_module_load_seconds=load_s,
        warm_step_artifact_write_interval_s=(time1 - time0) / 1e9,
        warm_step_interval_scope='Filesystem write interval includes96iterations plus9observer/raw-dump stages, not a measured bare solver timestep',
        maximum_priming_drift_m=q['steps'][0]['maximum_nodal_drift_from_107_checkpoint_m'])
baseline = results['alpha-1']['final']
for result in results.values():
    result['final_residual_ratio_to_factor1'] = result['final']['fixed_state_z_residual_RMS_N'] / baseline['fixed_state_z_residual_RMS_N']
    result['final_update_ratio_to_factor1'] = result['final']['maximum_actual_iteration_update_m'] / baseline['maximum_actual_iteration_update_m']
result = dict(schema_version='native-contact-conditioning-descriptive-1', status='completed_descriptive_analysis',
    independent_review_path=str((REVIEW / 'review.json').relative_to(ROOT)), independent_review_checks=378,
    independent_terminal_checks=terminal['check_count'], input_sha256=pins, cases=results,
    actual_prior_SDK_calls=6, new_SDK_calls=0, GPU_used=False,
    force_acquisition_qualified=False, numerical_profile_qualified=False,
    full_native_lab_qualified=False, causal_explanation_qualified=False,
    scope='Reconstruction and descriptive interpretation of the actual independent378-check reviewed matrix; this analysis is not a second independent law audit')
(OUT / 'assessment.json').write_text(json.dumps(result, indent=2, allow_nan=False) + '\n')
for label, value in results.items():
    print(label, 'RMS', value['final']['fixed_state_z_residual_RMS_N'], 'update_um', value['final']['maximum_actual_iteration_update_m'] * 1e6,
          'flips', value['final']['active_to_inactive_applied'], value['final']['inactive_to_active_applied'],
          'work_J', value['local_endpoint_quadrature_external_work_J'], 'storage_delta_J', value['local_total_storage_change_J'])

"""Independent retained135 method/arithmetic/ownership review; no SDK execution."""
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / 'vendor/IsaacLab/.venv/lib/python3.12/site-packages'))
import numpy as np

RUN = ROOT / 'reports/native-contact-conditioning-cpu-001'
OWNER = ROOT / 'reports/development-owned-qualification-135'
REF = ROOT / 'reports/native-contact-stationarity-cpu-001/public_notify'
BASE = ROOT / 'reports/native-contact-protocol-probe-001/original-linear-substeps-64-iterations-96'
DT = 1.0 / 3840
FACTORS = {'alpha-1': 1.0, 'alpha-0p5': .5, 'alpha-0p25': .25}
ITS = (0, 1, 3, 7, 15, 31, 47, 63, 95)
checks, inputs, summaries = [], {}, {}


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def pin(path):
    path = Path(path)
    inputs[str(path.relative_to(ROOT))] = sha(path)
    return path


def read(path):
    return json.loads(pin(path).read_text())


def arrays(path):
    with np.load(pin(path), allow_pickle=False) as z:
        return {name: z[name].copy() for name in z.files}


def check(name, passed):
    checks.append(dict(name=name, passed=bool(passed)))


def close(a, b):
    return np.allclose(a, b, rtol=1e-9, atol=1e-12, equal_nan=False)


def clean(row):
    return row['status'] == 'exited' and type(row['returncode']) is int and row['returncode'] == 0 and row['stopped'] is True and row.get('interruption_signal') is None and row.get('termination_signal') is None and not row.get('forced_kill')


def within(when, life):
    return datetime.fromisoformat(life['started_utc']) <= datetime.fromisoformat(when) <= datetime.fromisoformat(life['finished_utc'])


def generation(row, pid, ticks, command, parent, env):
    a = row['stat_before'].rsplit(')', 1)[1].split()
    b = row['stat_after'].rsplit(')', 1)[1].split()
    return row['pid'] == pid and row['start_ticks'] == ticks == int(a[19]) == int(b[19]) and row['ppid'] == parent == int(a[1]) == int(b[1]) and a[0] not in ('Z', 'X', 'x') and b[0] not in ('Z', 'X', 'x') and row['argv'] == command and row['cwd'] == str(ROOT) and row['environment'] == env


aggregate = read(RUN / 'qualification.json')
admission = read(RUN / 'admission.json')
launch = read(OWNER / 'launch.json')
outer = read(OWNER / 'command/owner.json')
proof = read(OWNER / 'preterminal-live-generations.json')
gate = read(ROOT / 'reports/software-qualification-166/qualification.json')
runtime_gate = read(ROOT / 'reports/python-runtime-full-assessment-003/assessment.json')
source_review = read(ROOT / 'reports/native-contact-relaxation-cpu-independent-source-review-001/review.json')
reference_review = read(ROOT / 'reports/native-contact-stationarity-cpu-independent-review-002/review.json')
reference_terminal = read(ROOT / 'reports/native-contact-stationarity-cpu-independent-review-002/postterminal-review.json')
ref_model = arrays(REF / 'actual-model.npz')
baseline = arrays(BASE / 'substep-states.npz')
check('exact_predeclared_matrix6issued6returned_calls', aggregate['status'] == 'completed_diagnostic_unqualified' and aggregate['diagnostic_capture_complete'] is True and aggregate['actual_solver_step_calls'] == aggregate['solver_step_invocations_issued'] == aggregate['physical_step_budget'] == 6 and admission['factors'] == [1., .5, .25] and admission['labels'] == list(FACTORS))
check('all_physical_and_causal_qualification_flags_false', all(aggregate[key] is False for key in ('force_acquisition_qualified', 'numerical_profile_qualified', 'full_native_lab_qualified', 'causal_explanation_qualified')))
check('software166_before135_and_all873sources_still_exact', runtime_gate['finished_unix'] < datetime.fromisoformat(launch['created_utc']).timestamp() and gate['status'] == 'passed' and gate['test_count'] == 1235 and all(sha(ROOT / path) == value for path, value in gate['source_sha256'].items()))
check('source_final5_current_bytes_exact', all(sha(ROOT / path) == value for path, value in source_review['reviewed_source_final_hashes'].items()))
check('coordinator_source_input_copies_exact', all(sha(ROOT / path) == value == sha(RUN / 'sources' / path) for path, value in aggregate['source_sha256'].items()) and all(sha(ROOT / path) == value == sha(RUN / 'frozen' / path) for path, value in aggregate['input_sha256'].items()))
check('actual132_independent_reference_readsets_bound', reference_review['status'] == 'passed_retained_diagnostic_evidence' and all(row['passed'] is True for row in reference_review['checks']) and all(aggregate['input_sha256'].get(path) == value for path, value in reference_review['input_sha256'].items()) and reference_terminal['status'] == 'passed' and reference_terminal['recorded_host_absence_reproduced'] is True and all(aggregate['input_sha256'].get(path) == value for path, value in reference_terminal['input_sha256'].items()))
check('outer_terminal_and_in_lifetime_host_generation', clean(outer) and within(proof['observed_utc'], outer) and generation(proof['child'], outer['owned_pid'], outer['owned_start_ticks'], outer['command'], outer['coordinator_pid'], launch['environment']) and generation(proof['supervisor'], launch['jobs'][0]['pid'], launch['jobs'][0]['start_ticks'], launch['jobs'][0]['command'], proof['supervisor']['ppid'], launch['environment']))

for label, factor in FACTORS.items():
    folder = RUN / label
    q = read(folder / 'qualification.json')
    life = read(RUN / ('owner-' + label) / 'owner.json')
    host = read(OWNER / ('preterminal-' + label + '-generations.json'))
    constructed = read(OWNER / ('after-construction-' + label + '-host.json'))
    model = arrays(folder / 'actual-model.npz')
    check(label + '_original_case_and_complete_counters', sha(folder / 'qualification.json') == aggregate['case_qualification_sha256'][label] and q['status'] == 'completed_diagnostic_unqualified' and q['factor'] == factor and q['actual_solver_step_calls'] == q['solver_step_invocations_issued'] == 2 and q['pending_solver_step_index'] is None and q['original_particle_iteration_calls'] == 192 and q['numerical_underrelaxation_stage_calls'] == (0 if factor == 1 else 192) and len(q['samples']) == len(q['original_iteration_artifacts']) == 18 and {(x['step'], x['iteration']) for x in q['samples']} == {(step, it) for step in (0, 1) for it in ITS} and q['source_and_input_bytes_unchanged'] is True)
    check(label + '_clean_worker_nested_and_raw_live_receipt_agrees', clean(life) and life['coordinator_pid'] == outer['owned_pid'] and within(host['observed_utc'], life) and within(host['observed_utc'], outer) and generation(host['worker'], life['owned_pid'], life['owned_start_ticks'], life['command'], outer['owned_pid'], launch['environment']) and generation(host['coordinator'], outer['owned_pid'], outer['owned_start_ticks'], outer['command'], outer['coordinator_pid'], launch['environment']) and all(host['running_owner'][key] == life[key] for key in ('coordinator_pid', 'command', 'started_utc', 'owned_pid', 'owned_start_ticks')))
    check(label + '_afterconstruction_host_maps_bind_actual_runtime', generation(constructed, life['owned_pid'], life['owned_start_ticks'], life['command'], outer['owned_pid'], launch['environment']) and within(constructed['observed_utc_start'], life) and within(constructed['observed_utc_end'], life) and q['runtime']['executable'] in constructed['maps'])
    check(label + '_exact_current_copied_sources_and_runtime_bytes', all(sha(ROOT / path) == value == sha(folder / 'sources' / path) for path, value in q['source_sha256'].items()) and all(sha(path) == value for path, value in q['runtime']['runtime_file_sha256'].items()) and q['runtime']['runtime_file_sha256'][q['runtime']['executable']] == runtime_gate['runtime_sha256'])
    check(label + '_model_bitidentical_to132_reference_and_source_material', set(model) == set(ref_model) and all(np.array_equal(value, ref_model[key]) for key, value in model.items()) and np.array_equal(model['particle_mass'], baseline['particle_mass_kg'][:216]) and np.all(model['particle_flags'] == 1) and np.all(model['body_flags'] == 2) and np.all(model['gravity'] == 0))
    check(label + '_scope_no_physics_qualification_or_originalhistory_claim', q['iteration_method_changed'] is (factor != 1) and all(q[key] is False for key in ('force_acquisition_qualified', 'numerical_profile_qualified', 'full_native_lab_qualified', 'causal_explanation_qualified', 'original_solver_internal_history_restored', 'extra_observer_kernels_write_solver_inputs', 'gpu_used')))
    original_entries = {(item['step'], item['iteration']): item for item in q['original_iteration_artifacts']}
    sample_arrays, rows = {}, []
    for sample in q['samples']:
        tag = f"{label}_step{sample['step']}_iteration{sample['iteration']}"
        raw = arrays(folder / sample['path'])
        derived = arrays(folder / sample['derived_artifact']['path'])
        entry = original_entries[(sample['step'], sample['iteration'])]
        original = arrays(folder / entry['path'])
        check(tag + '_all3_artifact_hashes_raw_original_and_derived', sha(folder / sample['path']) == sample['sha256'] and sha(folder / sample['derived_artifact']['path']) == sample['derived_artifact']['sha256'] and sha(folder / entry['path']) == entry['sha256'] and all(np.array_equal(value, raw[key]) for key, value in original.items()))
        check(tag + '_finite_vertex_contact_inputs_and_all_guards', all(np.isfinite(value).all() for value in raw.values()) and int(raw['contact_count']) == len(raw['contact_indices']) == len(raw['contact_shape']) <= 512 and np.all(raw['contact_indices'][:, 1:] == -1) and np.all((raw['contact_indices'][:, 0] >= 0) & (raw['contact_indices'][:, 0] < 216)) and np.allclose(raw['body_particle_contact_material_ke'], 1e6) and np.allclose(raw['body_particle_contact_material_kd'], .001) and np.allclose(raw['body_particle_contact_material_mu'], .05) and sample['observer_solver_input_write_guard_passed'] is True and sample['changed_guard_names'] == sample['numerical_stage_undeclared_changed_guard_names'] == [] and not np.any(raw['input_particle_force_N']))
        d0, d1, base = raw['displacement_before_m'], raw['original_displacement_after_m'], raw['collision_reference_m']
        expected_d = d1 if factor == 1 else np.add(d0, np.multiply(np.float32(factor), np.subtract(d1, d0, dtype=np.float32), dtype=np.float32), dtype=np.float32)
        check(tag + '_independent_coherent_float32_method_exact', all(raw[name].dtype == np.float32 for name in ('original_q_before_m', 'original_q_after_m', 'relaxed_q_m', 'displacement_before_m', 'original_displacement_after_m', 'relaxed_displacement_m', 'collision_reference_m', 'state_out_q_m')) and np.array_equal(raw['original_q_before_m'], np.add(base, d0, dtype=np.float32)) and np.array_equal(raw['original_q_after_m'], np.add(base, d1, dtype=np.float32)) and np.array_equal(raw['relaxed_displacement_m'], expected_d) and np.array_equal(raw['relaxed_q_m'], np.add(base, expected_d, dtype=np.float32)) and np.array_equal(raw['state_out_q_m'], raw['relaxed_q_m']))
        guard_map = {'body_q': 'body_q', 'body_qd': 'body_qd', 'body_history': 'body_history', 'particle_anchor': 'previous_m', 'inertia': 'inertia_m', 'forces': 'native_staggered_contact_buffer_N', 'hessians': 'native_staggered_contact_hessian_N_m'}
        check(tag + '_deliberate_stage_preserves_undeclared_buffers', all(np.array_equal(raw['guard_' + key], raw[value]) for key, value in guard_map.items()) and np.array_equal(raw['guard_penalty'][:int(raw['contact_count'])], raw['body_particle_contact_penalty_k']))
        if factor == 1:
            reference = arrays(REF / sample['path'])
            check(tag + '_literal_noop_and_all132_original_raw_fields_bitexact', np.array_equal(raw['relaxed_q_m'], raw['original_q_after_m']) and np.array_equal(raw['relaxed_displacement_m'], d1) and all(np.array_equal(value, raw[key]) for key, value in reference.items()))
        q0, q1, inertia_target, damped, elastic, contact = [raw[key].astype(float) for key in ('q_before_m', 'q_after_m', 'inertia_m', 'damped_elastic_N', 'elastic_N', 'contact_N')]
        mass = raw['mass_kg']
        inertia = mass[:, None] * (inertia_target - q1) / DT ** 2
        damping = damped - elastic
        residual = inertia + damped + contact
        delta = q1 - q0
        H = raw['damped_hessian_N_m'].astype(float) + raw['contact_hessian_N_m'].astype(float) + mass[:, None, None] / DT ** 2 * np.eye(3)
        eigen = np.linalg.eigvalsh((H + H.swapaxes(1, 2)) / 2)
        hypothetical = np.linalg.solve(H, residual[..., None])[..., 0]
        metrics = dict(maximum_actual_iteration_update_m=np.linalg.norm(delta, axis=1).max(), iteration_update_l2_m=np.linalg.norm(delta), fixed_state_z_residual_RMS_N=np.sqrt(np.mean(residual[:, 2] ** 2)), fixed_state_maximum_residual_N=np.linalg.norm(residual, axis=1).max(), fixed_state_residual_l2_N=np.linalg.norm(residual), fixed_state_z_residual_sum_N=residual[:, 2].sum(), fixed_state_contact_z_sum_N=contact[:, 2].sum(), fixed_state_elastic_z_sum_N=elastic[:, 2].sum(), fixed_state_damping_z_sum_N=damping[:, 2].sum(), fixed_state_inertia_z_sum_N=inertia[:, 2].sum(), fixed_state_block_Newton_update_max_m=np.linalg.norm(hypothetical, axis=1).max(), minimum_fixed_state_block_eigenvalue_N_m=eigen.min(), maximum_fixed_state_block_condition=(eigen[:, -1] / eigen[:, 0]).max())
        check(tag + '_independent_scalar_and_derived_arithmetic', np.all(eigen > 0) and all(close(value, sample['metrics'][key]) for key, value in metrics.items()) and all(close(value, derived[key]) for key, value in dict(inertia_N=inertia, material_damping_N=damping, fixed_state_residual_N=residual, measured_iteration_update_m=delta, unapplied_fixed_state_block_Newton_update_m=hypothetical).items()))
        check(tag + '_residual_colourtime_and_hypothetical_scope_false', sample['actual_native_color_time_rhs_retained'] is False and all(sample['metrics'][key] is False for key in ('residual_is_native_color_time_rhs', 'force_or_protocol_qualified', 'hypothetical_update_applied')))
        sample_arrays[(sample['step'], sample['iteration'])] = raw
        if sample['step'] == 1:
            rows.append(dict(iteration=sample['iteration'], maximum_update_um=float(metrics['maximum_actual_iteration_update_m'] * 1e6), frozen_z_residual_RMS_N=float(metrics['fixed_state_z_residual_RMS_N']), frozen_z_residual_sum_N=float(metrics['fixed_state_z_residual_sum_N'])))
    for step in q['steps']:
        raw = arrays(folder / step['path'])
        last = sample_arrays[(step['step'], 95)]
        check(label + '_step' + str(step['step']) + '_actual_state_lineage_and_public_harvest', sha(folder / step['path']) == step['sha256'] and np.array_equal(raw['output_q_m'], last['q_after_m']) and np.array_equal(raw['actual_consumed_body_history'], last['body_history']) and np.array_equal(raw['input_body_q'], baseline['body_q'][1689 if step['step'] == 0 else 1690, :2]) and np.array_equal(raw['public_wrench'], raw['corrected_consumed_history_wrench']) and close(np.abs(raw['corrected_consumed_history_wrench'] - raw['legacy_postfinalize_wrench']).max(), step['corrected_legacy_maximum_wrench_difference']))
        if factor == 1:
            reference = arrays(REF / step['path'])
            check(label + '_step' + str(step['step']) + '_all132_step_fields_bitexact', all(np.array_equal(value, raw[key]) for key, value in reference.items()))
    summaries[label] = dict(factor=factor, iteration_method_changed=factor != 1, driven_samples=rows, final=rows[-1], source_count=len(q['source_sha256']), runtime_file_count=len(q['runtime']['runtime_file_sha256']))
    check(label + '_reported_factor1_parity_semantics', q['reference_factor1_bit_parity_complete'] is (factor == 1))

pin(Path(__file__))
result = dict(schema_version='native-contact-conditioning-cpu-independent-retained-review-1', reviewed_utc=datetime.now(timezone.utc).isoformat(), status='passed_retained_diagnostic_evidence' if all(row['passed'] for row in checks) else 'failed', checks=checks, check_count=len(checks), input_sha256=inputs, summaries=summaries, tolerance=dict(relative=1e-9, absolute=1e-12), interpretation='At this fresh CPU checkpoint-start fixture, smaller predeclared factors reduce the measured final-iteration update and simultaneous frozen-state residual. Alpha1 reproduces every132 original sampled field and step output bitwise. Factors below1 explicitly change the numerical iteration, including priming evolution; these local results do not qualify the original full protocol, prove its crash/failure cause, establish work/energy closure or physical accuracy.', exact107_replay=False, original_protocol_failure_retained=True, force_acquisition_qualified=False, numerical_profile_qualified=False, full_native_lab_qualified=False, causal_explanation_qualified=False, scientific_qualification=False, physical_qualification=False, sdk_solver_steps_performed_by_review=0)
with (OUT / 'review.json').open('x') as stream:
    stream.write(json.dumps(result, indent=2, allow_nan=False) + '\n')
print(json.dumps(dict(status=result['status'], check_count=len(checks), failed=[row['name'] for row in checks if not row['passed']], final={key: value['final'] for key, value in summaries.items()}), allow_nan=False))

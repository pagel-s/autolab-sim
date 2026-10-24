"""Independent retained-array arithmetic/ownership review; no SDK execution."""
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / 'vendor/IsaacLab/.venv/lib/python3.12/site-packages'))
import numpy as np

RUN = ROOT / 'reports/native-contact-stationarity-cpu-001'
OWNER = ROOT / 'reports/development-owned-qualification-132'
BASE = ROOT / 'reports/native-contact-protocol-probe-001/original-linear-substeps-64-iterations-96'
checks, inputs, summaries, comparisons = [], {}, {}, []
DT = 1.0 / 3840
SELECTED = (0, 1, 3, 7, 15, 31, 47, 63, 95)


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def pin(path):
    path = Path(path)
    inputs[str(path.relative_to(ROOT))] = sha(path)
    return path


def load(path):
    return json.loads(pin(path).read_text())


def arrays(path):
    with np.load(pin(path), allow_pickle=False) as z:
        return {name: z[name].copy() for name in z.files}


def check(name, value):
    checks.append(dict(name=name, passed=bool(value)))


def near(actual, expected):
    return np.allclose(actual, expected, rtol=1e-9, atol=1e-12, equal_nan=False)


def clean(life):
    return (life['status'] == 'exited' and type(life['returncode']) is int
            and life['returncode'] == 0 and life['stopped'] is True
            and life.get('termination_signal') is None
            and life.get('interruption_signal') is None and not life.get('forced_kill'))


def within(observed, life):
    return datetime.fromisoformat(life['started_utc']) <= datetime.fromisoformat(observed) <= datetime.fromisoformat(life['finished_utc'])


def generation(row, pid, ticks, command, parent, environment):
    before = row['stat_before'].rsplit(')', 1)[1].split()
    after = row['stat_after'].rsplit(')', 1)[1].split()
    return (row['pid'] == pid and row['start_ticks'] == ticks == int(before[19]) == int(after[19])
            and row['ppid'] == parent == int(before[1]) == int(after[1])
            and before[0] not in ('Z', 'X', 'x') and after[0] not in ('Z', 'X', 'x')
            and row['argv'] == command and row['cwd'] == str(ROOT)
            and row['environment'] == environment)


pin(Path(__file__))
prior_attempt = load(ROOT / 'reports/native-contact-stationarity-cpu-independent-review-001/review.json')
aggregate = load(RUN / 'qualification.json')
admission = load(RUN / 'admission.json')
launch = load(OWNER / 'launch.json')
outer = load(OWNER / 'command/owner.json')
outer_proof = load(OWNER / 'preterminal-live-generations.json')
gate = load(ROOT / 'reports/software-qualification-165/qualification.json')
runtime_gate = load(ROOT / 'reports/python-runtime-full-assessment-002/assessment.json')
source_review = load(ROOT / 'reports/native-contact-stationarity-cpu-independent-source-review-001/review.json')
original_review = load(ROOT / 'reports/native-contact-protocol-independent-review-001/assessment.json')
batch = load(BASE / 'batch.json')
baseline = arrays(BASE / 'substep-states.npz')
check('aggregate_completed4calls_with_all_physics_claims_false', aggregate['status'] == 'completed_diagnostic_unqualified' and aggregate['diagnostic_capture_complete'] is True and aggregate['actual_solver_step_calls'] == aggregate['physical_step_budget'] == 4 and all(aggregate[key] is False for key in ('force_acquisition_qualified', 'numerical_profile_qualified', 'full_native_lab_qualified', 'causal_explanation_qualified')))
check('gate165_clean_and_before132_launch', gate['status'] == 'passed' and gate['test_count'] == 1204 and all(gate[key] == 0 for key in ('failures', 'errors', 'skipped')) and runtime_gate['finished_unix'] < datetime.fromisoformat(launch['created_utc']).timestamp())
check('source_final_six_reviewed_bytes_unchanged', all(sha(ROOT / path) == value for path, value in source_review['reviewed_source_final_hashes'].items()))
check('aggregate_source_copies_and_inputs_exact', all(sha(ROOT / path) == value == sha(RUN / 'sources' / path) for path, value in aggregate['source_sha256'].items()) and all(sha(ROOT / path) == value == sha(RUN / 'frozen' / path) for path, value in aggregate['input_sha256'].items()))
check('baseline_exactly_bound_to112_and_batch', all(original_review['raw_artifact_sha256'][str(path.relative_to(ROOT))] == sha(path) for path in (BASE / 'batch.json', BASE / 'substep-states.npz')) and batch['substep_state_artifact']['sha256'] == sha(BASE / 'substep-states.npz'))
check('exact1689to1690_original_contact_boundary', np.flatnonzero(baseline['body_f'][:, 1, 2] > .01)[0] == 1690 and baseline['body_f'][1689, 1, 2] == 0)
check('outer_clean_exact_owned_generation', clean(outer) and outer['coordinator_pid'] == launch['jobs'][0]['pid'] and generation(outer_proof['supervisor'], launch['jobs'][0]['pid'], launch['jobs'][0]['start_ticks'], launch['jobs'][0]['command'], outer_proof['supervisor']['ppid'], launch['environment']))
case_arrays = {}
for mode in ('legacy', 'public_notify'):
    folder = RUN / mode
    report = load(folder / 'qualification.json')
    life = load(RUN / ('owner-' + mode) / 'owner.json')
    proof = load(OWNER / ('preterminal-' + mode + '-generations.json'))
    model = arrays(folder / 'actual-model.npz')
    check(mode + '_original_receipt_and_complete2calls18samples', sha(folder / 'qualification.json') == aggregate['case_qualification_sha256'][mode] and report['status'] == 'completed_diagnostic_unqualified' and report['actual_solver_step_calls'] == report['physical_step_budget'] == 2 and len(report['samples']) == 18 and {(x['step'], x['iteration']) for x in report['samples']} == {(step, iteration) for step in (0, 1) for iteration in SELECTED} and report['source_and_input_bytes_unchanged'] is True)
    check(mode + '_clean_worker_and_observation_inside_terminal_lifetimes', clean(life) and life['coordinator_pid'] == outer['owned_pid'] and within(proof['observed_utc'], life) and within(proof['observed_utc'], outer) and generation(proof['worker'], life['owned_pid'], life['owned_start_ticks'], life['command'], outer['owned_pid'], launch['environment']) and generation(proof['coordinator'], outer['owned_pid'], outer['owned_start_ticks'], outer['command'], outer['coordinator_pid'], launch['environment']))
    check(mode + '_live_receipt_matches_terminal', all(proof['running_owner'][key] == life[key] for key in ('coordinator_pid', 'command', 'started_utc', 'owned_pid', 'owned_start_ticks')) and proof['running_owner']['status'] == 'running')
    check(mode + '_sources_copies_and_runtime_binaries_exact', all(sha(ROOT / path) == value == sha(folder / 'sources' / path) for path, value in report['source_sha256'].items()) and all(sha(path) == value for path, value in report['runtime']['runtime_file_sha256'].items()))
    check(mode + '_declared_native_runtime_unchanged_cpu_scope', report['runtime']['versions'] == {'newton': '1.5.2', 'warp-lang': '1.16.0', 'numpy': '2.3.1'} and report['runtime']['executable'] == runtime_gate['command'][0] and report['runtime']['runtime_file_sha256'][report['runtime']['executable']] == runtime_gate['runtime_sha256'] and report['runtime']['CUDA_VISIBLE_DEVICES'] == '' and report['runtime']['PYTHONNOUSERSITE'] == '1' and all(report[key] is False for key in ('force_acquisition_qualified', 'numerical_profile_qualified', 'full_native_lab_qualified', 'causal_explanation_qualified', 'original_solver_internal_history_restored', 'extra_observer_kernels_write_solver_inputs', 'gpu_used')))
    check(mode + '_actual_model_hash_mesh_mass_flags_material_parameters', sha(folder / 'actual-model.npz') == report['actual_model_artifact']['sha256'] and np.array_equal(model['rest_positions_m'], baseline['rest_positions_m'][:216]) and np.array_equal(model['tetrahedra'], baseline['tetrahedra'][:625]) and np.array_equal(model['particle_mass'], baseline['particle_mass_kg'][:216]) and np.allclose(model['particle_inv_mass'], 1.0 / model['particle_mass'], rtol=2e-6, atol=0) and np.all(model['particle_flags'] == 1) and np.all(model['body_flags'] == 2) and np.all(model['gravity'] == 0) and np.allclose(model['tet_materials'], [50000 / 2.6, 50000 * .3 / (1.3 * .4), .2], rtol=2e-6) and not np.any(model['tri_materials']) and not np.any(model['edge_bending_properties']))
    rows = []
    for sample in report['samples']:
        tag = f"{mode}_step{sample['step']}_iteration{sample['iteration']}"
        raw = arrays(folder / sample['path'])
        derived = arrays(folder / sample['derived_artifact']['path'])
        check(tag + '_raw_derived_hash_and_guard_scope', sha(folder / sample['path']) == sample['sha256'] and sha(folder / sample['derived_artifact']['path']) == sample['derived_artifact']['sha256'] and sample['status'] == 'raw_and_metrics_complete' and sample['observer_solver_input_write_guard_passed'] is True and sample['changed_guard_names'] == [] and sample['actual_native_color_time_rhs_retained'] is False)
        check(tag + '_finite_vertex_contact_and_source_parameters', all(np.isfinite(v).all() for v in raw.values()) and int(raw['contact_count']) == len(raw['contact_shape']) == len(raw['contact_indices']) <= 512 and np.all(raw['contact_indices'][:, 1:] == -1) and np.all((raw['contact_indices'][:, 0] >= 0) & (raw['contact_indices'][:, 0] < 216)) and np.all((raw['contact_shape'] >= 0) & (raw['contact_shape'] < 2)) and np.allclose(raw['body_particle_contact_material_ke'], 1e6) and np.allclose(raw['body_particle_contact_material_kd'], .001) and np.allclose(raw['body_particle_contact_material_mu'], .05) and not np.any(raw['input_particle_force_N']))
        q0, q1, target, damped, elastic, contact = [raw[name].astype(float) for name in ('q_before_m', 'q_after_m', 'inertia_m', 'damped_elastic_N', 'elastic_N', 'contact_N')]
        mass = raw['mass_kg'].astype(float)
        inertia = mass[:, None] * (target - q1) / DT ** 2
        damping = damped - elastic
        residual = inertia + damped + contact
        delta = q1 - q0
        H = raw['damped_hessian_N_m'].astype(float) + raw['contact_hessian_N_m'].astype(float) + raw['mass_kg'][:, None, None] / DT ** 2 * np.eye(3)
        ev = np.linalg.eigvalsh((H + H.swapaxes(1, 2)) / 2)
        hypothetical = np.linalg.solve(H, residual[..., None])[..., 0]
        recomputed = dict(maximum_actual_iteration_update_m=np.linalg.norm(delta, axis=1).max(), iteration_update_l2_m=np.linalg.norm(delta), fixed_state_z_residual_RMS_N=np.sqrt(np.mean(residual[:, 2] ** 2)), fixed_state_maximum_residual_N=np.linalg.norm(residual, axis=1).max(), fixed_state_residual_l2_N=np.linalg.norm(residual), fixed_state_z_residual_sum_N=residual[:, 2].sum(), fixed_state_contact_z_sum_N=contact[:, 2].sum(), fixed_state_elastic_z_sum_N=elastic[:, 2].sum(), fixed_state_damping_z_sum_N=damping[:, 2].sum(), fixed_state_inertia_z_sum_N=inertia[:, 2].sum(), fixed_state_block_Newton_update_max_m=np.linalg.norm(hypothetical, axis=1).max(), minimum_fixed_state_block_eigenvalue_N_m=ev.min(), maximum_fixed_state_block_condition=(ev[:, -1] / ev[:, 0]).max(), frozen_contact_buffer_differs_from_native_staggered_buffer_max_N=np.abs(raw['contact_N'] - raw['native_staggered_contact_buffer_N']).max())
        check(tag + '_independent_all_scalar_arithmetic', all(near(value, sample['metrics'][key]) for key, value in recomputed.items()) and np.all(ev > 0))
        check(tag + '_independent_all_derived_array_arithmetic', all(near(value, derived[key]) for key, value in dict(inertia_N=inertia, material_damping_N=damping, fixed_state_residual_N=residual, measured_iteration_update_m=delta, unapplied_fixed_state_block_Newton_update_m=hypothetical).items()))
        check(tag + '_consumed_history_and_nonqualification_flags', np.array_equal(raw['consumed_pre_body_history'], raw['body_history']) and np.array_equal(raw['consumed_pre_body_q'], raw['body_q']) and all(sample['metrics'][key] is False for key in ('residual_is_native_color_time_rhs', 'force_or_protocol_qualified', 'hypothetical_update_applied')))
        if sample['step'] == 1:
            rows.append(dict(iteration=sample['iteration'], actual_update_m=float(recomputed['maximum_actual_iteration_update_m']), frozen_state_z_residual_RMS_N=float(recomputed['fixed_state_z_residual_RMS_N']), frozen_state_contact_z_sum_N=float(recomputed['fixed_state_contact_z_sum_N']), frozen_vs_staggered_contact_max_N=float(recomputed['frozen_contact_buffer_differs_from_native_staggered_buffer_max_N'])))
        case_arrays[(mode, sample['step'], sample['iteration'])] = raw
    step_summaries = []
    for step in report['steps']:
        raw = arrays(folder / step['path'])
        final_iteration = case_arrays[(mode, step['step'], 95)]
        drift = float(np.linalg.norm(raw['output_q_m'] - baseline['node_q_m'][1689, :216], axis=1).max())
        difference = float(np.abs(raw['corrected_consumed_history_wrench'] - raw['legacy_postfinalize_wrench']).max())
        check(mode + '_step' + str(step['step']) + '_artifact_lineage_history_readout_arithmetic', sha(folder / step['path']) == step['sha256'] and near(drift, step['maximum_nodal_drift_from_107_checkpoint_m']) and near(difference, step['corrected_legacy_maximum_wrench_difference']) and np.array_equal(raw['actual_consumed_body_history'], final_iteration['body_history']) and np.array_equal(raw['output_q_m'], final_iteration['q_after_m']) and np.array_equal(raw['input_body_q'], baseline['body_q'][1689 if step['step'] == 0 else 1690, :2]))
        if mode == 'public_notify':
            check(mode + '_step' + str(step['step']) + '_public_equals_consumed_history_readout', np.array_equal(raw['public_wrench'], raw['corrected_consumed_history_wrench']) and step['public_corrected_maximum_wrench_difference'] == 0)
        step_summaries.append(dict(step=step['step'], drift_from_original_checkpoint_m=drift, maximum_consumed_vs_finalized_history_wrench_difference=difference))
    summaries[mode] = dict(driven_samples=rows, step_summaries=step_summaries, package_source_count=len(report['source_sha256']), runtime_file_count=len(report['runtime']['runtime_file_sha256']))

for step in (0, 1):
    for iteration in SELECTED:
        a = case_arrays[('legacy', step, iteration)]
        b = case_arrays[('public_notify', step, iteration)]
        fields = ('q_before_m', 'q_after_m', 'elastic_N', 'damped_elastic_N', 'contact_N', 'inertia_m')
        comparisons.append(dict(step=step, iteration=iteration, sampled_particle_material_contact_inertia_arrays_identical=all(np.array_equal(a[key], b[key]) for key in fields)))
check('all36_sampled_particle_force_state_channels_identical_between_modes', all(row['sampled_particle_material_contact_inertia_arrays_identical'] for row in comparisons))
check('all_software165_sources_remain_unchanged_after_probe', all(sha(ROOT / path) == value for path, value in gate['source_sha256'].items()))

result = dict(schema_version='native-contact-stationarity-cpu-independent-retained-review-1', reviewed_utc=datetime.now(timezone.utc).isoformat(), status='passed_retained_diagnostic_evidence' if all(row['passed'] for row in checks) else 'failed', checks=checks, check_count=len(checks), input_sha256=inputs, tolerance=dict(relative=1e-9, absolute=1e-12), summaries=summaries, same_checkpoint_mode_comparison=comparisons,
    observation_timestamp_limitation='Initial outer preterminal record timestamp precedes child owner startup by about45ms. Its child timestamp is not used as an in-lifetime observation; the separate legacy/public_notify records provide matching coordinator generation/parent/argv/cwd/environment frames within the original child lifetime. No record was altered.',
    interpretation='This four-call fresh CPU checkpoint-start fixture shows persistent sampled first-contact iteration updates and frozen-state imbalance. Both modes have identical sampled particle/material/contact/inertial arrays; the public same-state wrench equals the consumed-history readout. This is observed local diagnostic behavior, not exact107 continuation or a causal explanation of the original protocol failure.',
    limitations=['Frozen-state residual is not the native sequential color-time RHS.', 'Fresh solver history and the measured priming drift exclude exact replay/continuation.', 'Retained host proofs independently bind argv/environment/generation; native /proc executable bytes were not separately captured in those proofs. Worker self-runtime/hash records and current byte checks provide the declared runtime binding.', 'No SDK kernel, physical step, model, service, or token call was executed by this review.'],
    original_protocol_failure_retained=True, exact107_replay=False, force_acquisition_qualified=False, numerical_profile_qualified=False, full_native_lab_qualified=False, causal_explanation_qualified=False, scientific_qualification=False, physical_qualification=False, sdk_solver_steps_performed_by_review=0, prior_attempt_status=prior_attempt['status'], precision_correction='Prior independent review001 promoted stored float32 masses before H inertial-block division. Source arithmetic divides the raw float32 mass array before adding its block to float64 material/contact H. This review reproduces that declared dtype behavior with unchanged1e-9/1e-12 tolerances; original failed comparison is retained. No application source or input changed.')
with (OUT / 'review.json').open('x') as stream:
    stream.write(json.dumps(result, indent=2, allow_nan=False) + '\n')
print(json.dumps(dict(status=result['status'], check_count=len(checks), failed=[row['name'] for row in checks if not row['passed']]), allow_nan=False))

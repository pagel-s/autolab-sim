"""Postterminal read-only closure/arithmetic; not independent force qualification."""
from pathlib import Path
import hashlib
import json
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent
PROBE = ROOT / 'reports/native-contact-stationarity-cpu-001'
OWNED = ROOT / 'reports/development-owned-qualification-132'
checks = []
pins = {}


def digest(path):
    with Path(path).open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def read(path):
    pins[str(path.relative_to(ROOT))] = digest(path)
    return json.loads(path.read_text())


def check(name, passed):
    checks.append(dict(name=name, passed=bool(passed)))
    if not passed:
        raise ValueError(name)


def clean(receipt):
    return (receipt.get('status') == 'exited' and receipt.get('returncode') == 0
        and receipt.get('stopped') is True and not receipt.get('forced_kill')
        and not receipt.get('interruption_signal') and not receipt.get('termination_signal'))


launch = read(OWNED / 'launch.json')
outer = read(OWNED / 'command/owner.json')
proof = read(OWNED / 'preterminal-live-generations.json')
check('actual_outer_owned_command_clean', clean(outer))
check('actual_outer_supervisor_generation_binding',
      launch['jobs'][0]['pid'] == outer['coordinator_pid'] == proof['supervisor']['pid']
      and launch['jobs'][0]['start_ticks'] == proof['supervisor']['start_ticks']
      and launch['jobs'][0]['command'] == proof['supervisor']['argv'])
check('actual_outer_child_generation_binding',
      proof['child']['pid'] == outer['owned_pid']
      and proof['child']['start_ticks'] == outer['owned_start_ticks']
      and proof['child']['argv'] == outer['command']
      and proof['child']['ppid'] == outer['coordinator_pid'])
host = read(OUT / 'postterminal-host.json')
check('no_same_owned_generation_running_at_terminal_host_observation',
      host['no_owned_generation_running'] is True)
admission = read(PROBE / 'admission.json')
aggregate = read(PROBE / 'qualification.json')
review = read(PROBE / 'frozen/reports/native-contact-protocol-independent-review-001/assessment.json')
for name, value in admission['input_sha256'].items():
    check('frozen_original_input:' + name,
          digest(ROOT / name) == value == digest(PROBE / 'frozen' / name))
for filename in ('batch.json', 'substep-states.npz'):
    name = 'reports/native-contact-protocol-probe-001/original-linear-substeps-64-iterations-96/' + filename
    check('actual112_checkpoint_hash_binding:' + filename,
          review['raw_artifact_sha256'][name] == admission['input_sha256'][name])
results = {}
for mode in ('legacy', 'public_notify'):
    folder = PROBE / mode
    receipt = read(PROBE / f'owner-{mode}/owner.json')
    live = read(OWNED / f'preterminal-{mode}-generations.json')
    check('actual_clean_isolated_worker:' + mode, clean(receipt))
    worker = live['worker']
    check('actual_isolated_generation_binding:' + mode,
          worker['pid'] == receipt['owned_pid'] and worker['start_ticks'] == receipt['owned_start_ticks']
          and worker['argv'] == receipt['command'] and worker['ppid'] == receipt['coordinator_pid']
          and live['coordinator']['pid'] == outer['owned_pid']
          and live['coordinator']['start_ticks'] == outer['owned_start_ticks'])
    for process in (worker, live['coordinator']):
        for key, value in launch['environment'].items():
            check('actual_environment:' + mode + ':' + str(process['pid']) + ':' + key,
                  process['environment'].get(key) == value)
        check('actual_generation_stable_during_host_read:' + mode + ':' + str(process['pid']),
              int(process['stat_before'].rsplit(')', 1)[1].split()[19]) == process['start_ticks']
              == int(process['stat_after'].rsplit(')', 1)[1].split()[19]))
    q = read(folder / 'qualification.json')
    check('exactly_two_actual_steps_and18observations:' + mode,
          q['status'] == 'completed_diagnostic_unqualified' and q['actual_solver_step_calls'] == 2
          and len(q['steps']) == 2 and len(q['samples']) == 18)
    check('actual_runtime_versions:' + mode,
          q['runtime']['versions'] == {'newton': '1.5.2', 'warp-lang': '1.16.0', 'numpy': '2.3.1'})
    for path, value in q['runtime']['runtime_file_sha256'].items():
        check('runtime_binary_or_build_file:' + mode + ':' + path, digest(Path(path)) == value)
    for name, value in q['source_sha256'].items():
        check('source_current_and_retained:' + mode + ':' + name,
              digest(ROOT / name) == value == digest(folder / 'sources' / name))
    model_path = folder / q['actual_model_artifact']['path']
    check('actual_model_hash:' + mode, digest(model_path) == q['actual_model_artifact']['sha256'])
    with np.load(model_path, allow_pickle=False) as model:
        check('actual216free_positive_inverse_mass_particles:' + mode,
              model['particle_mass'].shape == (216,) and np.all(model['particle_mass'] > 0)
              and np.allclose(model['particle_inv_mass'], 1 / model['particle_mass'], rtol=2e-6, atol=0)
              and np.all((model['particle_flags'] & 1) == 1))
        check('actual625tet_zero_other_materials_and_kinematic_bodies:' + mode,
              model['tetrahedra'].shape == (625, 4) and model['tet_poses'].shape == (625, 3, 3)
              and model['tet_materials'].shape == (625, 3) and not np.any(model['tri_materials'])
              and not np.any(model['edge_bending_properties']) and np.all(model['body_flags'] == 2))
    observations = []
    for sample in q['samples']:
        path = folder / sample['path']
        check('raw_before_metrics_hash:' + mode + ':' + sample['path'], digest(path) == sample['sha256'])
        check('observer_write_guard_and_metric_complete:' + mode + ':' + sample['path'],
              sample['status'] == 'raw_and_metrics_complete'
              and sample['observer_solver_input_write_guard_passed'] is True
              and sample['changed_guard_names'] == [])
        derived = folder / sample['derived_artifact']['path']
        check('derived_hash:' + mode + ':' + sample['path'], digest(derived) == sample['derived_artifact']['sha256'])
        with np.load(path, allow_pickle=False) as raw, np.load(derived, allow_pickle=False) as d:
            delta = raw['q_after_m'].astype(float) - raw['q_before_m'].astype(float)
            inertia = raw['mass_kg'][:, None] * (raw['inertia_m'].astype(float) - raw['q_after_m'].astype(float)) / admission['timestep_s'] ** 2
            residual = inertia + raw['damped_elastic_N'] + raw['contact_N']
            check('independent_raw_update_residual_arithmetic:' + mode + ':' + sample['path'],
                  np.array_equal(delta, d['measured_iteration_update_m'])
                  and np.array_equal(residual, d['fixed_state_residual_N'])
                  and abs(float(np.sqrt(np.mean(residual[:, 2] ** 2))) - sample['metrics']['fixed_state_z_residual_RMS_N']) < 1e-14)
            check('consumed_body_and_history_unchanged_during_particle_sweep:' + mode + ':' + sample['path'],
                  np.array_equal(raw['body_q'], raw['consumed_pre_body_q'])
                  and np.array_equal(raw['body_history'], raw['consumed_pre_body_history']))
            observations.append(dict(step=sample['step'], iteration=sample['iteration'], **sample['metrics']))
    results[mode] = dict(observations=observations, step_summaries=q['steps'],
                         original_solver_internal_history_restored=q['original_solver_internal_history_restored'])
comparisons = []
for step in (0, 1):
    path_a = PROBE / 'legacy' / f'actual-step-{step}.npz'
    path_b = PROBE / 'public_notify' / f'actual-step-{step}.npz'
    with np.load(path_a, allow_pickle=False) as a, np.load(path_b, allow_pickle=False) as b:
        check('both_modes_actual_particle_trajectory_bit_equal:' + str(step), np.array_equal(a['output_q_m'], b['output_q_m']))
        check('public_harvest_exactly_matches_saved_consumed_history_harvest:' + str(step),
              np.array_equal(b['public_wrench'], b['corrected_consumed_history_wrench']))
        comparisons.append(dict(step=step,
            maximum_node_position_mode_difference_m=float(np.abs(a['output_q_m'] - b['output_q_m']).max()),
            actual_upper_public_force_N=float(b['public_wrench'][1, 2]),
            actual_upper_legacy_force_N=float(a['legacy_postfinalize_wrench'][1, 2]),
            actual_upper_consumed_history_force_N=float(a['corrected_consumed_history_wrench'][1, 2])))
check('four_actual_calls_only_and_complete_unqualified_scope', aggregate['actual_solver_step_calls'] == 4
      and aggregate['diagnostic_capture_complete'] is True
      and all(aggregate[name] is False for name in ('force_acquisition_qualified', 'numerical_profile_qualified',
                                                  'full_native_lab_qualified', 'causal_explanation_qualified')))
result = dict(schema_version='contact-stationarity-cpu-closure-1', status='passed',
    scope='Postterminal ownership/raw hash/arithmetic closure; neither an independent constitutive-law audit nor physics qualification',
    checks=checks, checked_facts=len(checks), input_sha256=pins, results=results, mode_comparisons=comparisons,
    force_acquisition_qualified=False, numerical_profile_qualified=False,
    full_native_lab_qualified=False, causal_explanation_qualified=False, new_physics_steps=0)
(OUT / 'assessment.json').write_text(json.dumps(result, indent=2, allow_nan=False) + '\n')
print('PASS', len(checks), 'checks;4actualpriorCPUsteps,0newsteps; bothmode trajectoriesbitidentical')

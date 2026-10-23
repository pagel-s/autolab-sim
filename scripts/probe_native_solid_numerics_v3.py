"""Unchanged physics with two-substep graph replay and fresh isolated workers.

The first probe fatally crashed during its fourth CUDA graph capture. This new
attempt additionally bounds graph capture to two unchanged substeps: same native runtime, input jobs, solver,
seven numerical profiles, motion, contact/material/damping and acceptance gates.
Every worker outcome is retained; a crash cannot vanish behind a passed profile.
"""
import argparse
from datetime import datetime, timezone
import hashlib
import importlib.metadata
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from labenv.gpu_lease import GpuLease
from labenv.owned_command import watch_parent
from labenv.owned_lease_command_v1 import run_owned
from labenv.owned_job_dependency import wait_for_owner
from labenv.graph_replay_equivalence_v1 import compare_trace_replay,TOLERANCES

PROFILES = ((8, 12), (16, 12), (16, 48), (16, 96), (32, 48), (32, 96), (64, 96))
SOURCES = ('scripts/probe_native_solid_numerics_v3.py', 'labenv/owned_lease_command_v1.py',
    'labenv/spatial_process_refined_v2.py', 'labenv/spatial_process_kernels.py', 'labenv/spatial_fem.py',
    'labenv/graph_replay_equivalence_v1.py', 'labenv/gpu_lease.py', 'labenv/owned_command.py', 'labenv/owned_job_dependency.py')


def save(path, value):
    temporary = path.with_suffix('.tmp')
    temporary.write_text(json.dumps(value, indent=2) + '\n')
    temporary.replace(path)


def verify(out):
    admission = json.loads((out / 'admission.json').read_bytes())
    if any(hashlib.sha256((ROOT / name).read_bytes()).hexdigest() != sha for name, sha in admission['source_sha256'].items()):
        raise ValueError('An admitted numerical probe source changed')
    if hashlib.sha256((out / 'loaded-inputs.json').read_bytes()).hexdigest() != admission['input_batch_sha256']:
        raise ValueError('The actual native loaded inputs changed')
    for item in admission['baseline_traces']:
        if any(hashlib.sha256(path.read_bytes()).hexdigest()!=item['sha256']for path in(ROOT/item['original_path'],out/item['copied_path'])):
            raise ValueError('Original or copied actual baseline changed')
    runtime = {name: importlib.metadata.version(name) for name in ('newton', 'warp-lang')}
    if runtime != admission['runtime'] or runtime != {'newton': '1.5.2', 'warp-lang': '1.16.0'}:
        raise ValueError('The isolated worker is not the original native solver runtime')
    return admission


def main():
    watch_parent()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--input-batch', type=Path)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--after-owner-record', type=Path)
    parser.add_argument('--baseline-probe', type=Path)
    parser.add_argument('--worker', action='store_true', help=argparse.SUPPRESS)
    parser.add_argument('--substeps', type=int, help=argparse.SUPPRESS)
    parser.add_argument('--iterations', type=int, help=argparse.SUPPRESS)
    args = parser.parse_args()
    out = args.output.resolve()
    if args.worker:
        if (args.substeps, args.iterations) not in PROFILES:
            raise ValueError('Unknown isolated numerical profile')
        verify(out)
        with GpuLease.from_environment(ROOT / 'reports/.lab-gpu-owner.lock') as lease:
            if lease.inherited_fd is None:
                raise ValueError('Numerical worker must inherit its exact coordinator lease')
            from labenv.spatial_process_refined_v2 import solve_jobs
            jobs = json.loads((out / 'loaded-inputs.json').read_bytes())['inputs']
            target = out / f'substeps-{args.substeps:02d}-iterations-{args.iterations:02d}'
            solve_jobs(jobs, target, substeps=args.substeps, solver_iterations=args.iterations, contact_penalty=1e6)
        return 0
    if args.input_batch is None:
        parser.error('--input-batch is required for the coordinator')
    out.mkdir(parents=True, exist_ok=False)
    raw = args.input_batch.read_bytes()
    original = json.loads(raw)
    runtime = {name: importlib.metadata.version(name) for name in ('newton', 'warp-lang')}
    if runtime != original['runtime'] or runtime != {'newton': '1.5.2', 'warp-lang': '1.16.0'}:
        raise ValueError('The actual failed native runtime is required')
    jobs = original['inputs']
    if len(jobs) != 2 or any(job['max_strain'] != .08 or job['young_pa'] != 50000. or job['poisson'] != .3 or job['cells'] != 5 for job in jobs):
        raise ValueError('Exact refused native solid inputs required')
    (out / 'loaded-inputs.json').write_bytes(raw)
    if args.baseline_probe is None:raise ValueError('Actual103 baseline probe required')
    baseline=[]
    for world in range(2):
        source=args.baseline_probe.resolve()/'substeps-08-iterations-12'/f'job-{world}'/'spatial-trace.json'
        target=out/'baseline-traces'/f'job-{world}.json';target.parent.mkdir(exist_ok=True);target.write_bytes(source.read_bytes())
        baseline.append(dict(original_path=str(source.relative_to(ROOT)),copied_path=str(target.relative_to(out)),sha256=hashlib.sha256(source.read_bytes()).hexdigest()))
    hashes = {}
    for name in SOURCES:
        data = (ROOT / name).read_bytes()
        hashes[name] = hashlib.sha256(data).hexdigest()
        path = out / 'sources' / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
    admission = dict(scope=__doc__, execution_mode='isolated_owned_worker_per_profile',
        graph_capture_substeps=2,baseline_traces=baseline,baseline_replay_tolerances=dict(TOLERANCES),
        profiles=[dict(substeps=s, iterations=i) for s, i in PROFILES],
        input_batch_sha256=hashlib.sha256(raw).hexdigest(), source_sha256=hashes, runtime=runtime,
        fixed_contact_stiffness_N_per_m=1e6, acceptance=dict(provider_work_energy_ratio=[.8, 1.2],
        max_hold_force_imbalance=.05, min_deformation_determinant=.1,
        finest_two_energy_relative_change_lt=.02, finest_two_reaction_relative_change_lt=.02,
        finest_two_work_relative_change_lt=.02), created_utc=datetime.now(timezone.utc).isoformat())
    save(out / 'admission.json', admission)
    result = dict(status='failed_incomplete', scope=__doc__, profiles=[], full_lab_qualified=False,
        physical_model_changed=False, source_sha256=hashes, execution_mode=admission['execution_mode'])
    try:
        if args.after_owner_record:
            wait_for_owner(args.after_owner_record, on_observation=lambda value: save(out / 'dependency.json', value))
        verify(out)
        with GpuLease.from_environment(ROOT / 'reports/.lab-gpu-owner.lock') as lease:
            save(out / 'gpu-lease.json', lease.metadata())
            for substeps, iterations in PROFILES:
                name = f'substeps-{substeps:02d}-iterations-{iterations:02d}'
                command = [sys.executable, '-X', 'faulthandler', '-u', str(Path(__file__).resolve()),
                    '--worker', '--output', str(out), '--substeps', str(substeps), '--iterations', str(iterations)]
                owner = run_owned(command, out / 'owned-workers' / name, cwd=ROOT, lease=lease)
                owner_path = out / 'owned-workers' / name / 'owner.json'
                row = dict(substeps=substeps, iterations=iterations, worlds=[],
                    worker_receipt=str(owner_path.relative_to(out)), worker_sha256=hashlib.sha256(owner_path.read_bytes()).hexdigest(),
                    worker_clean_exit=owner.get('status') == 'exited' and owner.get('returncode') == 0
                        and not owner.get('termination_signal') and not owner.get('interruption_signal'))
                result['profiles'].append(row)
                if owner.get('interruption_signal'):
                    raise KeyboardInterrupt('Owned numerical coordinator was explicitly interrupted')
                if row['worker_clean_exit']:
                    batch = json.loads((out / name / 'batch.json').read_bytes())
                    for value in batch['results']:
                        trace = json.loads(Path(value['trace_artifact']).read_bytes())
                        hold = [f for f in trace['frames'] if .85 <= f['time_s'] <= 1.05]
                        imbalance = max(abs(f['upper_reaction_N'][2] + f['lower_reaction_N'][2]) / max(abs(f['upper_reaction_N'][2]), 1e-12) for f in hold)
                        row['worlds'].append(dict(specimen_id=value['specimen_id'], energy_J=value['elastic_strain_energy_J'],
                            reaction_N=value['hold_reaction_N'], work_J=value['external_platen_work_J'],
                            work_energy_ratio=value['external_platen_work_J'] / value['elastic_strain_energy_J'],
                            minimum_J=value['min_volume_ratio'], force_imbalance=imbalance,
                            accepted=value['within_declared_domain'] and imbalance <= .05, trace_sha256=value['trace_sha256']))
                else:
                    row.update(status='failed_runtime', returncode=owner.get('returncode'), termination_signal=owner.get('termination_signal'))
                save(out / 'progress.json', result)
        checks = dict(all_seven_isolated_workers_completed_cleanly=len(result['profiles']) == len(PROFILES)
            and all(row['worker_clean_exit'] and len(row['worlds']) == 2 for row in result['profiles']))
        baseline_replay=[]
        for world,item in enumerate(admission['baseline_traces']):
            baseline_raw=(out/item['copied_path']).read_bytes()
            if hashlib.sha256(baseline_raw).hexdigest()!=item['sha256']:raise ValueError('Captured baseline trace changed')
            current=out/'substeps-08-iterations-12'/f'job-{world}'/'spatial-trace.json'
            comparison=compare_trace_replay(json.loads(baseline_raw),json.loads(current.read_bytes()))
            baseline_replay.append(comparison)
        checks['actual_eight_substep_baseline_replay_equivalent']=all(row['status']=='passed'for row in baseline_replay)
        result['baseline_replay']=baseline_replay
        changes = {}
        if checks['all_seven_isolated_workers_completed_cleanly']:
            coarse, fine = result['profiles'][-2:]
            for world in range(2):
                checks[f'finest_profiles_pass_unchanged_gates:world-{world}'] = coarse['worlds'][world]['accepted'] and fine['worlds'][world]['accepted']
                for key in ('energy_J', 'reaction_N', 'work_J'):
                    delta = abs(coarse['worlds'][world][key] / fine['worlds'][world][key] - 1)
                    changes[f'world-{world}:{key}'] = delta
                    checks[f'finest_two_converge:{world}:{key}'] = delta < .02
        result.update(status='passed' if all(checks.values()) else 'failed_checks', checks=checks,
            finest_relative_changes=changes, sources_unchanged=all(hashlib.sha256((ROOT / name).read_bytes()).hexdigest() == sha for name, sha in hashes.items()),
            original_inputs_unchanged=hashlib.sha256(args.input_batch.read_bytes()).hexdigest() == admission['input_batch_sha256'])
    except BaseException as exc:
        result['error'] = repr(exc)
        raise
    finally:
        save(out / 'qualification.json', result)
    print(json.dumps(result, indent=2))
    return 0 if result['status'] == 'passed' else 1


if __name__ == '__main__':
    raise SystemExit(main())

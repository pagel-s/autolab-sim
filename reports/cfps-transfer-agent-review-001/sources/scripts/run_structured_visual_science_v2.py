"""Qualify actual Cosmos perception plus actual local CPU scientific control.

Fixed two-view acquisition; no hidden labels, substitute actions or automatic
repairs. The full original nine-command menu remains selectable. This bounded
development run does not establish causal visual benefit or general vision.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import signal
import sys
import traceback

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from labenv.owned_command import watch_parent
from labenv.owned_job_dependency import wait_for_owner
from labenv.native_session_client import NativeLabSession
from labenv.owned_native_vision import OwnedNativeVision
from labenv.quantized_cpu_inference import NativeCPUModel
from labenv.remote_model import RemoteTextModel
from labenv.structured_visual_science_v2 import StructuredVisualScienceAgent


def save(path, value):
    p = Path(path)
    temp = p.with_suffix('.tmp')
    temp.write_text(json.dumps(value, indent=2, allow_nan=False)+'\n')
    temp.replace(p)


def main():
    watch_parent()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--after-owner-record', type=Path)
    parser.add_argument('--cpu-service', type=Path, default=ROOT/'reports/local-cpu-quant-agent-002')
    parser.add_argument('--command-budget', type=int, default=12)
    args = parser.parse_args()
    if not 1 <= args.command_budget <= 20:
        parser.error('Original bounded device budget required')
    out = args.output.resolve()
    if not out.is_relative_to(ROOT/'reports'):
        parser.error('Fresh report output required')
    out.mkdir(parents=True, exist_ok=False)
    names = ['scripts/run_structured_visual_science_v2.py', 'labenv/fixed_visual_evidence_v2.py',
             'labenv/structured_visual_science_v2.py', 'labenv/structured_visual_audit_v2.py',
             'labenv/native_agent.py', 'labenv/native_placement_agent.py', 'labenv/native_visual_agent.py',
             'labenv/native_session_client.py', 'labenv/native_session_control.py', 'labenv/native_control.py',
             'labenv/native_session_audit.py', 'labenv/native_placement_model_audit.py', 'labenv/native_control_audit.py',
             'labenv/native_numeric_audit.py', 'labenv/native_experiment_audit.py', 'labenv/native_scientific_plan.py',
             'labenv/native_specimens.py', 'labenv/native_placement.py', 'labenv/native_placement_audit.py',
             'labenv/native_recorded_audit.py', 'labenv/native_recorded_process.py', 'labenv/native_support.py',
             'labenv/native_support_audit.py', 'labenv/native_lab_runner.py', 'scripts/qualify_native_labs.py',
             'labenv/native_jobs.py', 'labenv/native_process.py', 'labenv/native_dynamics.py', 'labenv/native_navigation.py',
             'labenv/elastic_process.py', 'labenv/hyperelastic_process.py', 'labenv/mobile_science.py',
             'labenv/balance_acquisition.py', 'labenv/owned_native_vision.py', 'labenv/cosmos_prompt.py',
             'labenv/model_choice.py', 'labenv/choice_reasoning.py', 'scripts/serve_native_visual_agent.py',
             'labenv/quantized_cpu_inference.py', 'labenv/remote_model.py', 'labenv/gpu_lease.py',
             'labenv/owned_command.py', 'labenv/owned_job_dependency.py', 'scripts/recorded_materials.py']
    paths = [ROOT/name for name in names]
    inputs = [ROOT/'configs/native-placement-visual-development.json', ROOT/'reports/cosmos-native-checkpoint.json',
              ROOT/'reports/native-lab-template-001/native-lab.usdc',
              ROOT/'configs/facilities/materials.physical-network-archive.json', ROOT/'configs/facilities/native-mobile-backend.json']
    def freeze(path):
        name = str(path.relative_to(ROOT))
        dest = out/'frozen'/name
        dest.parent.mkdir(parents=True, exist_ok=True)
        raw = path.read_bytes()
        dest.write_bytes(raw)
        return name, hashlib.sha256(raw).hexdigest()
    report = dict(status='frozen', controller='structured_visual_science_v2', stage='workflow', num_worlds=2,
                  episodes_per_world=1, command_budget=args.command_budget, local_models_only=True,
                  started_utc=datetime.now(timezone.utc).isoformat(), scope=__doc__,
                  frozen_source_sha256=dict(freeze(p) for p in paths), input_sha256=dict(freeze(p) for p in inputs),
                  source_sha256={})
    # The generic native assessor checks these same original coordinator bytes.
    for name, sha in report['frozen_source_sha256'].items():
        report['source_sha256']['frozen/'+name] = sha
    save(out/'run.json', report)
    def guard():
        for name, sha in {**report['frozen_source_sha256'], **report['input_sha256']}.items():
            if any(hashlib.sha256(p.read_bytes()).hexdigest() != sha for p in (ROOT/name, out/'frozen'/name)):
                raise RuntimeError('Frozen paired actor source/input changed: '+name)
    session = NativeLabSession(out/'session', num_worlds=2, command_budget=args.command_budget,
                               stage='workflow', port=0, cameras=True, diagnostic_views=True,
                               placement_cases=out/'frozen/configs/native-placement-visual-development.json')
    vision = OwnedNativeVision(out/'model', session.lease, port=8790)
    report.update(vision_model=vision.model, vision_revision=vision.revision)
    save(out/'run.json', report)
    try:
        if args.after_owner_record:
            report['status'] = 'waiting_for_dependency'
            save(out/'run.json', report)
            def observe(value):
                report['dependency'] = value
                save(out/'run.json', report)
            wait_for_owner(args.after_owner_record, on_observation=observe)
        guard()
        session.start()
        guard()
        report.update(status='loading_Cosmos', session_owner_pid=session.process.pid)
        save(out/'run.json', report)
        vision.start()
        guard()
        report.update(status='running_actual_models', owned_model_pid=vision.process.pid)
        save(out/'run.json', report)
        def policy(world):
            cpu = NativeCPUModel(args.cpu_service, out/f'inference/world-{world}', root=ROOT, guard=guard)
            client = session.client(world)
            observation, _ = client.reset()
            actor = StructuredVisualScienceAgent(RemoteTextModel('http://127.0.0.1:8790/v1', vision.model,
                                                  key_environment='AUTOLAB_LOCAL_NO_KEY', temperature=.6),
                                                cpu, world, out/f'actors/world-{world}',
                                                camera_endpoint=f'http://127.0.0.1:{session.port}', max_actions=args.command_budget)
            while True:
                try:
                    command = actor.act(observation)
                except Exception as exc:
                    terminal = client.abort('policy_error')
                    return dict(world=world, terminal_evaluation=terminal, policy_error=repr(exc))
                observation, reward, terminated, truncated, info = client.step(command)
                if terminated or truncated:
                    return dict(world=world, terminal_evaluation=info['terminal_evaluation'])
        with ThreadPoolExecutor(max_workers=2) as pool:
            futures = [pool.submit(policy, i) for i in range(2)]
            try:
                report['controllers'] = [f.result() for f in futures]
            except BaseException:
                # These are the actual children this coordinator created, not
                # listeners inferred from a port. Unblock sibling futures on a
                # failed native session, then preserve the owned shutdowns.
                if session.process.poll() is None:
                    os.killpg(session.process.pid, signal.SIGINT)
                if vision.process is not None and vision.process.poll() is None:
                    os.killpg(vision.process.pid, signal.SIGINT)
                raise
        session.wait()
        guard()
        report.update(status='executed', finished_utc=datetime.now(timezone.utc).isoformat())
    except BaseException as exc:
        report.update(status='failed', error=repr(exc), traceback=traceback.format_exc())
        raise
    finally:
        vision.close()
        session.close()
        report.update(owned_model_shutdown=vision.manifest.get('shutdown'), shutdown=session.report.get('shutdown'))
        save(out/'run.json', report)
        save(out/'qualification.json', report)
    from labenv.structured_visual_audit_v2 import audit
    guard()
    result = audit(out)
    save(out/'paired-audit.json', result)
    print('STRUCTURED VISUAL SCIENCE', result['status'], result['scientific_valid_episodes'], result['useful_model_selected_recovery'], flush=True)
    return 0 if result['execution_integrity_passed'] else 1


if __name__ == '__main__':
    raise SystemExit(main())

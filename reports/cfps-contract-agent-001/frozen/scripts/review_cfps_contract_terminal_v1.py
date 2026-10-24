"""Observe the exact versioned-contract CFPS owner chain and runtime roles.

CPU-only; no model/physics calls, process interruption or service mutation.
"""
import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import sys
import threading
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from labenv.cfps_contract_terminal_v1 import (active_generation, assess_terminal, capture_outer, capture_token,
    campaign_command, review_command)
from labenv.cfps_actor_contract_v1 import V1, V2, get_contract
from labenv.cfps_runtime_binding_v2 import supervisor_command, bind_host_role, validate_profile
from labenv.cfps_structured_terminal_v1 import capture_generation
from labenv.owned_command import watch_parent
from labenv.owned_job_dependency import wait_for_owner


def save(path, value):
    temp = path.with_suffix('.tmp'); temp.write_text(json.dumps(value, indent=2, allow_nan=False)+'\n'); temp.replace(path)


def main():
    watch_parent()
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ('campaign', 'owner-record', 'output'): parser.add_argument('--'+key, type=Path, required=True)
    parser.add_argument('--after-owner-record', type=Path)
    parser.add_argument('--runtime-profile', type=Path, required=True)
    parser.add_argument('--actor-contract', choices=[V1,V2], required=True)
    args = parser.parse_args()
    campaign, owner, out = [path.resolve() for path in (args.campaign, args.owner_record, args.output)]
    if not all(path.is_relative_to(ROOT/'reports') for path in (campaign, owner, out)) or owner.name != 'launch.json':
        parser.error('Canonical reports campaign/launch.json and fresh output directory required')
    if args.after_owner_record is not None and args.after_owner_record.resolve() != owner:
        parser.error('Wait target must be the exact audited owner-record')
    out.mkdir(parents=True, exist_ok=False)
    state = dict(status='starting', started_utc=datetime.now(timezone.utc).isoformat(), scope=__doc__)
    save(out/'run.json', state)
    stop, thread = threading.Event(), None
    token_observation, monitor_errors = [], []
    try:
        profile_path = args.runtime_profile.resolve()
        if not profile_path.is_relative_to(ROOT/'reports'):
            raise ValueError('Runtime profile must remain in reports')
        profile_raw = profile_path.read_bytes()
        profile = validate_profile(json.loads(profile_raw))
        (out/'runtime-profile.json').write_bytes(profile_raw)
        ticks = int(Path('/proc/self/stat').read_text().rsplit(')', 1)[1].split()[19])
        reviewer = bind_host_role(capture_generation(os.getpid(), ticks,
            review_command(campaign, owner, out, profile_path, profile, actor_contract=args.actor_contract, wait=args.after_owner_record is not None)), 'reviewer', profile)
        save(out/'reviewer-live-runtime.json', reviewer)
        until = time.monotonic()+30
        while not (campaign/'run.json').is_file():
            if time.monotonic() > until: raise ValueError('Actual campaign admission not recorded')
            time.sleep(.05)
        admission = json.loads((campaign/'run.json').read_bytes())
        required = {'labenv/cfps_runtime_binding_v2.py', 'labenv/cfps_contract_terminal_v1.py', 'scripts/review_cfps_contract_terminal_v1.py'}
        if not required.issubset(admission['source_sha256']):
            raise ValueError('Strict wrapper was not part of the actual actor admission')
        hashes = admission['source_sha256']
        for name, sha in hashes.items():
            source = (ROOT/name).resolve()
            if not source.is_relative_to(ROOT): raise ValueError('Admitted source escaped repository')
            raw = source.read_bytes()
            if hashlib.sha256(raw).hexdigest() != sha or (campaign/'frozen'/name).read_bytes() != raw:
                raise ValueError('Actual admitted source changed before owner review')
            target = out/'sources'/name; target.parent.mkdir(parents=True, exist_ok=True); target.write_bytes(raw)
        def guard():
            validate_profile(profile)
            if profile_path.read_bytes() != profile_raw or (out/'runtime-profile.json').read_bytes() != profile_raw:
                raise ValueError('Exact runtime profile changed during independent review')
            for name, sha in hashes.items():
                if any(hashlib.sha256(path.read_bytes()).hexdigest() != sha
                       for path in (ROOT/name, campaign/'frozen'/name, out/'sources'/name)):
                    raise ValueError('Strict owner review source currentness failed')
        guard()
        launch = json.loads(owner.read_bytes())
        if len(launch.get('jobs', [])) != 1: raise ValueError('Exact single supervisor required')
        job = launch['jobs'][0]
        if active_generation(job['pid'], job['start_ticks']):
            proof = capture_outer(owner, profile)
        else:
            proof = json.loads((owner.parent/'preterminal-live-generations.json').read_bytes())
        save(out/'preterminal-live-generations.json', proof)
        design = json.loads((campaign/'design.json').read_bytes())
        if design['actor_contract'] != get_contract(args.actor_contract).name:
            raise ValueError('Actual campaign contract differs from explicit review contract')
        expected = campaign_command(campaign, design['model_service'], profile, configuration=design['configuration'],
                                    max_output_tokens=design['max_output_tokens'], actor_contract=args.actor_contract)
        if (job['command'] != supervisor_command(owner, expected, profile) or proof['child']['command'] != expected
                or proof['child']['pid'] != admission['coordinator_pid']):
            raise ValueError('Observed owner does not control the exact configured campaign')
        state.update(status='observing_exact_actor_and_token_owner', source_sha256=hashes)
        save(out/'run.json', state)
        def monitor():
            while not stop.is_set():
                try:
                    observation = capture_token(campaign, proof['child']['pid'], profile)
                    if observation is not None:
                        token_observation.append(observation)
                        save(out/'token-preterminal-live-generation.json', observation)
                        return
                except (FileNotFoundError, ProcessLookupError):
                    pass
                except Exception as exc:
                    monitor_errors.append(repr(exc)); return
                stop.wait(.05)
        if args.after_owner_record is not None:
            thread = threading.Thread(target=monitor, name='cfps-token-owner-observer', daemon=True); thread.start()
            def progress(value):
                state['dependency'] = value; save(out/'run.json', state)
            wait_for_owner(owner, on_observation=progress)
            stop.set(); thread.join()
        elif active_generation(job['pid'], job['start_ticks']):
            raise ValueError('Owner remains active; supply exact --after-owner-record to wait')
        if not token_observation:
            saved = owner.parent/'token-preterminal-live-generation.json'
            if saved.is_file(): token_observation.append(json.loads(saved.read_bytes()))
        if monitor_errors or not token_observation:
            raise ValueError('No exact live token-worker observation: '+str(monitor_errors))
        save(out/'token-preterminal-live-generation.json', token_observation[0])
        guard()
        result = assess_terminal(campaign, owner, proof, token_observation[0], profile_path, reviewer, actor_contract=args.actor_contract)
        guard()
        for path in (out/'preterminal-live-generations.json', out/'token-preterminal-live-generation.json',
                     out/'reviewer-live-runtime.json', out/'runtime-profile.json'):
            result['input_sha256'][str(path.relative_to(ROOT))] = hashlib.sha256(path.read_bytes()).hexdigest()
        result['review_source_sha256'] = hashes
    except Exception as exc:
        result = dict(status='failed', execution_integrity_passed=False, terminal_supervisor_qualified=False,
            recorded_source_recommendation_completed=False, physical_execution_qualified=False,
            empirical_prediction_qualified=False, new_biological_discovery_qualified=False,
            causal_agent_benefit_qualified=False, model_inference_started=False, gpu_started=False, error=repr(exc))
    finally:
        stop.set()
        if thread is not None: thread.join()
    save(out/'qualification.json', result)
    state.update(status='completed' if result['execution_integrity_passed'] else 'failed',
                 finished_utc=datetime.now(timezone.utc).isoformat())
    save(out/'run.json', state)
    print(result['status'], 'owner closure; recommendation:', result['recorded_source_recommendation_completed'])
    return 0 if result['execution_integrity_passed'] else 1


if __name__ == '__main__': raise SystemExit(main())

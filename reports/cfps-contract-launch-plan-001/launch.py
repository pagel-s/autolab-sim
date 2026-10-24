"""Reviewed reports-only launcher; starts no process without --execute and gate166.

One fresh local scientific actor137 plus contemporaneous strict reviewer138.
No service/runtime changes, existing-job interruption or scientific recovery.
"""
import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import time
import traceback

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from labenv.cfps_runtime_binding_v2 import (prepare_profile, validate_profile, environment,
    supervisor_command, sha, bind_host_role)
from labenv.cfps_contract_terminal_v1 import campaign_command, review_command, capture_outer
from labenv.cfps_actor_contract_v1 import V2
from labenv.cfps_structured_terminal_v1 import capture_generation, capture_outer as raw_outer
from labenv.quantized_cpu_inference import NativeCPUModel
from labenv.cfps_contract_audit_v1 import MODEL, MODEL_SHA256, REVISION

PLAN = Path(__file__).resolve().parent
PROFILE = ROOT/'reports/cfps-contract-runtime-001/profile.json'
CAMPAIGN = ROOT/'reports/cfps-contract-agent-001'
OWNER = ROOT/'reports/development-owned-qualification-137'
REVIEW = ROOT/'reports/cfps-contract-agent-review-001'
REVIEW_OWNER = ROOT/'reports/development-owned-qualification-138'
SERVICE = ROOT/'reports/local-cpu-quant-agent-002'
GATE = ROOT/'reports/software-qualification-166/qualification.json'


def save(path, value):
    temp = path.with_suffix('.tmp'); temp.write_text(json.dumps(value, indent=2, allow_nan=False)+'\n'); temp.replace(path)


def launch_owned(owner, command, output, profile, child_environment):
    actual = supervisor_command(owner/'launch.json', command, profile)
    with (owner/'supervisor.log').open('xb') as log:
        process = subprocess.Popen(actual, cwd=ROOT, env=child_environment, stdin=subprocess.DEVNULL,
            stdout=log, stderr=subprocess.STDOUT, start_new_session=True)
    until = time.monotonic()+10
    while True:
        try:
            ticks = int((Path('/proc')/str(process.pid)/'stat').read_text().rsplit(')', 1)[1].split()[19])
            host = capture_generation(process.pid, ticks, actual)
            host = bind_host_role(host, 'supervisor', profile)
            break
        except (FileNotFoundError, ProcessLookupError, ValueError):
            if process.poll() is not None or time.monotonic() >= until:
                raise RuntimeError('Supervisor did not expose its exact live generation')
            time.sleep(.02)
    receipt = dict(recorded_utc=datetime.now(timezone.utc).isoformat(),
        jobs=[dict(pid=process.pid, start_ticks=ticks, command=actual)], output=str(output),
        runtime_binding=dict(path=str(PROFILE), sha256=sha(PROFILE)),
        launcher=dict(path=str(Path(__file__).resolve()), sha256=sha(__file__)),
        scope='Exact fresh bounded local CFPS actor or its contemporaneous strict reviewer; no scientific outcome inferred.')
    save(owner/'launch.json', receipt)
    save(owner/'supervisor-preterminal.json', host)
    (owner/'launcher.py').write_bytes(Path(__file__).read_bytes())
    return receipt


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--execute', action='store_true')
    args = parser.parse_args()
    profile = prepare_profile()
    actor = campaign_command(CAMPAIGN, SERVICE, profile, actor_contract=V2)
    review = review_command(CAMPAIGN, OWNER/'launch.json', REVIEW, PROFILE, profile, actor_contract=V2)
    if not args.execute:
        print(json.dumps(dict(status='plan_only_no_processes_started', actor=actor, review=review,
            gate=str(GATE), fresh_paths={str(path): not path.exists() for path in (PROFILE, CAMPAIGN, OWNER, REVIEW, REVIEW_OWNER)}), indent=2))
        return 0
    result = dict(status='checking_release_gate', started_utc=datetime.now(timezone.utc).isoformat(),
        no_model_request_by_launcher=True, no_gpu_work_by_launcher=True, actor_command=actor, review_command=review)
    save(PLAN/'launch-result.json', result)
    try:
        if Path(sys.executable).resolve() != Path(profile['roles']['actor']['executable']).resolve():
            raise ValueError('Launch with the qualified isolated interpreter, never host Python')
        gate = json.loads(GATE.read_bytes())
        if (gate.get('status') != 'passed' or any(gate.get(k) != 0 for k in ('failures', 'errors', 'skipped'))
            or gate.get('sources_unchanged_during_run') is not True or gate.get('test_count', 0) <= 0):
            raise ValueError('Whole software166 has not passed cleanly')
        for name, expected in gate['source_sha256'].items():
            path = (ROOT/name).resolve()
            if not path.is_relative_to(ROOT) or sha(path) != expected:
                raise ValueError('Software166 source bytes changed: '+name)
        result['software166_sha256'] = sha(GATE)
        declared = json.loads((PLAN/'plan.json').read_bytes())
        if sha(__file__) != declared['launcher']['sha256']:
            raise ValueError('Reviewed launcher bytes changed')
        for name, expected in declared['contract_source_sha256'].items():
            if sha(ROOT/name) != expected or (name.endswith('.py') and gate['source_sha256'].get(name) != expected):
                raise ValueError('Reviewed contract source absent or changed: '+name)
        for path in (PROFILE, CAMPAIGN, OWNER, REVIEW, REVIEW_OWNER):
            if path.exists(): raise ValueError('Refuse existing fresh-run path: '+str(path))
        validate_profile(profile)
        PROFILE.parent.mkdir(parents=True, exist_ok=False)
        PROFILE.write_text(json.dumps(profile, indent=2)+'\n')
        OWNER.mkdir(parents=True, exist_ok=False); REVIEW_OWNER.mkdir(parents=True, exist_ok=False)
        # A host-only service identity check, with no HTTP/completion or model
        # generation. Preserve exact deployment copies and current generation.
        native = NativeCPUModel(SERVICE, OWNER/'service-prelaunch-proof', root=ROOT)
        if native.model_id != MODEL or native.revision != REVISION or native.runtime['model_sha256'] != MODEL_SHA256:
            raise ValueError('Existing pinned CPU service identity changed')
        save(OWNER/'service-prelaunch-identity.json', native.identity())
        child_environment = environment(profile)
        # Detached supervisors own their children; do not inherit an unrelated
        # caller's ephemeral parent-watch identity. run_owned supplies each
        # actor/reviewer/token child its genuine immediate supervisor PID.
        child_environment.pop('AUTOLAB_OWNED_COMMAND_PARENT_PID', None)
        result['detached_supervisor_parent_watch_unset'] = True
        actual_owner = launch_owned(OWNER, actor, CAMPAIGN, profile, child_environment)
        result.update(status='actor_launched', actor=actual_owner); save(PLAN/'launch-result.json', result)
        outer = capture_outer(OWNER/'launch.json', profile)
        save(OWNER/'preterminal-live-generations.json', outer)
        actual_review = launch_owned(REVIEW_OWNER, review, REVIEW, profile, child_environment)
        reviewer = raw_outer(REVIEW_OWNER/'launch.json')
        reviewer['supervisor'] = bind_host_role(reviewer['supervisor'], 'supervisor', profile)
        reviewer['child'] = bind_host_role(reviewer['child'], 'reviewer', profile)
        save(REVIEW_OWNER/'preterminal-live-generations.json', reviewer)
        result.update(status='actor_and_contemporaneous_reviewer_launched', review=actual_review,
            actor_preterminal_sha256=sha(OWNER/'preterminal-live-generations.json'),
            reviewer_preterminal_sha256=sha(REVIEW_OWNER/'preterminal-live-generations.json'),
            scientific_outcome=None, qualification_inferred=False,
            finished_utc=datetime.now(timezone.utc).isoformat())
        save(PLAN/'launch-result.json', result)
        print(json.dumps({key: result[key] for key in ('status', 'actor', 'review')}, indent=2))
        return 0
    except BaseException as exc:
        result.update(status='failed_no_automatic_process_intervention', error=repr(exc), traceback=traceback.format_exc(),
            scientific_outcome=None, qualification_inferred=False, finished_utc=datetime.now(timezone.utc).isoformat())
        save(PLAN/'launch-result.json', result)
        raise


if __name__ == '__main__': raise SystemExit(main())

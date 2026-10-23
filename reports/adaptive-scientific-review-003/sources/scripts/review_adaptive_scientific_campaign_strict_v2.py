"""Fresh strict owner/source/full-token sidecar after the actual actor exits."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT))
from labenv.owned_command import run_owned, watch_parent
from labenv.owned_job_dependency import wait_for_owner
from labenv.adaptive_scientific_strict_audit_v2 import audit


def main():
    watch_parent(); parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--campaign', type=Path, required=True); parser.add_argument('--owner', type=Path, required=True)
    parser.add_argument('--observation', type=Path, required=True); parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--service', type=Path, default=ROOT/'reports/local-cpu-quant-agent-002'); args = parser.parse_args()
    out = args.output.resolve(); out.mkdir(parents=True, exist_ok=False)
    names = ['scripts/review_adaptive_scientific_campaign_strict_v2.py', 'labenv/adaptive_scientific_strict_audit_v2.py', 'labenv/adaptive_scientific_campaign_audit.py',
             'labenv/adaptive_scientific_campaign.py', 'labenv/adaptive_material_provider.py', 'labenv/native_token_assessment.py', 'scripts/qualify_native_token_integrity.py',
             'labenv/quantized_cpu_inference.py', 'labenv/owned_command.py', 'labenv/owned_job_dependency.py']
    names.extend(['vendor/llama.cpp-cpu/tools/server/server-context.cpp', 'vendor/llama.cpp-cpu/tools/server/README.md'])
    actor = json.loads((args.campaign/'admission-snapshot.json').read_text()); names = sorted(set(names) | set(actor['source_sha256']))
    bound = {}
    for name in names:
        raw = (ROOT/name).read_bytes(); target = out/'sources'/name; target.parent.mkdir(parents=True, exist_ok=True); target.write_bytes(raw); bound[name] = hashlib.sha256(raw).hexdigest()
    frozen = {}
    for path in [args.owner/'launch.json', args.campaign/'admission-snapshot.json', *args.observation.glob('*.json')]:
        name = str(path.resolve().relative_to(ROOT)); raw = path.read_bytes(); target = out/'frozen'/name; target.parent.mkdir(parents=True, exist_ok=True); target.write_bytes(raw); frozen[name] = hashlib.sha256(raw).hexdigest()
    report = dict(schema_version='adaptive-strict-review-admission-2', status='waiting_for_exact_actor_exit', started_utc=datetime.now(timezone.utc).isoformat(), source_sha256=bound, frozen_input_sha256=frozen,
                  inference_started=False, physics_started=False, scientific_success_inferred=False)
    def save():
        temp = out/'run.tmp'; temp.write_text(json.dumps(report, indent=2, allow_nan=False)+'\n'); temp.replace(out/'run.json')
    def guard():
        for name, expected in bound.items():
            if any(hashlib.sha256(p.read_bytes()).hexdigest() != expected for p in (ROOT/name, out/'sources'/name)): raise ValueError('Strict review source changed')
        for name, expected in frozen.items():
            if any(hashlib.sha256(p.read_bytes()).hexdigest() != expected for p in (ROOT/name, out/'frozen'/name)): raise ValueError('Strict review frozen admission/observation changed')
    save()
    try:
        guard()
        def observe(value): report['dependency'] = value; save()
        wait_for_owner(args.owner/'launch.json', on_observation=observe); guard()
        report['status'] = 'independently_decoding_full_terminal_native_wire'; save()
        command = [sys.executable, '-X', 'faulthandler', '-u', str(ROOT/'scripts/qualify_native_token_integrity.py'), '--service', str(args.service.resolve()), '--wire', str((args.campaign/'model-wire').resolve()), '--output', str(out/'token-review')]
        owner = run_owned(command, out/'token-review-owner', cwd=ROOT); guard()
        report['token_owner'] = owner; save()
        result = audit(args.campaign, ROOT, args.owner, args.observation, out/'token-review'); guard()
        clean = owner['status'] == 'exited' and owner['returncode'] == 0 and not owner.get('termination_signal') and not owner.get('interruption_signal') and owner['stopped'] is True
        result['checks'].append(dict(name='owned_independent_token_review_clean_exit', passed=clean))
        if not clean:
            from labenv.adaptive_scientific_strict_audit_v2 import mask_qualification_flags
            result = mask_qualification_flags(result, False); result.update(status='not_qualified', outcome='unverified', execution_integrity_passed=False)
        (out/'qualification.json').write_text(json.dumps(result, indent=2, allow_nan=False)+'\n'); report.update(status=result['status'], execution_integrity_passed=result['execution_integrity_passed'])
        return 0 if result['execution_integrity_passed'] else 1
    except BaseException as exc: report.update(status='failed', error=repr(exc)); raise
    finally: report['finished_utc'] = datetime.now(timezone.utc).isoformat(); save()


if __name__ == '__main__': raise SystemExit(main())

"""Authorized ONCE retained-array replay/metadata preflight, not V5 qualification."""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from labenv import contact_short_cycle_audit_v5 as audit

OUT=Path(__file__).resolve().parent
if (OUT/'invocation.json').exists():raise SystemExit('Refusing repeated actual retained-data preflight')
record=dict(status='actual_retained_data_preflight_issued_once',started_utc=datetime.now(timezone.utc).isoformat(),
    command=[sys.executable,*sys.argv],immutable_V3_numerical_replay_invocations_issued=1,
    actual_V5_assessment_invocations=0,fake_software174_gate=False,SDK_calls=0,model_calls=0,physical_steps=0)
(OUT/'invocation.json').write_text(json.dumps(record,indent=2)+'\n')
archive=audit.Archive(ROOT)
focused=archive.json('reports/native-contact-short-cycle-audit-v5-preflight-001/assessment.json')
sources=focused['source_sha256']
for name,digest in dict(audit.IMMUTABLE_SOURCES,**audit.PRIOR_OPERATIONAL_SOURCES,**sources).items():
    path,data=archive.pin(name,digest)
    target=OUT/'sources'/name;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(data)
original=archive.json(audit.ORIGINAL,audit.ORIGINAL_SHA256)
prior=audit.verify_prior_operational_refusal(archive,original)
anchor=audit.verify_supplemental_anchor(archive)
campaign=ROOT/audit.CAMPAIGN;owner=ROOT/audit.OWNER/'launch.json';host=ROOT/audit.OWNER/'host-observations.json'
replay=audit.v3.assess_campaign(campaign,owner,host,root=ROOT)
integer_digest_keys=sum(sum(type(k) is int for k in c['last_iteration_state_sha256']) for c in replay['cases'].values())
assert integer_digest_keys==2160
assert audit.validate_v3_refusal(original,replay,missing_exists=(ROOT/audit.MISSING).exists())
canonical=audit.strict_json_value(replay)
canonical_path=OUT/'recomputed-v3-core.json'
canonical_path.write_text(json.dumps(canonical,indent=2,allow_nan=False)+'\n')
archive.pin(canonical_path)
for name,digest in replay['input_sha256'].items():archive.pin(name,digest)
missing=audit.verify_exact_old_ownership_refusal(archive,campaign,owner,host)
ownership=audit.audit_existing_operational_closure(archive)
for name,digest in list(archive.inputs.items()):archive.pin(name,digest)
sdk=[name for name in sys.modules if name in ('newton','warp') or name.startswith(('newton.','warp.'))]
assert sdk==[]
result=dict(status='passed_actual_retained_numeric_and_operational_preflight_only',
    started_utc=record['started_utc'],finished_utc=datetime.now(timezone.utc).isoformat(),
    source_sha256=sources,input_sha256=archive.inputs,integer_step_digest_keys_checked=2160,
    strict_JSON_roundtrip_original_core_exact=True,original_V3_status=original['status'],prior_V4_status=prior['status'],
    original_V3_refusal_preserved=True,prior_V4_refusal_preserved=True,
    ownership=ownership,original_missing_callsite=missing,pre_v4_supplemental_anchor=anchor,
    cases={name:case['metrics'] for name,case in replay['cases'].items()},refinement=replay['refinement'],
    immutable_V3_numerical_replay_invocations_issued=1,immutable_V3_numerical_replay_invocations_returned=1,
    actual_V5_assessment_invocations=0,software174_qualified=False,fake_software174_gate=False,
    SDK_modules_loaded=sdk,SDK_calls=0,model_calls=0,physical_steps=0,
    force_acquisition_qualified=False,bounded_cpu_short_cycle_numerical_qualified=False,
    scope='Explicitly authorized bounded actual retained-data V3 replay through the new strict JSON comparator, plus real145 operational closure. No V5 campaign assessment, fake174 gate, physics rerun or qualification. Both prior failed receipts remain unchanged.')
(OUT/'qualification.json').write_text(json.dumps(result,indent=2,allow_nan=False)+'\n')
record.update(status='completed_preflight_only',finished_utc=result['finished_utc'],exit_code=0,
    qualification_sha256=hashlib.sha256((OUT/'qualification.json').read_bytes()).hexdigest())
(OUT/'invocation.json').write_text(json.dumps(record,indent=2)+'\n')
print(json.dumps(dict(status=result['status'],input_count=len(archive.inputs),integer_step_digest_keys_checked=2160,
    original_V3_status=original['status'],prior_V4_status=prior['status'],SDK_modules_loaded=sdk)))

"""Authorized actual145 metadata-only preflight; never run the V4 assessor."""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from labenv.contact_short_cycle_audit_v4 import (
    Archive,CAMPAIGN,IMMUTABLE_SOURCES,OWNER,audit_existing_operational_closure,
    verify_exact_old_ownership_refusal,verify_supplemental_anchor,
)

out=Path(__file__).resolve().parent
if (out/'qualification.json').exists():raise SystemExit('Refusing repeated metadata preflight')
started=datetime.now(timezone.utc).isoformat()
archive=Archive(ROOT)
focused=archive.json('reports/native-contact-short-cycle-audit-v4-preflight-002/assessment.json')
sources=focused['source_sha256']
for name,digest in dict(IMMUTABLE_SOURCES,**sources).items():
    path,data=archive.pin(name,digest)
    target=out/'sources'/name;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(data)
anchor=verify_supplemental_anchor(archive)
ownership=audit_existing_operational_closure(archive)
missing=verify_exact_old_ownership_refusal(archive,ROOT/CAMPAIGN,ROOT/OWNER/'launch.json',ROOT/OWNER/'host-observations.json')
for name,digest in list(archive.inputs.items()):archive.pin(name,digest)
sdk=[name for name in sys.modules if name in ('newton','warp') or name.startswith(('newton.','warp.'))]
assert sdk==[] and ownership['exact_clean_generations']==6
result=dict(status='passed_actual_operational_metadata_only',started_utc=started,
    finished_utc=datetime.now(timezone.utc).isoformat(),source_sha256=sources,
    immutable_source_sha256=IMMUTABLE_SOURCES,input_sha256=archive.inputs,
    ownership=ownership,original_missing_callsite=missing,pre_v4_supplemental_anchor=anchor,
    SDK_modules_loaded=sdk,SDK_calls=0,model_calls=0,physical_steps=0,
    V3_numerical_replays=0,actual_V4_assessment_invocations=0,
    force_acquisition_qualified=False,bounded_cpu_short_cycle_numerical_qualified=False,
    software173_qualified=False,scope='Only actual existing145 prelaunch/approval/launch/owner/host/source/input closure and exact missing old-ownership callsite. No fake173 gate, no numerical replay, no V4 qualification, no source/receipt mutation.')
(out/'qualification.json').write_text(json.dumps(result,indent=2,allow_nan=False)+'\n')
print(json.dumps(dict(status=result['status'],bound_inputs=len(archive.inputs),exact_clean_generations=6,SDK_modules_loaded=sdk)))

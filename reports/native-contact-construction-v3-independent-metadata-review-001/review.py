"""Rebind actual172 metadata without importing or constructing any SDK model."""
from datetime import datetime, timezone
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from labenv.contact_short_cycle_audit_v1 import Archive
from labenv.contact_short_cycle_audit_v2 import validate_software_domain, verify_bootstrap_binding, verify_retained141_refusal
from labenv.contact_short_cycle_audit_v3 import verify_retained143_refusal

folder=ROOT/'reports/native-contact-construction-v3-admission-preflight-002'
archive=Archive(ROOT)
q=archive.json(folder/'qualification.json')
archive.copies(q['input_sha256'],folder/'frozen')
archive.copies(q['source_sha256'],folder/'sources')
gate=archive.json(q['software_gate'],q['software_gate_sha256'])
independent=archive.json('reports/python-runtime-independent-review-009/review.json')
terminal=archive.json('reports/python-runtime-independent-review-009/postterminal-review.json')
checks=[dict(name='actual172_1324tests916sources_newmode_and_independent_review',passed=
    gate['status']=='passed' and gate['test_count']==1324 and len(gate['source_sha256'])==916
    and gate['qualification_mode']=='fresh_process_per_test_module_v1'
    and independent['status']==terminal['status']=='passed'
    and independent['test_count']==1324 and independent['module_count']==236
    and independent['baseline_test_count']==1311 and independent['new_test_count']==13
    and terminal['generation_count']==238),
    dict(name='metadata_only_zeroSDK_models_workers',passed=q['status']=='passed_actual_admission_metadata_only'
    and q['SDK_calls']==q['model_constructions']==q['worker_processes_started']==0
    and q['SDK_modules_loaded']==[] and q['actual_construction_qualified'] is False),
    dict(name='all_current_and_frozen_239input21source_bindings',passed=len(q['input_sha256'])==239
    and len(q['source_sha256'])==21 and q['all_current_and_frozen_input_source_bytes_verified'] is True),
    dict(name='only_exact_prior_nativebootstrap_outside_global172',passed=validate_software_domain(gate,q['source_sha256'])),
    dict(name='failed141_and143_outcomes_retained',passed=verify_retained141_refusal(archive,q)
        and verify_retained143_refusal(archive,q))]
binding=verify_bootstrap_binding(archive,q,folder)
checks.append(dict(name='explicit135_bootstrap_chain_current_and_frozen',passed=binding['exact_current_and_frozen_verified']
    and binding['software_gate_exercised_native_bootstrap'] is False))
archive.pin(folder/'run.py')
for name,digest in list(archive.inputs.items()):archive.pin(name,digest)
report=dict(schema_version='native-contact-construction-v3-independent-metadata-review-1',
    status='passed' if all(row['passed'] for row in checks) else 'failed',checks=checks,check_count=len(checks),
    reviewed_utc=datetime.now(timezone.utc).isoformat(),input_sha256=archive.inputs,
    SDK_modules_loaded=[name for name in ('newton','warp') if name in sys.modules],SDK_calls=0,model_calls=0,
    actual_construction_qualified=False,force_acquisition_qualified=False,numerical_profile_qualified=False,
    scope='Original actual172 source/input/runtime admission metadata only; actual144 construction is assessed separately.')
(Path(__file__).parent/'review.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(dict(status=report['status'],check_count=len(checks),SDK_modules_loaded=report['SDK_modules_loaded'])))

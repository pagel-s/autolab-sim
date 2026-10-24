"""Actual172 metadata only. No native SDK import, model, worker or time step."""
from pathlib import Path
import hashlib,json,sys
from datetime import datetime,timezone
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT));OUT=Path(__file__).resolve().parent
from scripts import probe_native_contact_construction_cpu_v3 as entry
from labenv.contact_stationarity_cpu_assessment_v1 import clean_owned_exit
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
assert not (OUT/'qualification.json').exists()
gate=json.loads(entry.SOFTWARE_GATE.read_text())
assert gate['status']=='passed' and gate['failures']==gate['errors']==gate['skipped']==0
assert gate['sources_unchanged_during_run'] is True and clean_owned_exit(gate['supervision'])
assert gate['qualification_mode']=='fresh_process_per_test_module_v1' and gate['production_full_suite_qualified'] is True and gate['production_scope'] is True
assert gate['test_id_coverage']['baseline_test_count']==1311 and gate['test_id_coverage']['baseline_missing_test_ids']==[]
review=json.loads((ROOT/'reports/python-runtime-independent-review-009/review.json').read_text())
assert review['status']=='passed'
pins,job,binding,geometry=entry.freeze_inputs(OUT)
sources=entry.source_snapshot(OUT/'sources',sdk=False)
pins.update(entry.freeze_software_gate(OUT,sources,binding))
rest,tets,reference=entry.load_geometry(OUT,geometry)
assert entry.verify_copies(OUT/'frozen',pins) and entry.verify_copies(OUT/'sources',sources)
ordinary={n:d for n,d in sources.items() if Path(n).parts[0] in ('labenv','scripts','integrations')}
missing={n:d for n,d in ordinary.items() if gate['source_sha256'].get(n)!=d}
assert missing=={entry.previous.BOOTSTRAP:entry.previous.BOOTSTRAP_SHA256}
assert sources['labenv/contact_short_cycle_audit_v3.py']=='b5b50acc16fc87ca1ebd9d56760db9886ca5ac7bcdc4abd4cc28055a5f715929'
loaded=[name for name in sys.modules if name=='newton' or name.startswith('newton.') or name=='warp' or name.startswith('warp.')]
assert not loaded
own=['labenv/contact_short_cycle_construction_v3.py','scripts/probe_native_contact_construction_cpu_v3.py','scripts/probe_native_contact_short_cycle_cpu_v3.py','tests/test_contact_short_cycle_construction_v3.py','labenv/contact_short_cycle_audit_v3.py','scripts/assess_native_contact_short_cycle_cpu_v3.py']
assert all(gate['source_sha256'][n]==sha(ROOT/n) for n in own)
report=dict(schema_version='native-contact-construction-actual-admission-preflight-1',status='passed_actual_admission_metadata_only',created_utc=datetime.now(timezone.utc).isoformat(),software_gate=str(entry.SOFTWARE_GATE.relative_to(ROOT)),software_gate_sha256=sha(entry.SOFTWARE_GATE),test_count=gate['test_count'],ordinary_gate_source_count=len(gate['source_sha256']),input_sha256=pins,source_sha256=sources,all_current_and_frozen_input_source_bytes_verified=True,sole_separately_qualified_source=missing,native_bootstrap_source_binding=binding,construction_geometry_input=geometry,rest_shape=list(rest.shape),tetrahedra_shape=list(tets.shape),SDK_modules_loaded=loaded,SDK_calls=0,model_constructions=0,worker_processes_started=0,actual_construction_qualified=False,numerical_profile_qualified=False,scope='Fresh actual172 receipt and exact pre-admission source/input closure only; no native SDK execution or worker started.')
(OUT/'qualification.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps({k:report[k] for k in ('status','software_gate_sha256','test_count','ordinary_gate_source_count','SDK_calls','worker_processes_started')}),flush=True)

"""Independent original-model-wire to fresh physical-delivery correspondence.

No simulation, model inference, repair or successful-science claim is generated.
"""
from datetime import datetime,timezone
import hashlib
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from scripts.audit_room_decision_workspace import audit_run as audit_authorship
from labenv.room_plan_audit import audit_run as audit_physics
from labenv.room_procedure_evidence import evidence_input

folder=ROOT/'reports/native-room-probe-transfer-003';files={};checks=[]
def read(path,expected=None):
    path=Path(path).resolve()
    evidence_input(ROOT,str(path.relative_to(ROOT)))
    raw=path.read_bytes();sha=hashlib.sha256(raw).hexdigest()
    if expected is not None and sha!=expected:raise ValueError('Changed evidence '+str(path))
    files[str(path.relative_to(ROOT))]=sha
    return raw
def data(path,expected=None):return json.loads(read(path,expected))
def check(name,value):checks.append(dict(name=name,passed=bool(value)))

q=data(folder/'qualification.json');probe=ROOT/q['source_probe'];original=data(probe/'probe.json');author=data(probe/'author.json')
plan=data(folder/'plan.json');actual=data(folder/'execution/plan.json');cases=data(folder/'frozen-evaluation-cases.json')
physical=data(folder/'execution/session/physical/qualification.json');owner=data(folder/'execution/session/session.json')
for name,digest in q['source_sha256'].items():read(folder/name,digest)
for name,digest in q['original_inputs_sha256'].items():read(ROOT/name,digest)
for name,digest in q['frozen_inputs_sha256'].items():read(folder/name,digest)
saved_author=data(folder/'authorship-audit.json');saved_physics=data(folder/'execution/room-plan-audit.json',q['physical_audit_sha256'])
a=audit_authorship(probe);p=audit_physics(folder/'execution')
check('actual_wire_authorship_recomputed',a['status']=='passed'and a['checks']and all(c['passed']for c in a['checks']))
check('native_delivery_audit_recomputed',p['execution_integrity_passed']is True and p['checks']and all(c['passed']for c in p['checks']))
check('saved_authorship_assessment_matches_recomputed_inputs',saved_author['input_sha256']==a['input_sha256']and saved_author['checks']==a['checks'])
check('saved_native_assessment_matches_recomputed_checks',saved_physics['checks']==p['checks'])
check('original_model_plan_delivered_without_repair',q['status']=='executed'and original['status']=='executed'and original['authorship_status']=='authored'and author['status']=='authored'and plan==actual==original['plan']==author['plan'])
check('same_pinned_model_revision',q['model']==original['model']and q['model_revision']==original['model_revision'])
check('no_fresh_model_or_rehearsal_benefit_claim',q['new_inference_calls']==0 and q['reference_motion']is True and q['rehearsal_benefit_established']is False)
check('exact_frozen_physical_evaluation_cases',cases['split']=='evaluation'and cases==physical['physical_cases'])
phase=ROOT/q['source_revision_context']['source_phase'];development=data(phase/'session/physical/qualification.json')['physical_cases']
check('separate_development_and_evaluation_identities',development['split']=='development'and not({c['id']for c in cases['cases']}&{c['id']for c in development['cases']}))
check('clean_terminal_native_owner',physical['status']=='evaluated'and physical['all_episodes_terminal']is True and owner['status']=='completed'and owner['returncode']==0 and owner['shutdown']['stopped']is True)
summary={key:p[key]for key in('scientific_valid_episodes','scientific_invalid_episodes','scientific_unscored_episodes')}
check('outcomes_preserved_without_success_relabeling',q['scientific_summary']==summary)
reserved=data(probe/original['reserved_evaluation']['snapshot'])
check('evaluation_reserved_before_inference',original['reserved_evaluation']['passed_to_model']is False and cases==reserved)
check('all_four_operational_archives_separate_from_validity',len(physical['completed_episodes'])==4 and all(e['terminal_evaluation']['operational_success']is True for e in physical['completed_episodes']))
for name,digest in a['input_sha256'].items():read(ROOT/name,digest)
for name,digest in p['input_sha256'].items():read(folder/'execution'/name,digest)
sources=['scripts/audit_room_decision_workspace.py','labenv/room_plan_audit.py','labenv/room_rehearsal_tool_audit.py']
result=dict(status='correspondence_verified_mixed_scientific_outcomes'if all(c['passed']for c in checks)else'failed_correspondence',recorded_utc=datetime.now(timezone.utc).isoformat(),scope=__doc__,checks=checks,authorship_checks=len(a['checks']),physical_checks=len(p['checks']),physical_steps=physical['steps'],scientific_summary=summary,input_sha256=files,source_sha256={name:hashlib.sha256((ROOT/name).read_bytes()).hexdigest()for name in sources},review_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),limits=['Developmental revision from known earlier physical evidence, not a new agent-selected rehearsal campaign.','One seven-command revised procedure ran unchanged in four reserved furnished-room cases; two conclusions were valid and two invalid. This is not a counterbalanced agent-benefit study.','Reference odometry/IK execute motion; no comparative rehearsal or autonomous-science benefit established.'])
(Path(__file__).parent/'qualification.json').write_text(json.dumps(result,indent=2,allow_nan=False)+'\n')
print(result['status'],len(checks),'chain checks;',len(a['checks']),'authorship and',len(p['checks']),'physical checks')
if not all(c['passed']for c in checks):raise RuntimeError('Independent model/physical correspondence failed')

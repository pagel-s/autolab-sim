"""Retained-result closure only; never replay physics or overwrite an assessor."""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2]
OUT=Path(__file__).resolve().parent
inputs={};checks=[]
def pin(name,digest=None):
    p=Path(name);p=p if p.is_absolute() else ROOT/p
    raw=p.read_bytes();actual=hashlib.sha256(raw).hexdigest()
    assert digest is None or actual==digest,str(p)
    inputs[str(p.relative_to(ROOT))]=actual
    return raw
def read(name,digest=None):return json.loads(pin(name,digest))
def check(name,value):
    checks.append(dict(name=name,passed=bool(value)));assert value,name

qname='reports/native-contact-short-cycle-cpu-v5-independent-assessment-001/qualification.json'
q=read(qname,'a9c8017fd17875f3f3a61aaa18e7cf388ac4746a7a6dac535ad843d2d88bb073')
check('actual_V5_schema_status_all7_checks_and_flags',q['schema_version']=='native-contact-short-cycle-independent-audit-5'
    and q['status']=='qualified_bounded_cpu_short_cycle' and q['error'] is None
    and q['check_count']==len(q['checks'])==7 and all(c['passed'] is True for c in q['checks'])
    and q['force_acquisition_qualified'] is q['bounded_cpu_short_cycle_numerical_qualified'] is True)
check('explicit_posthoc_and_both_refusals_preserved',all(q[k] is True for k in
    ('posthoc_operational_audit','original_refusal_preserved','prior_operational_refusal_preserved','numerical_method_and_limits_unchanged'))
    and 'not predeclared before145' in q['operational_audit_scope']
    and 'integer step keys' in q['operational_audit_scope'])
old=read(q['original_assessment_path'],q['original_assessment_sha256'])
prior=read(q['prior_operational_assessment_path'],q['prior_operational_assessment_sha256'])
check('original_Q3_Q4_are_still_not_qualified',old['status']==prior['status']=='not_qualified'
    and old['force_acquisition_qualified'] is prior['force_acquisition_qualified'] is False)
check('entire_serialized_numerical_results_and_refinement_unchanged',all(
    q[k]==old[k]==prior[k] for k in ('cases','refinement','construction_readback_binding','native_bootstrap_source_binding')))
check('all4_profiles2160_steps311040_iterations2500_retained_records',len(q['cases'])==4
    and all(c['metrics']['accepted'] is True and c['metrics']['common_hold_samples']==13 for c in q['cases'].values())
    and sum(c['metrics']['actual_steps'] for c in q['cases'].values())==2160
    and sum(c['metrics']['actual_original_iterations'] for c in q['cases'].values())==311040
    and sum(c['iteration_evidence']['retained_iteration_records'] for c in q['cases'].values())==2500)
check('all4_refinement_pairs_below2percent',q['refinement']['passed'] is True
    and len(q['refinement']['comparisons'])==4 and all(c['passed'] is True and all(v<.02
        for v in c['relative_changes'].values()) for c in q['refinement']['comparisons']))
check('all6_genuine_original_generations_closed',q['ownership']['exact_clean_generations']==6
    and q['ownership']['all_live_frames_bound'] is q['ownership']['all_original_generations_inactive'] is True
    and q['ownership']['original_software_gate']=='reports/software-qualification-172/qualification.json')
for name,digest in q['input_sha256'].items():pin(name,digest)
check('all15515_actual_assessment_inputs_still_exact',len(q['input_sha256'])==15515)
for name,digest in q['review_source_sha256'].items():
    pin(name,digest);pin(Path(qname).parent/'sources'/name,digest)
check('all8_current_and_copied_assessor_sources_exact',len(q['review_source_sha256'])==8)
gate=read(q['software_gate']);review=read('reports/python-runtime-independent-review-011/review.json')
terminal=read('reports/python-runtime-independent-review-011/postterminal-review.json')
check('fresh174_1365tests240modules930sources_and_independent242closure',
    gate['status']==review['status']==terminal['status']=='passed' and gate['test_count']==1365
    and len(gate['source_sha256'])==930 and gate['completed_module_workers']==240
    and review['launch_metadata_admissible'] is True and terminal['generation_count']==242)
invocation=read('reports/native-contact-short-cycle-cpu-v5-independent-assessment-invocation-001/invocation.json')
approval=read(invocation['approval_path'],invocation['approval_sha256'])
check('one_exact_approved_normal_V5_invocation',invocation['status']=='exited' and invocation['exit_code']==0
    and invocation['invocation_count']==1 and invocation['qualification_sha256']==inputs[qname]
    and approval['status']=='authorized_postterminal_V5_assessment_once'
    and datetime.fromisoformat(approval['utc'])<=datetime.fromisoformat(invocation['started_utc'])
    <=datetime.fromisoformat(q['assessment_started_utc'])<=datetime.fromisoformat(q['assessed_utc'])
    <=datetime.fromisoformat(invocation['finished_utc']))
check('no_missing_receipt_synthesis_or_new_physical_work',
    not (ROOT/'reports/development-owned-qualification-145/admission.json').exists()
    and invocation['missing_receipt_still_absent'] is True
    and invocation['physical_simulator_calls']==invocation['model_calls']==q['sdk_steps_performed_by_assessor']==0
    and q['model_calls'] is q['process_signals_sent'] is False)
check('broader_scientific_runtime_and_GPU_qualification_not_inferred',all(q[k] is False for k in
    ('full_native_lab_qualified','GPU_qualification','empirical_material_qualified','original107_protocol_qualified',
     'causal_whole_protocol_improvement_qualified','closed_energy_law_qualified')))
for name,digest in list(inputs.items()):pin(name,digest)
check('all_closure_inputs_unchanged',True)
pin(__file__)
result=dict(status='passed',schema_version='native-contact-short-cycle-v5-terminal-review-1',
    reviewed_utc=datetime.now(timezone.utc).isoformat(),checks=checks,check_count=len(checks),input_sha256=inputs,
    actual_assessment_path=qname,actual_assessment_sha256=inputs[qname],
    numerical_replays_by_terminal_reviewer=0,SDK_calls=0,model_calls=0,
    scope='Retained actual V5 result/source/input/approval closure only. Bounded fixed synthetic CPU cycle qualification; original Q3/Q4 failures, unqualified broader physics and unresolved long-lived runtime remain unchanged.')
with (OUT/'review.json').open('x') as stream:stream.write(json.dumps(result,indent=2)+'\n')
print(json.dumps(dict(status='passed',checks=len(checks),inputs=len(inputs))))

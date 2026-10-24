"""Pure terminal137/138 evidence review; no model/token/HTTP/SDK request."""
from collections import Counter
from datetime import datetime,timezone
import hashlib
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[2]
OUT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
from labenv.cfps_contract_audit_v1 import audit_campaign
from labenv.cfps_contract_terminal_v1 import owner_checks,review_command
from labenv.cfps_runtime_binding_v2 import validate_profile,validate_host_role,supervisor_command
from labenv.cfps_structured_terminal_v1 import mask_flags

checks,inputs=[],{}
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def pin(path,expected=None):
    path=Path(path);path=path if path.is_absolute() else ROOT/path
    value=sha(path);inputs[str(path.relative_to(ROOT))]=value
    if expected is not None and value!=expected:raise ValueError('Changed input '+str(path))
    return path
def read(path):return json.loads(pin(path).read_bytes())
def check(name,value):checks.append(dict(name=name,passed=bool(value)))
def clean(record):return record['status']=='exited' and type(record['returncode']) is int and record['returncode']==0 and record['stopped'] is True and not any(record.get(k) for k in ('termination_signal','interruption_signal','forced_kill'))
campaign=ROOT/'reports/cfps-contract-agent-001'
owner=ROOT/'reports/development-owned-qualification-137/launch.json'
review_folder=ROOT/'reports/cfps-contract-agent-review-001'
review_owner=ROOT/'reports/development-owned-qualification-138/launch.json'
profile_path=ROOT/'reports/cfps-contract-runtime-001/profile.json'
saved=read(campaign/'qualification.json');outer=read(review_folder/'qualification.json')
agent=read(campaign/'agent.json');run=read(campaign/'run.json');design=read(campaign/'design.json')
profile=validate_profile(read(profile_path),root=ROOT)
launch=read(owner);life=read(owner.parent/'command/owner.json')
token_life=read(campaign/'token-command/owner.json')
proof=read(review_folder/'preterminal-live-generations.json')
token_proof=read(review_folder/'token-preterminal-live-generation.json')
reviewer=read(review_folder/'reviewer-live-runtime.json')
review_launch=read(review_owner);review_life=read(review_owner.parent/'command/owner.json')
review_run=read(review_folder/'run.json')
live=read('reports/cfps-contract-independent-live-review-001/host-observations.json')
initial_failure=pin('reports/cfps-contract-launch-plan-001/initial-invocation-failure.json')
pin('reports/cfps-contract-launch-plan-001/launch.py')

actual=audit_campaign(campaign)
with (OUT/'recomputed-core-assessment.json').open('x') as stream:stream.write(json.dumps(actual,indent=2)+'\n')
check('pure_replay_exactly_reproduces_saved_core99_checks',actual==saved and actual['execution_integrity_passed'] is True and len(actual['checks'])==99 and all(row['passed'] is True for row in actual['checks']))
bound=owner_checks(launch,life,proof,token_life,token_proof,run,design,profile,
    campaign=campaign,owner_record=owner,root=ROOT)
check('exact_original137_actor_and_installed_token_commands_runtime_roles',bound['passed'])
for row in bound['checks']:check('owner_binding_'+row['name'],row['passed'])
check('saved_strict_outer2547_checks_and_base_projection_exact',outer['status']=='passed' and outer['execution_integrity_passed'] is True
    and len(outer['checks'])==2547 and all(row['passed'] is True for row in outer['checks'])
    and outer['assessment']==mask_flags(actual,True) and outer['review_source_sha256']==run['source_sha256'])
for name,value in outer['input_sha256'].items():pin(name,value)
for name,value in actual['input_sha256'].items():pin(campaign/name,value)
for name,value in run['source_sha256'].items():
    for path in (ROOT/name,campaign/'frozen'/name,review_folder/'sources'/name,campaign/'token-review/sources'/name):pin(path,value)
check('all_core_outer_current_frozen_reviewer_token_source_inputs_exact',True)
expected_review=review_command(campaign,owner,review_folder,profile_path,profile,
    actor_contract='cfps-unary-abstention-command-2',wait=True,root=ROOT)
check('actual_contemporaneous_reviewer_and_supervisor_canonical_commands',clean(review_life)
    and review_life['command']==expected_review and reviewer['command']==expected_review
    and reviewer['pid']==review_life['owned_pid']==2949891 and reviewer['start_ticks']==review_life['owned_start_ticks']==22935128
    and len(review_launch['jobs'])==1
    and review_launch['jobs'][0]['command']==supervisor_command(review_owner,expected_review,profile,root=ROOT)
    and review_life['coordinator_pid']==review_launch['jobs'][0]['pid']==2949890)
validate_host_role(reviewer,'reviewer',profile)
for name in ('stat_before','stat_after'):
    row=reviewer[name].rsplit(')',1)[1].split()
    check('reviewer_'+name+'_generation_parent_cwd',int(row[19])==22935128 and int(row[1])==2949890 and row[0] not in ('Z','X','x') and reviewer['cwd']==str(ROOT))
when=datetime.fromisoformat(live['observed_utc'])
check('own_genuine_live_capture_proves_reviewer_contemporaneous_with_actor',live['status']=='passed_live_binding_review'
    and datetime.fromisoformat(life['started_utc'])<=when<=datetime.fromisoformat(life['finished_utc'])
    and datetime.fromisoformat(review_life['started_utc'])<=when<=datetime.fromisoformat(review_life['finished_utc'])
    and {row['pid'] for row in live['live_host_observations']}=={2949887,2949888,2949890,2949891}
    and all(row['generation_command_runtime_environment_checks_passed'] for row in live['live_host_observations']))
check('reviewer_started_before_any_generation_and_remained_through_actor_terminal',
    datetime.fromisoformat(review_run['started_utc'])<datetime.fromisoformat(life['finished_utc'])
    and datetime.fromisoformat(life['finished_utc'])<=datetime.fromisoformat(review_run['finished_utc'])<=datetime.fromisoformat(review_life['finished_utc']))
check('all_three_owned_children_clean_with_token_nested_inside_actor',clean(life) and clean(token_life) and clean(review_life)
    and datetime.fromisoformat(life['started_utc'])<=datetime.fromisoformat(token_life['started_utc'])
    <datetime.fromisoformat(token_life['finished_utc'])<=datetime.fromisoformat(life['finished_utc']))
check('complete14_calls_and14_decisions_stop_at_fixed_budget',agent['status']=='completed' and len(agent['calls'])==len(agent['decisions'])==14
    and agent['attempted_native_calls']==14 and agent['stopped_for']=='decision_budget_exhausted' and agent['final'] is None)
token=read(campaign/'token-review/qualification.json')
check('all14_actual_records_have_original_unchanged_complete_token_assessments',token['token_text_integrity_passed'] is True
    and token['inference_started'] is False and len(token['assessments'])==14 and len(token['original_prefixes'])==1)
check('unchanged_actual_installed_token_runtime_without_stability_inference',token_life['command'][0]==str(ROOT/'vendor/IsaacLab/.venv/bin/python')
    and token_proof['child']['runtime']['executable_sha256']=='edffa803e5c4d73a1357f7f2c6c9fd38e9693712b2c06793e6a5e5cc1090d03a'
    and outer['legacy_token_runtime_stability_qualified'] is False)
responses=[d['step']['info']['public_response'] for d in agent['decisions']]
acquisitions=sum(r.get('new_acquisitions',0) for r in responses)
check('two_historical_source_acquisitions_zero_empirical_or_preparation_costs',acquisitions==actual['result']['acquisitions_spent']==2
    and sum(r.get('new_empirical_experiments',0) for r in responses)==0
    and sum(r.get('new_preparations',0) for r in responses)==0)
flags=('recorded_source_recommendation_completed','physical_execution_qualified','empirical_prediction_qualified',
       'new_biological_discovery_qualified','causal_agent_benefit_qualified')
check('no_scientific_success_in_core_or_terminal_audit',all(saved[name] is outer[name] is False for name in flags)
    and actual['result']['final'] is None and actual['result']['source_contract_assessment']['status']=='failed'
    and any(row['name']=='terminal_recommendation_or_abstention' and row['passed'] is False for row in actual['result']['source_contract_assessment']['checks']))
for name,digest in list(inputs.items()):pin(name,digest)
check('all_terminal_inputs_unchanged_during_independent_review',True)
result=dict(schema_version='cfps-contract-independent-terminal-review-1',reviewed_utc=datetime.now(timezone.utc).isoformat(),
    status='passed_operational_integrity_no_scientific_result' if all(row['passed'] for row in checks) else 'failed',
    checks=checks,check_count=len(checks),input_sha256=inputs,core_replay_checks=len(actual['checks']),strict_outer_checks=len(outer['checks']),
    result=dict(actual_calls=14,actual_decisions=14,new_historical_source_acquisitions=acquisitions,
        new_empirical_experiments=0,new_preparations=0,final=None,stopped_for=agent['stopped_for'],
        command_counts=dict(Counter(d['command']['action'] for d in agent['decisions'])),
        response_outcomes=dict(Counter(r['outcome'] for r in responses)),
        total_generated_tokens=sum(c['inference']['output_tokens'] for c in agent['calls'])),
    original_initial_invocation_failure_retained=True,original_failed_invocation_sha256=inputs[str(initial_failure.relative_to(ROOT))],
    genuine_postterminal_host_check_pending=True,reviewer_terminal_integrity_verified=True,
    prior_reviewer_fixture_failure=dict(path='reports/cfps-contract-independent-terminal-review-001/review.json',sha256=sha(ROOT/'reports/cfps-contract-independent-terminal-review-001/review.json'),source_defect=False,correction='Own earlier live review uses status passed_live_binding_review; initial terminal fixture incorrectly expected generic passed. Actual generation/parent/argv/runtime/time checks were true.'),
    recorded_source_recommendation_completed=False,physical_execution_qualified=False,empirical_prediction_qualified=False,
    new_biological_discovery_qualified=False,causal_agent_benefit_qualified=False,installed_token_runtime_stability_qualified=False,
    model_http_token_or_sdk_calls_performed=False,source_edits=False,
    scope='Independent pure replay and exact retained raw/source/runtime/owner review. Original core and strict audit receipts are unchanged. Operational trace integrity passed; decision budget exhausted without recommendation or abstention. Terminal host absence is a separate subsequent genuine-host check.')
pin(Path(__file__))
with (OUT/'review.json').open('x') as stream:stream.write(json.dumps(result,indent=2)+'\n')
print(json.dumps(dict(status=result['status'],checks=len(checks),failed=[r['name'] for r in checks if not r['passed']],result=result['result'])))

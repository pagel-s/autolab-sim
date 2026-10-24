"""Independent held launch/check source review; no service/HTTP/SDK execution."""
import ast
from datetime import datetime, timezone
import hashlib
import importlib.util
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2]
OUT=Path(__file__).resolve().parent
BASE=ROOT/'reports/contact-cycle-observer-v4-service-preparation-001'
inputs={};checks=[]
def pin(p,digest=None):
    p=Path(p);p=p if p.is_absolute() else ROOT/p
    raw=p.read_bytes();actual=hashlib.sha256(raw).hexdigest()
    assert digest is None or actual==digest,str(p)
    inputs[str(p.relative_to(ROOT))]=actual
    return raw
def read(p,digest=None):return json.loads(pin(p,digest))
def check(name,value):checks.append(dict(name=name,passed=bool(value)));assert value,name

plan=read(BASE/'plan.json');preflight=read(BASE/'preflight-002.json')
preparation={str((BASE/name).relative_to(ROOT)):hashlib.sha256(pin(BASE/name)).hexdigest()
    for name in ('plan.json','common.py','launch.py','check.py')}
check('exact_four_held_candidates_match_final_preflight002',preparation==preflight['source_sha256']
    and all(c['passed'] is True for c in preflight['checks']))
trees={name:ast.parse(pin(BASE/name),filename=name) for name in ('common.py','launch.py','check.py')}
check('all3_helpers_parse_and_no_simulator_model_or_signal_capability',all(not any(
    isinstance(n,(ast.Import,ast.ImportFrom)) and any('newton' in a.name or 'warp' in a.name
        or 'torch' in a.name or 'requests'==a.name for a in n.names)
    for n in tree.body) for tree in trees.values())
    and not any(token in (BASE/'launch.py').read_text() for token in ('os.kill(','.terminate(','.kill(')))
check('launch_has_one_Popen_and_no_automatic_relaunch',sum(isinstance(n,ast.Call)
    and isinstance(n.func,ast.Attribute) and n.func.attr=='Popen' for n in ast.walk(trees['launch.py']))==1)
scope={};spec=importlib.util.spec_from_file_location('reviewed_service_common',BASE/'common.py')
common=importlib.util.module_from_spec(spec);spec.loader.exec_module(common)
check('exact_current_checkout_and_8812_148_new_output_scope',common.ROOT==ROOT and plan['port']==8812
    and plan['paths']['owner']=='reports/development-owned-qualification-148'
    and plan['paths']['service']=='reports/contact-cycle-observer-service-003'
    and plan['paths']['catalog']=='reports/contact-cycle-observer-catalog-002/catalog.json'
    and 'No existing service changes' in plan['scope'])
check('actual_prior_numerical_approval_pin_not_service_authorization',
    plan['numerical_approval_sha256']=='74ffe3c2299232e875df308b969f612e9f119915d8dda310a6ad8941a47d3f89')
q=read(plan['paths']['software_gate']);v5=read(plan['paths']['assessment'])
review=read(plan['paths']['independent_review']);terminal=read(plan['paths']['postterminal_independent_review'])
check('genuine174_011_242closure_actualschema5_7checks_available',q['status']==review['status']==terminal['status']=='passed'
    and review['launch_metadata_admissible'] is True and terminal['generation_count']==242
    and v5['schema_version']=='native-contact-short-cycle-independent-audit-5'
    and v5['status']=='qualified_bounded_cpu_short_cycle' and v5['check_count']==7
    and all(c['passed'] is True for c in v5['checks'])
    and all(v5[k] is True for k in ('posthoc_operational_audit','original_refusal_preserved',
        'prior_operational_refusal_preserved','numerical_method_and_limits_unchanged')))
for key,hash_key in (('original_assessment','original_assessment_sha256'),
    ('prior_operational_assessment','prior_operational_assessment_sha256')):
    old=read(plan['paths'][key],v5[hash_key])
    check(key+'_exact_refusal_preserved',old['status']=='not_qualified'
        and old['force_acquisition_qualified'] is old['bounded_cpu_short_cycle_numerical_qualified'] is False)
for name,digest in plan['source_sha256'].items():pin(name,digest)
check('10_service_sources_under174_and_exact_Three_asset_separate',all(
    q['source_sha256'].get(name)==digest for name,digest in plan['source_sha256'].items()
    if name!='viewer/vendor/three-r128.min.js')
    and plan['source_sha256']['viewer/vendor/three-r128.min.js']=='9274bbcec8d96168626c732b5d31c775aa8cfb7eaa0599bec0c175908a2c1ce2')
for key in ('runtime','bootstrap'):pin(plan[key],plan[key+'_sha256'])
inventory=read(BASE/'service-approval-inputs.json')
expected={plan['paths'][k] for k in ('software_gate','runtime_assessment','independent_review',
    'postterminal_independent_review','numerical_approval','assessment','original_assessment','prior_operational_assessment')}
expected.add(plan['paths']['campaign']+'/qualification.json')
check('exact9_service_approval_gates_and_four_preparation_pins',set(inventory['gate_sha256'])==expected
    and len(expected)==9 and inventory['preparation_sha256']==preparation
    and inventory['source_sha256']==plan['source_sha256'])
for name,digest in inventory['gate_sha256'].items():pin(name,digest)
child,outer=common.service_commands()
check('exact_isolated_child_and_stdlib_owned_outer',child[:5]==[
    str(ROOT/plan['runtime']),'-B','-X','faulthandler','-u']
    and child[5]==str(ROOT/'scripts/serve_contact_cycles_v4.py')
    and outer[:4]==[str(ROOT/plan['runtime']),'-B','-S','-u']
    and outer[-len(child):]==child and child[child.index('--port')+1]=='8812')
check('separate_serviceGO_required_before_outputs_or_Popen',
    'gates = validate_gates()' in (BASE/'launch.py').read_text()
    and 'set(service_approval[\'gate_sha256\']) == set(required_gates)' in (BASE/'common.py').read_text()
    and preflight['actual_refusal']['exact_missing_path']==plan['paths']['service_approval'])
check('checker_only_future_HTTP_host_and_raw_attribution_no_new_physics',
    "independent_numerical_recalculation_by_checker=False" in (BASE/'check.py').read_text()
    and "SDK_steps=0, model_calls=0" in (BASE/'check.py').read_text()
    and "total_curves == 2160 and total_frames == 388" in (BASE/'check.py').read_text())
for name,digest in list(inputs.items()):pin(name,digest)
check('review_inputs_unchanged',True)
pin(__file__)
result=dict(status='passed',reviewed_utc=datetime.now(timezone.utc).isoformat(),checks=checks,
    check_count=len(checks),preparation_sha256=preparation,input_sha256=inputs,concrete_blockers=[],
    actual_service_launches_by_reviewer=0,HTTP_requests_by_reviewer=0,SDK_calls=0,model_calls=0,
    source_review_only=True,actual_service_qualified=False,
    scope='Independent read-only source/actual-admission-schema review of four held148 service helpers. No service, socket, HTTP, V5 or numerical replay executed. Actual root service approval, owning-host launch/HTTP and browser QA remain separate.')
with (OUT/'review.json').open('x') as stream:stream.write(json.dumps(result,indent=2)+'\n')
print(json.dumps(dict(status='passed',checks=len(checks),preparation_sha256=preparation)))

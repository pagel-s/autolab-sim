"""Retained observer140 evidence review; no HTTP, model or SDK calls."""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import sys

OUT=Path(__file__).resolve().parent
ROOT=OUT.parents[1]
sys.path.insert(0,str(ROOT))
from labenv.development_observatory_v1 import build_snapshot, load_catalog

inputs,checks={},[]
def sha(path): return hashlib.sha256(path.read_bytes()).hexdigest()
def pin(relative):
    path=ROOT/relative; inputs[relative]=sha(path); return path
def read(relative): return json.loads(pin(relative).read_bytes())
def check(name,value): checks.append(dict(name=name,passed=bool(value)))

service=read('reports/development-observatory-service-003/service.json')
launch=read('reports/development-owned-qualification-140/launch.json')
owner=read('reports/development-owned-qualification-140/command/owner.json')
admission=read('reports/development-owned-qualification-140/admission.json')
proof=read('reports/development-owned-qualification-140/preterminal-live-generations.json')
gate=read('reports/software-qualification-167/qualification.json')
assessment=read('reports/python-runtime-full-assessment-004/assessment.json')
source_review=read('reports/development-observatory-v2-independent-review-002/review.json')
http=read('reports/development-observatory-http-003/assessment.json')
evidence=read('reports/development-observatory-http-003/actual-evidence.json')
actor=read('reports/development-observatory-http-003/displayed-actor.json')
binding=read('reports/development-observatory-http-003/displayed-input-binding.json')
host=read(str((OUT/'host-observations.json').relative_to(ROOT)))
check('gate167_exact_admission_and_success_precedes140_launch',
    admission['software_gate_sha256']==inputs['reports/software-qualification-167/qualification.json']
    and gate['status']=='passed' and gate['test_count']==1239
    and assessment['finished_unix']<datetime.fromisoformat(launch['created_utc']).timestamp())
check('v2_source_final_review_clear_and_exact', source_review['status']=='no_source_review_blocker'
    and all(c['passed'] for c in source_review['checks'])
    and all(sha(pin(name))==digest for name,digest in source_review['input_sha256'].items()))
check('all11_service_current_and_frozen_source_catalog_bytes_exact', len(service['source_sha256'])==11
    and all(sha(pin(name))==digest==sha(pin('reports/development-observatory-service-003/sources/'+name))
            for name,digest in service['source_sha256'].items()))
check('separate_v2_service8808_readonly_contract1', service['port']==8808
    and service['read_only'] is True and service['starts_model_or_physics'] is False
    and service['renderer']=='development-observatory-2' and service['evidence_contract']=='development-observatory-1')
check('exact140_supervisor_service_command_and_live_owner_chain',len(launch['jobs'])==1
    and owner['status']=='running' and owner['coordinator_pid']==launch['jobs'][0]['pid']==2960785
    and owner['owned_pid']==2960786 and owner['owned_start_ticks']==23043706
    and proof['supervisor']['command']==launch['jobs'][0]['command']
    and proof['child']['command']==owner['command'] and proof['child_owner']==owner
    and '--port' in owner['command'] and owner['command'][owner['command'].index('--port')+1]=='8808'
    and launch['output']==str(ROOT/'reports/development-observatory-service-003'))
check('independent_actual_host_both_exact_generations_runtime_parent_argv_cwd', host['status']=='passed'
    and {r['pid'] for r in host['generations']}=={2960785,2960786}
    and all(r['exact_live_binding'] and r['executable_sha256']==assessment['runtime_sha256'] for r in host['generations']))
check('actual8808_http96_checks_passed_and_test_source_bound', http['status']=='passed'
    and len(http['checks'])==96 and all(c['passed'] is True for c in http['checks'])
    and http['test_source_sha256']==sha(pin('reports/development-observatory-http-003/check.py'))
    and '127.0.0.1:8808' in (ROOT/'reports/development-observatory-http-003/check.py').read_text()
    and http['evidence_sha256']==inputs['reports/development-observatory-http-003/actual-evidence.json'])
check('http_report_binds_same_actual140_generations',
    {(r['pid'],r['start_ticks']) for r in http['host']}=={(2960785,23043702),(2960786,23043706)}
    and all(r['argv']==(owner['command'] if r['pid']==2960786 else launch['jobs'][0]['command']) for r in http['host']))

catalog_path=pin('reports/development-observatory-catalog-002/catalog.json')
catalog=load_catalog(catalog_path)
fixture=OUT/'observation-reconstruction'
fixture.mkdir(exist_ok=False)
by_id={p['id']:p for p in evidence['sources']}
for alias,pointer in by_id.items():
    path=pin('reports/development-observatory-http-003/displayed-actor.json') if alias=='biology' else pin(pointer['path'])
    check('exact_retained_observation_input_'+alias,sha(path)==pointer['sha256'])
    target=fixture/pointer['path'];target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(path.read_bytes())
rebuilt,receipts=build_snapshot(fixture,catalog)
check('all_display_fields_counts_units_and_projection_digests_reproduce_exactly', rebuilt==evidence
    and all(hashlib.sha256(receipts[p['id']]).hexdigest()==p['receipt_sha256']
            for p in evidence['sources'] if p['receipt_available']))
check('retained_actor_observation_bound_without_original_rewrite', binding['displayed_sha256']==by_id['biology']['sha256']
    and binding['original_observation_not_rewritten'] is True
    and binding['source']==catalog['biology'][0])
check('displayed_old_software166_is_explicit_and_separate_from167_admission',evidence['software']==dict(status='passed',tests=1235,source_stable=True)
    and by_id['software']['path']=='reports/software-qualification-166/qualification.json')
check('four_completed_model_calls_one_acquisition_pending_fifth_decision', evidence['biology']['actual_calls']==len(actor['calls'])==4
    and evidence['biology']['new_acquisitions']==1 and len(evidence['biology']['decisions'])==5
    and evidence['biology']['decisions'][-1]['status']=='requesting' and evidence['biology']['final'] is None)
check('refused_recommendation_not_relabelled_success_or_qualified_science',
    evidence['biology']['decisions'][1]['response']['outcome']=='refused_unacquired_evidence'
    and evidence['biology']['integrity'] is evidence['biology']['recorded_source_recommendation_completed'] is None
    and evidence['biology']['audit_bound_to_displayed_agent'] is False and 'biology_review' in evidence['missing'])
check('earlier_native132_and8803_not_mixed_with_biology_or_conditioning135', evidence['physics']['actual_steps']==4
    and len(evidence['physics']['samples'])==9 and all(evidence['physics'][key] is False for key in ('force_qualified','profile_qualified','full_lab_qualified'))
    and 'failed' in evidence['native_room']['scope'] and 'not the biology actor' in evidence['native_room']['scope'])
browser_path=ROOT/'reports/development-observatory-browser-003/assessment.json'
browser=read(str(browser_path.relative_to(ROOT))) if browser_path.exists() else None
report=dict(schema_version='development-observatory-v2-independent-service-review-1',
    reviewed_utc=datetime.now(timezone.utc).isoformat(),status='passed_retained_service_evidence' if all(c['passed'] for c in checks) else 'failed',
    checks=checks,check_count=len(checks),input_sha256=inputs,browser_report=browser,
    boundaries=['Independent review reproduced the exact retained HTTP display and public receipt digests from original observation-time input bytes. HTTP checks were performed by the owning root; reviewer made no HTTP calls.',
    'Displayed software166 is the explicit catalog002 selection. Service140 admission separately binds the newer167 gate; no count substitution occurred.',
    'At this observation the biology actor was running with no terminal result; model refusal and cached control costs remain explicit. The4step132diagnostic and earlier failed-gate8803reference remain separately attributed.',
    'Browser interactions are separately recorded by the owning root. This report qualifies neither scientific benefit, physical laws nor complete native laboratory operation.'],
    service_started=False,http_requests=False,model_calls=False,sdk_execution=False,existing_app_source_or_input_edits=False)
with (OUT/'review.json').open('x') as stream:stream.write(json.dumps(report,indent=2)+'\n')
print(json.dumps(dict(status=report['status'],checks=len(checks),failed=[c['name'] for c in checks if not c['passed']])))

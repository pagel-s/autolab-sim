"""Independently check operator receipts and actual-choice attribution over HTTP.

This qualifies the read-only presentation contract, never a scientific result.
Exact response bytes are captured so live records cannot change this assessment.
"""
import argparse
from datetime import datetime,timezone
import hashlib
import json
from pathlib import Path
import sys
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import Request,urlopen

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from labenv.owned_command import watch_parent
from labenv.program_observer import process


def main():
    watch_parent()
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--output',type=Path,required=True)
    p.add_argument('--owner',type=Path,required=True)
    p.add_argument('--service-report',type=Path,required=True)
    p.add_argument('--url',default='http://127.0.0.1:8804')
    args=p.parse_args();out=args.output.resolve();out.mkdir(parents=True,exist_ok=False)
    report=dict(status='failed',read_only_presentation_qualified=False,scientific_success_qualified=False,
        physics_qualified=False,empirical_fidelity_qualified=False,agent_benefit_qualified=False,
        checked_utc=datetime.now(timezone.utc).isoformat(),checks=[],input_sha256={},scope=__doc__)
    def capture(name,raw):
        target=out/name;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(raw)
        report['input_sha256'][name]=hashlib.sha256(raw).hexdigest()
    def check(name,ok,**detail):
        report['checks'].append(dict(name=name,passed=bool(ok),**detail))
        if not ok:raise ValueError('Application presentation check failed: '+name)
    def request(path,method='GET',headers=None):
        try:
            with urlopen(Request(args.url+path,method=method,headers=headers or{}),timeout=60)as response:
                return response.status,response.read()
        except HTTPError as error:
            return error.code,error.read()
    def json_request(path,copied):
        code,raw=request(path);check('HTTP:'+copied,code==200);capture(copied,raw);return json.loads(raw)
    try:
        runtime_raw=(args.service_report/'runtime.json').read_bytes();runtime=json.loads(runtime_raw);capture('runtime.json',runtime_raw)
        owner_raw=(args.owner/'command/owner.json').read_bytes();owner=json.loads(owner_raw);capture('owner.json',owner_raw)
        launch_raw=(args.owner/'launch.json').read_bytes();launch=json.loads(launch_raw);capture('launch.json',launch_raw)
        job=launch['jobs'][0];supervisor=process(job['pid'],job['start_ticks'],job['command'])
        child=process(owner['owned_pid'],owner['owned_start_ticks'],owner['command'])
        check('actual_owned_service_generation',supervisor['verified']and child['verified']and child['parent_pid']==supervisor['pid']and runtime['pid']==child['pid'])
        capture('observed-processes.json',json.dumps(dict(supervisor=supervisor,child=child),indent=2).encode())
        for name,digest in runtime['source_sha256'].items():
            raw=(ROOT/name).read_bytes();copied=(args.service_report/'sources'/name).read_bytes()
            check('service-source:'+name,hashlib.sha256(raw).hexdigest()==digest and raw==copied)
            capture('service-sources/'+name,raw)
        health=json_request('/health','health.json')
        check('observer_starts_no_physics_inference',health['read_only']is True and health['physics_started']is False and health['inference_started']is False)
        for route in ('/','/applications-v1.js','/applications-v1.css'):
            code,raw=request(route);check('static:'+route,code==200 and bool(raw));capture('assets/'+('index.html'if route=='/'else route[1:]),raw)
        catalog=json_request('/api/catalog','catalog.json')
        check('frozen_catalog_hash',catalog['source']['sha256']==runtime['catalog_sha256'])
        for app in catalog['applications']:
            # If a run advances between state sampling and receipt fetch, retry
            # a fresh sample; never splice a newer file into the prior sample.
            stable=None
            for attempt in range(3):
                code,raw=request('/api/state?'+urlencode(dict(application=app['id'])))
                if code!=200:continue
                s=json.loads(raw);bound={};advanced=False
                for receipt in s['reports']:
                    status,evidence=request('/evidence?'+urlencode(dict(path=receipt['path'],sha256=receipt['sha256'])))
                    if status==409:advanced=True;break
                    if status!=200 or hashlib.sha256(evidence).hexdigest()!=receipt['sha256']:
                        raise ValueError('Exact displayed evidence bytes missing')
                    bound[receipt['path']]=evidence
                capture(f'attempts/{app["id"]}-{attempt}.json',raw)
                if not advanced:stable=(s,raw,bound);break
            check(app['id']+':coherent_state_receipt_sample',stable is not None)
            s,raw,bound=stable;capture(f'states/{app["id"]}.json',raw)
            for name,evidence in bound.items():capture('receipts/'+name,evidence)
            check(app['id']+':no_liveness_or_general_safety_inference',s['process_liveness_inferred']is False and s['monitored_safety']['status']=='not_scored_by_this_view')
            agent_name=app['reports'].get('agent')
            if agent_name in bound:
                agent=json.loads(bound[agent_name]);items=agent['decisions']
                check(app['id']+':all_and_only_actual_decisions',len(s['decisions'])==len(items))
                for i,(actual,shown)in enumerate(zip(items,s['decisions'])):
                    action=actual.get('action')if app['kind']=='cfps'else actual.get('selected')
                    explanation=actual.get('rationale')if app['kind']=='cfps'else actual.get('explanation')
                    response=actual.get('response')if app['kind']=='cfps'else actual.get('public_result')
                    check(f'{app["id"]}:decision-{i}-exact_choice_not_rationale_substitution',shown['index']==actual['index']and shown['action']==action and shown['released_explanation']==explanation and shown['response']==response)
                if app['kind']=='cfps':
                    spent=sum(d.get('response',{}).get('new_acquisitions',0)for d in items)
                    b=s['evidence']['budget']
                    check('cfps:actual_acquisition_cost_and_no_new_preparation',b['spent_from_completed_responses']==spent and s['evidence']['fresh_simulated_preparations']==0 and s['evidence']['new_empirical_experiments']==0)
                else:
                    trials=agent['trials'];check('materials:actual_trial_and_provider_attribution',s['evidence']['budget']['committed']==len(trials)and s['evidence']['controller']==agent['physical_controller'])
                    for i,(actual,shown)in enumerate(zip(trials,s['evidence']['trials'])):
                        public=actual.get('public')or{}
                        check(f'materials:trial-{i}-exact_acquired_measurement',shown['candidate']==actual['candidate']and shown['measurement']==public.get('measurement'))
            if app['kind']=='planned':
                check('unimplemented_phase_task_never_has_execution_or_decisions',s['reported_status']=='not_implemented'and not s['decisions']and s['evidence']is None and not s['reports'])
            for receipt in s['reports']:
                code,_=request('/evidence?'+urlencode(dict(path=receipt['path'],sha256='0'*64)))
                check(app['id']+':reject_false_receipt:'+receipt['path'],code==409)
        for method in ('POST','PUT','PATCH','DELETE'):
            check('reject_mutation:'+method,request('/api/action',method)[0]==405)
        for path in ('/api/state?application=unknown','/api/state?application=a&application=b','/evidence?path=../../etc/passwd&sha256=x','/evidence?path=reports/unlisted/run.json&sha256=x'):
            check('reject_unbounded:'+path,request(path)[0]==409)
        check('reject_untrusted_host',request('/health',headers=dict(Host='untrusted.example'))[0]==403)
        check('service_sources_still_unchanged',all(hashlib.sha256((ROOT/n).read_bytes()).hexdigest()==d for n,d in runtime['source_sha256'].items()))
        report.update(status='passed',read_only_presentation_qualified=True)
    except BaseException as exc:
        report['error']=repr(exc)
    finally:
        capture('qualifier-source.py',Path(__file__).read_bytes())
        (out/'qualification.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(dict(status=report['status'],checks=len(report['checks']),error=report.get('error'))))
    return 0 if report['status']=='passed'else 1


if __name__=='__main__':raise SystemExit(main())

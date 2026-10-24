"""Independently inspect the running native-manager human observer and its sources."""
import argparse
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import sys
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import Request,urlopen

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from labenv.owned_command import watch_parent
from labenv.program_observer import process
from labenv import native_manager_observer as observer


def main():
    watch_parent();p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--output',type=Path,required=True);p.add_argument('--owner',type=Path,required=True)
    p.add_argument('--service-report',type=Path,required=True);p.add_argument('--url',default='http://127.0.0.1:8803')
    args=p.parse_args();out=args.output.resolve();out.mkdir(parents=True,exist_ok=False)
    result=dict(status='failed',scope=__doc__,checks=[],physical_success_qualified=False,camera_claim=False,agent_claim=False)
    def check(name,passed,**detail):
        result['checks'].append(dict(name=name,passed=bool(passed),**detail))
        if not passed:raise ValueError('Native observer check failed:'+name)
    def request(path,method='GET',headers=None):
        try:
            with urlopen(Request(args.url+path,method=method,headers=headers or{}),timeout=60)as response:return response.status,response.read()
        except HTTPError as error:return error.code,error.read()
    def data(path):
        status,raw=request(path)
        if status!=200:raise ValueError('Native observer route failed:'+path+':'+raw.decode())
        return json.loads(raw)
    try:
        runtime=json.loads((args.service_report/'runtime.json').read_text())
        owner=json.loads((args.owner/'command/owner.json').read_text());launch=json.loads((args.owner/'launch.json').read_text())['jobs'][0]
        supervisor=process(launch['pid'],launch['start_ticks'],launch['command']);child=process(owner['owned_pid'],owner['owned_start_ticks'],owner['command'])
        check('actual_service_owner_and_child_bound',supervisor['verified']and child['verified']and child['parent_pid']==supervisor['pid'])
        check('all_current_and_copied_service_sources_bound',all(hashlib.sha256(path.read_bytes()).hexdigest()==digest for name,digest in runtime['source_sha256'].items()for path in(ROOT/name,args.service_report/'sources'/name)))
        health=data('/health');check('read_only_service_no_physics_or_inference',health['read_only']is True and health['gpu_physics_started']is False and health['inference_started']is False)
        for route in('/','/native-manager.js','/native-manager.css','/program-scene.js','/three.js','/three.LICENSE'):
            status,raw=request(route);check('static:'+route,status==200 and bool(raw))
        catalog=data('/api/catalog');check('actual_native_catalog',catalog==observer.catalog(ROOT))
        def unclocks(value):
            result=deepcopy(value);result.pop('record_age_s',None);return result
        for case in catalog['runs']:
            run=case['id']
            for world in range(case['num_envs']):
                query=urlencode(dict(run=run,world=world));state=data('/api/state?'+query)
                check(f'exact_source_state:{run}:{world}',unclocks(state)==unclocks(observer.view(ROOT,run,world)))
                check(f'no_camera_or_llm_misattribution:{run}:{world}',state['camera_captured']is False and 'no LLM decisions'in state['control'])
                configured=data('/api/scene?'+query);expected=observer.scene(ROOT,run,world)
                check(f'exact_configured_fullroom_geometry:{run}:{world}',configured==expected and configured['physical_state_inferred']is False,objects=len(configured['geometry']['objects']))
                if state['pose_replay_available']:
                    poses=data('/api/trajectory?'+query);geometry=data('/api/robot?'+query)
                    check(f'exact_native_pose_samples:{run}:{world}',poses==observer.trajectory(ROOT,run,world),frames=len(poses['frames']))
                    check(f'exact_native_rigid_link_geometry:{run}:{world}',geometry==observer.robot(ROOT,run,world))
                else:
                    check(f'missing_native_pose_not_fabricated:{run}:{world}',request('/api/trajectory?'+query)[0]==409)
                for job in state['jobs']:
                    actual=data('/api/instrument?'+urlencode(dict(run=run,world=world,job=job['id'])))
                    check(f'exact_native_mesh_readbacks:{run}:{world}:{job["id"]}',actual==observer.instrument(ROOT,run,world,job['id']),frames=len(actual['frames']),job_status=actual['job_status'])
                if state['source']:
                    status,raw=request('/evidence?'+urlencode(dict(path=state['source'],sha256=state['source_sha256'])))
                    check(f'exact_evidence_bytes:{run}:{world}',status==200 and hashlib.sha256(raw).hexdigest()==state['source_sha256'])
                    check(f'wrong_requested_evidence_digest_rejected:{run}:{world}',request('/evidence?'+urlencode(dict(path=state['source'],sha256='0'*64)))[0]==409)
        for method in ('POST','PUT','PATCH','DELETE'):check('reject_writes:'+method,request('/api/action',method)[0]==405)
        for route in ('/evidence?path=../../etc/passwd','/api/state?run=unknown&world=0','/api/state?run=native-furnished-workflow-004&world=2','/api/state?run=a&run=b'):
            check('reject_unbounded:'+route,request(route)[0]==409)
        check('reject_untrusted_host_header',request('/health',headers=dict(Host='untrusted.example'))[0]==403)
        check('source_frozen_after_all_requests',all(hashlib.sha256((ROOT/name).read_bytes()).hexdigest()==digest for name,digest in runtime['source_sha256'].items()))
        result.update(status='passed',service_source_sha256=runtime['source_sha256'],cases=catalog['runs'])
        (out/'runtime-snapshot.json').write_text(json.dumps(runtime,indent=2)+'\n')
        (out/'owner-snapshot.json').write_text(json.dumps(owner,indent=2)+'\n')
    except BaseException as error:result['error']=repr(error);raise
    finally:
        (out/'qualification.json').write_text(json.dumps(result,indent=2)+'\n')
        (out/Path(__file__).name).write_bytes(Path(__file__).read_bytes())
    print(json.dumps(dict(status=result['status'],checks=len(result['checks'])),indent=2));return 0


if __name__=='__main__':raise SystemExit(main())

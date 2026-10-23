"""Reconstruct the read-only console's correspondence to native source evidence.

This qualifies observed HTTP evidence mapping, not model benefit, safe operation,
constitutive accuracy or a completed pending laboratory campaign.
"""
import argparse
from datetime import datetime,timezone
import gzip
import hashlib
import json
from pathlib import Path
import sys
from urllib.parse import urlencode,urlparse
from urllib.request import urlopen

from pxr import Usd,UsdGeom

ROOT=Path(__file__).resolve().parents[1]


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--url',default='http://127.0.0.1:8797')
    parser.add_argument('--observer-output',type=Path,required=True)
    parser.add_argument('--owner',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args();url=urlparse(args.url)
    if url.scheme!='http'or url.hostname!='127.0.0.1'or url.username or url.password or url.path not in('','/'):parser.error('Local read-only observer URL required')
    out=args.output.resolve();out.mkdir(parents=True,exist_ok=False);checks=[];inputs={};responses={};mutable_captures={}
    digest=lambda b:hashlib.sha256(b).hexdigest()
    def check(name,passed,detail=None):
        checks.append(dict(name=name,passed=bool(passed),detail=detail))
        if not passed:raise ValueError('Observer correspondence failed: '+name)
    def read(path):
        path=Path(path).resolve()
        if not path.is_relative_to(ROOT):raise ValueError('Owned repository source required')
        raw=path.read_bytes();name=str(path.relative_to(ROOT));inputs[name]=digest(raw)
        if path.is_relative_to((ROOT/'reports/program-rehearsal-campaign-001').resolve())or path.is_relative_to(args.observer_output.resolve())or path.is_relative_to(args.owner.resolve()):
            target=out/'input-captures'/(name+'.gz');target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(gzip.compress(raw,mtime=0));mutable_captures[name]=dict(path=str(target.relative_to(out)),sha256=digest(target.read_bytes()),original_sha256=digest(raw))
        return json.loads(raw)
    def file_hash(path):
        path=Path(path).resolve()
        if not path.is_relative_to(ROOT):raise ValueError('Owned source required')
        sha=digest(path.read_bytes());inputs[str(path.relative_to(ROOT))]=sha;return sha
    def get(route,label,**query):
        with urlopen(args.url.rstrip('/')+route+('?' +urlencode(query)if query else''),timeout=90)as response:raw=response.read()
        path=out/'http-captures'/(label+'.json.gz');path.parent.mkdir(exist_ok=True);path.write_bytes(gzip.compress(raw,mtime=0));responses[str(path.relative_to(out))]=dict(uncompressed_sha256=digest(raw),sha256=digest(path.read_bytes()),bytes=len(raw));return json.loads(raw)
    def generation(pid,ticks,argv):
        try:
            proc=Path('/proc')/str(pid);fields=(proc/'stat').read_text().rsplit(')',1)[1].split();actual=[s.decode()for s in(proc/'cmdline').read_bytes().split(b'\0')if s]
            return fields[0]not in('Z','X')and int(fields[19])==ticks and actual==argv
        except(OSError,ValueError,IndexError):return False
    try:
        runtime=read(args.observer_output/'runtime.json');owner=read(args.owner/'command/owner.json');launch=read(args.owner/'launch.json');job=launch['jobs'][0]
        check('exact supervisor and server generations are present',generation(job['pid'],job['start_ticks'],job['command'])and generation(owner['owned_pid'],owner['owned_start_ticks'],owner['command'])and runtime['pid']==owner['owned_pid'])
        check('service declares read-only CPU scope',runtime['read_only']and not runtime['gpu_physics_started']and not runtime['inference_started'])
        check('captured service sources match current bytes',all(file_hash(ROOT/name)==sha for name,sha in runtime['source_sha256'].items()))
        check('HTTP service does not start physics',get('/health','health')==dict(status='ready',read_only=True,gpu_physics_started=False))
        catalog=get('/api/catalog','catalog');check('current and historical executions are distinct catalog items',all(any(a['id']==name for a in catalog['runs'])for name in('program-rehearsal-campaign-001','native-room-probe-transfer-003')))
        current=get('/api/state','pending-request',run='program-rehearsal-campaign-001',world=0)
        agent=read(ROOT/'reports/program-rehearsal-campaign-001/agent.json');decision=agent['decisions'][-1]
        check('actual local-model tool selection and rationale are unchanged',current['latest_decision']['selected']==decision['selected']and current['latest_decision']['explanation']==decision['explanation'])
        exact_digest=hashlib.sha256(json.dumps(current['program'],sort_keys=True,separators=(',',':')).encode()).hexdigest()
        actual_version=any(v['sha256']==exact_digest and v['program']==current['program']for v in agent['versions'])
        check('displayed phase uses the actual selected program digest',current['program_sha256']==exact_digest and actual_version and(current['journal']is None or current['program']==current['journal']['program']))
        if current['reported_status']=='waiting_for_physical_queue':
            check('queued request has no invented physics or scientific result',current['pose']is None and current['observations']is None and current['jobs']==[]and current['assessment']is None and current['configured_scene_only'])
        proof=current['request_assessment'];captured=read(ROOT/proof['artifact'])
        check('request review covers the observed decision only',proof['bound_to_inputs']and current['decision_index']in proof['covered_decisions']and proof['checks']==len(captured['checks']))
        completed='native-room-probe-transfer-003'
        for world in range(4):
            kwargs=dict(run=completed,phase='execution',world=world);view=get('/api/state',f'world-{world}-state',**kwargs);configured=get('/api/scene',f'world-{world}-scene',**kwargs)
            check(f'world {world} frozen scene digest',file_hash(ROOT/configured['template'])==configured['template_sha256']and not configured['physical_state_inferred'])
            stage=Usd.Stage.Open(str(ROOT/configured['template']));cache=UsdGeom.XformCache();objects=configured['geometry']['objects']
            check(f'world {world} native object paths and affine transforms',all(stage.GetPrimAtPath(o['path']).IsValid()and o['matrix']==[cache.GetLocalToWorldTransform(stage.GetPrimAtPath(o['path']))[i][j]for i in range(4)for j in range(4)]for o in objects))
            check(f'world {world} scene omits unobserved robot poses',not any(o['path'].startswith(('/World/Mobile/','/World/Arm/','/World/PickSample'))for o in objects))
            folder=ROOT/'reports'/completed/'execution';physical=folder/'session/physical';body=read(physical/'qualification.json');client=read(folder/f'session/client-world-{world}.json');actions=[r for r in client['events']if r['kind']=='action'];plan=read(folder/'plan.json')
            check(f'world {world} fixed graph is original authored command sequence',[n['command']for n in view['program']['nodes'].values()if n['kind']=='command']==plan['commands'])
            check(f'world {world} journal preserves exact actual observations',all(row['observation']==action['observation']and row['next_observation']==action.get('next_observation')for row,action in zip(view['journal']['nodes'],actions))and len(view['journal']['nodes'])==len(actions))
            episode=next(e for e in body['completed_episodes']if e['id']==world)
            check(f'world {world} own terminal evaluation',view['worlds'][world]['terminal_evaluation']==episode['terminal_evaluation'])
            audit=read(folder/'room-plan-audit.json')
            check(f'world {world} scientific assessment remains independently bound',view['assessment']['bound_to_inputs']and all(file_hash(folder/name)==sha for name,sha in audit['input_sha256'].items()))
            check(f'world {world} invalid science is preserved',(view['assessment']['valid'],view['assessment']['invalid'],view['assessment']['unscored'])==(2,2,0))
            history=get('/api/trajectory',f'world-{world}-poses',**kwargs);frames=[json.loads(line)for line in(ROOT/history['source']).read_bytes().splitlines()if line];actual=[]
            for index,frame in enumerate(frames):
                own=next((r for r in frame.get('worlds',[])if r.get('id')==world),None)
                if own and own.get('articulation'):actual.append(dict(step=frame['steps'],trajectory_index=index,**own['articulation']))
            check(f'world {world} all replay poses are exact own-world articulation',len(actual)==len(history['frames'])and all(all(a[k]==b[k]for k in('step','trajectory_index','body_poses_m_xyzw','sample_pose_m_xyzw','root_pose_m_xyzw'))for a,b in zip(actual,history['frames'])))
            check(f'world {world} replay source digest',file_hash(ROOT/history['source'])==history['source_sha256'])
            for job in view['jobs']:
                instrument=get('/api/instrument',f'world-{world}-instrument',job=job['id'],**kwargs);trace=read(ROOT/instrument['trace']);check(f'world {world} trace digest',file_hash(ROOT/instrument['trace'])==instrument['trace_sha256'])
                check(f'world {world} native surface triangles',instrument['triangles']==trace['surface_triangles'])
                for i,frame in enumerate(instrument['frames']):
                    native=read(ROOT/frame['state_source']);sample=trace['frames'][frame['frame']]
                    check(f'world {world} snapshot {i} exact native mesh, actuator, force and energy',native['world']==world and native['job_id']==job['id']and native['step']==frame['step']and native['mesh_points_m']==frame['points_m']and native['crosshead_pose_m']==frame['crosshead_pose_m']and sample['upper_reaction_N'][2]==frame['force_N']and sample['energy_J']==frame['energy_J']and sample['height_m']==frame['height_m'])
                    check(f'world {world} snapshot {i} matching camera',file_hash(ROOT/frame['image'])==frame['image_sha256']==native['image_sha256'])
        status='operator_correspondence_verified'
    except Exception as exc:
        status='failed';checks.append(dict(name='review exception',passed=False,detail=repr(exc)))
    source_names=[str(Path(__file__).relative_to(ROOT)),'tests/test_program_observer.py','tests/program-evidence.test.mjs']
    source_hashes={}
    for name in source_names:
        raw=(ROOT/name).read_bytes();target=out/'sources'/name;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(raw);source_hashes[name]=digest(raw)
    report=dict(status=status,recorded_utc=datetime.now(timezone.utc).isoformat(),checks=checks,source_sha256=source_hashes,input_sha256=inputs,http_captures=responses,mutable_input_captures=mutable_captures,workflow_qualification_inferred=False,scope=__doc__)
    (out/'qualification.json').write_text(json.dumps(report,indent=2)+'\n');print(dict(status=status,checks=len(checks),failed=[c for c in checks if not c['passed']]))
    return 0 if status=='operator_correspondence_verified'else 1


if __name__=='__main__':raise SystemExit(main())

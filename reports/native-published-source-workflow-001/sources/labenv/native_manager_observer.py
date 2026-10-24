"""Human-only full-room observer for native Arena manager workflows.

Live events, configured furniture, recorded poses, native instrument readbacks,
worker identity and private scientific evaluation are separate evidence. No
endpoint advances physics, controls a device or supplies an agent observation.
"""
from functools import lru_cache
import hashlib
from http.server import BaseHTTPRequestHandler
import json
from pathlib import Path,PurePosixPath
import re
import time
from urllib.parse import parse_qs,unquote,urlparse

from .program_observer import snapshot,process

CASES={
    'native-furnished-workflow-004':dict(owner='087',label='Complete native reference workflow',control='Fixed engineering reference; no LLM decisions'),
    'native-furnished-interactive-002':dict(owner='086',label='Explicit native scientific skills',control='Engineering reference exercising the public action interface; no LLM decisions'),
}


def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def folder_for(root,run):
    if run not in CASES:raise ValueError('Known native manager case required')
    return Path(root).resolve()/'reports'/run


def read(root,run,name,optional=False):
    folder=folder_for(root,run)
    path=folder/name
    if not path.resolve().is_relative_to(folder):raise ValueError('Native evidence path left its run')
    value=snapshot(path,optional=optional,limit=64*1024*1024)
    if value:value.update(path=str(path.relative_to(Path(root).resolve())))
    return value


def binding(root,run):
    folder=folder_for(root,run);admission=read(root,run,'admission.json')['data']
    values=admission.get('frozen_input_sha256',{})
    return dict(frozen_inputs_match=bool(values)and all(sha(folder/name)==digest for name,digest in values.items()),
                source_sha256=admission['source_sha256'],num_envs=admission['num_envs'])


def runtime(root,run):
    owner=Path(root)/'reports'/('development-owned-qualification-'+CASES[run]['owner'])
    launch=snapshot(owner/'launch.json',optional=True);record=snapshot(owner/'command/owner.json',optional=True)
    result=dict(owner_verified=False,native_worker_identity_verified=False,scope='Point-in-time PID/start/argv/parent verification; no physics heartbeat or scientific success inferred.')
    if not launch or not record:return result
    job=launch['data']['jobs'][0];supervisor=process(job['pid'],job['start_ticks'],job['command']);child=record['data']
    coordinator=process(child.get('owned_pid'),child.get('owned_start_ticks'),child.get('command'))
    result.update(owner_verified=supervisor['verified']and coordinator['verified']and coordinator.get('parent_pid')==supervisor['pid'],owner=supervisor,coordinator=coordinator)
    worker=read(root,run,'worker/owner.json',optional=True)
    if worker:
        value=worker['data'];native=process(value.get('owned_pid'),value.get('owned_start_ticks'),value.get('command'))
        result.update(native_worker=native,native_worker_identity_verified=result['owner_verified']and native['verified']and native.get('parent_pid')==coordinator['pid'],worker_reported_status=value.get('status'))
    return result


def catalog(root):
    rows=[]
    for run,meta in CASES.items():
        admission=read(root,run,'admission.json',optional=True)
        if admission:
            rows.append(dict(id=run,label=meta['label'],num_envs=admission['data']['num_envs']))
    return dict(runs=rows,scope=__doc__)


def view(root,run,world=0):
    bound=binding(root,run)
    if bound['frozen_inputs_match']is not True:raise ValueError('Frozen native workflow inputs changed')
    if type(world)is not int or not 0<=world<bound['num_envs']:raise ValueError('Known native laboratory required')
    observation=read(root,run,'execution.json',optional=True)or read(root,run,'live.json',optional=True)
    record=observation['data']if observation else{}
    qualification=read(root,run,'qualification.json',optional=True)
    assessment=None
    if qualification:
        q=qualification['data'];inputs=q.get('input_sha256',{})
        matched=bool(inputs)and all(sha(folder_for(root,run)/name)==digest for name,digest in inputs.items())
        assessment=dict(status=q['status'],input_hashes_match=matched,qualified=q.get('native_complete_bounded_workflow_qualified')is True and matched,
                        source=qualification['path'],sha256=qualification['sha256'],checks=len(q.get('checks',[])))
    current={w['id']:w for w in record.get('worlds',[])}
    completed=record.get('completed_episodes',[])
    worlds=[]
    for i in range(bound['num_envs']):
        active=current.get(i,{})
        ended=[e for e in completed if e['id']==i]
        events=active.get('events',[])
        terminal=ended[-1].get('terminal_evaluation')if ended else None
        worlds.append(dict(id=i,epoch=active.get('epoch'),last_event=events[-1]if events else None,
                           completed_epochs=len(ended),private_terminal_evaluation=terminal))
    own=current.get(world,{});events=own.get('events',[])
    readings=[dict(step=e['step'],epoch=e['epoch'],mass_kg=e['mass_kg'],revision=e['revision'],label=e.get('label'),quality=e['quality'])for e in events if e.get('outcome')=='mass']
    supports=[e for e in events if e.get('outcome')in('support_observation','support_withdrawal_started','support_withdrawal_completed','support_withdrawal_no_effect')]
    deposits=[e for e in events if e.get('outcome')=='verified_deposit']
    episodes=[e for e in completed if e['id']==world]+([own]if own else[])
    all_events=[e for episode in episodes for e in episode.get('events',[])]
    submitted={e['job_id']:e for e in all_events if e.get('outcome')=='assay_submitted'}
    jobs={}
    for batch_index,batch in enumerate(record.get('instrument_batches',[])):
        if not any(key in submitted for key in batch['job_ids']):continue
        source=read(root,run,f'spatial-batches/batch-{batch_index:03d}/batch.json',optional=True)
        if not source:continue
        values=source['data']
        for index,key in enumerate(batch['job_ids']):
            if key not in submitted or index>=len(values.get('results',[])):continue
            request=submitted[key];result=values['results'][index]
            if values['inputs'][index]!=request['parameters']or result['specimen_id']!=request['parameters']['specimen_id']:
                raise ValueError('Native solver batch differs from the submitted world/job')
            completed_assay=any(e.get('outcome')=='assay'and e['job_id']==key for e in all_events)
            refused=any(e.get('outcome')=='spatial_result_refused'and e['job_id']==key for e in all_events)
            jobs[key]=dict(id=key,world=world,epoch=request['epoch'],step=request['step'],result=result,
                status='assay_completed'if completed_assay else 'numerical_result_refused'if refused else'solver_result_recorded_assay_not_completed',
                batch_source=source['path'],batch_sha256=source['sha256'])
    trajectory=folder_for(root,run)/'trajectories.json'
    pose_recorded=trajectory.is_file()and bool(record.get('robot_body_names'))
    peak=record.get('peak_workstation_contact_N')
    return dict(schema_version='native-manager-operator-1',run=run,world=world,num_envs=bound['num_envs'],worlds=worlds,
        control=CASES[run]['control'],reported_status=record.get('status','not_observed'),error=record.get('error'),
        step=record.get('steps'),record_age_s=None if not observation else max(0,time.time()-observation['mtime_s']),
        source=None if not observation else observation['path'],source_sha256=None if not observation else observation['sha256'],
        input_binding=bound,runtime=runtime(root,run),assessment=assessment,
        events=events,readings=readings,support_events=supports,last_measured_deposit=deposits[-1]if deposits else None,
        scientific_actions=[e for e in record.get('scientific_actions',[])if e['world']==world],
        jobs=list(jobs.values()),pose_replay_available=pose_recorded,camera_captured=False,
        peak_monitored_contact_N=None if not peak else peak[world],
        private_evaluator_scope='Human-only terminal assessment; never agent input. A completed operation and a trustworthy conclusion are distinct.',
        geometry_scope='Configured furniture and initial fixture geometry. Robot motion appears only from actual saved link poses; no inferred movement or camera frames.',scope=__doc__)


@lru_cache(maxsize=8)
def frozen_scene(path,digest):
    from .room_observer import export_scene
    value=export_scene(path)
    if sha(path)!=digest:raise ValueError('Configured geometry changed during observation')
    return value


def scene(root,run,world):
    state=view(root,run,world);folder=folder_for(root,run)
    path=folder/'manager-room.usdc'
    if not path.is_file():path=folder/'source-room.usdc'
    digest=sha(path)
    return dict(world=world,template=str(path.relative_to(Path(root).resolve())),template_sha256=digest,
                geometry=frozen_scene(str(path),digest),network=read(root,run,'network.json')['data'],physical_state_inferred=False,scope=state['geometry_scope'])


def trajectory(root,run,world):
    state=view(root,run,world)
    if not state['pose_replay_available']:raise ValueError('Native link-pose file has not been saved; no robot pose is inferred from events')
    value=read(root,run,'trajectories.json');record=read(root,run,'execution.json')['data'];frames=[]
    count=len(record['robot_body_names'])
    for frame in value['data']:
        links=frame['robot_link_poses_m_xyzw'][world]
        if len(links)!=count or any(len(p)!=7 for p in links):raise ValueError('Native link geometry/pose identity differs')
        frames.append(dict(step=frame['step'],root_pose_m_xyzw=frame['robot_root_pose_m_xyzw'][world],body_poses_m_xyzw=links,
            sample_pose_m_xyzw=frame['sample_pose_m_xyzw'][world],epoch=frame['states'][world]['epoch']))
    if any(b['step']<a['step']for a,b in zip(frames,frames[1:])):raise ValueError('Native pose records are unordered')
    return dict(world=world,frames=frames,source=value['path'],source_sha256=value['sha256'],qualification=state['assessment'],scope='Exact recorded native samples. No interpolation. Qualification and recorded pose availability are separate.')


def robot(root,run,world):
    from pxr import Usd
    from .room_observer import export_robot
    frames=trajectory(root,run,world)
    record=read(root,run,'execution.json')['data'];folder=folder_for(root,run);template=folder/'manager-room.usdc'
    stage=Usd.Stage.Open(str(template));dimensions=list(stage.GetPrimAtPath('/World/PickSample').GetAttribute('xformOp:scale').Get())
    result=export_robot(template,record['robot_body_names'],read(root,run,'backend.json')['data'],dimensions)
    result.update(trajectory_source_sha256=frames['source_sha256'],template_sha256=sha(template))
    return result


def instrument(root,run,world,job):
    state=view(root,run,world)
    selected=next((j for j in state['jobs']if j['id']==job),None)
    if selected is None:raise ValueError('Source-bound native solver job in this world required')
    folder=folder_for(root,run);result=selected['result'];path=Path(result['trace_artifact']).resolve()
    if not path.is_relative_to(folder):raise ValueError('Native trace left its run')
    trace=snapshot(path,limit=64*1024*1024)
    if trace['sha256']!=result['trace_sha256']:raise ValueError('Native instrument trace changed')
    body=(read(root,run,'execution.json',optional=True)or read(root,run,'live.json'))['data'];frames=[]
    for item in sorted((c for c in body.get('material_readbacks',[])if c['world']==world and c['job_id']==job),key=lambda c:c['frame']):
        capture=read(root,run,item['path'])
        if capture['sha256']!=item['sha256']:raise ValueError('Native mesh readback changed')
        data=capture['data'];frame=trace['data']['frames'][item['frame']]
        if data['world']!=world or data['job_id']!=job or data['frame']!=item['frame']:raise ValueError('Native mesh readback belongs to another world/job')
        frames.append(dict(frame=item['frame'],step=data['observed_step'],provider_time_s=data['provider_time_s'],points_m=data['points_m'],
            crosshead_pose_m=data['crosshead_pose_m_xyzw'][:3],force_N=frame['upper_reaction_N'][2],height_m=frame['height_m'],energy_J=frame['energy_J'],
            state_source=capture['path'],state_sha256=capture['sha256']))
    if not frames:raise ValueError('No actual applied native mesh snapshots exist')
    network=read(root,run,'network.json')['data']
    return dict(world=world,job=job,epoch=selected['epoch'],job_status=selected['status'],frames=frames,triangles=trace['data']['surface_triangles'],
        guard_closed_z_m=network['compression_guard']['closed_z_m'],trace=str(path.relative_to(Path(root).resolve())),trace_sha256=trace['sha256'],
        camera_captured=False,scope='Actual applied native USD mesh and PhysX actuator snapshots. Browser rendering is not an Isaac camera. Synthetic elasticity; no empirical fidelity claim.')


def handler_for(root,assets):
    root=Path(root).resolve()
    class Handler(BaseHTTPRequestHandler):
        def log_message(self,*_args):pass
        def reply(self,value,status=200,mime='application/json'):
            raw=value if isinstance(value,bytes)else json.dumps(value,allow_nan=False,separators=(',',':')).encode()
            self.send_response(status);self.send_header('Content-Type',mime);self.send_header('Content-Length',str(len(raw)))
            self.send_header('Cache-Control','no-store');self.send_header('X-Content-Type-Options','nosniff');self.end_headers()
            try:self.wfile.write(raw)
            except(BrokenPipeError,ConnectionResetError):pass
        def do_GET(self):
            if self.headers.get('Host')not in(f'127.0.0.1:{self.server.server_port}',f'localhost:{self.server.server_port}'):
                return self.reply(dict(error='Local observer host required'),403)
            try:
                parsed=urlparse(self.path);path=unquote(parsed.path);query=parse_qs(parsed.query,keep_blank_values=True,strict_parsing=True)
                if any(len(values)!=1 for values in query.values()):raise ValueError('Duplicate query parameters forbidden')
                q={key:values[0]for key,values in query.items()}
                if path in assets:
                    raw,mime=assets[path];return self.reply(raw,mime=mime)
                if path=='/health':return self.reply(dict(status='ready',read_only=True,gpu_physics_started=False,inference_started=False))
                if path=='/api/catalog':return self.reply(catalog(root))
                if path=='/evidence':
                    if set(q)-{'path','sha256'}:raise ValueError('Known evidence query required')
                    name=q.get('path','');parts=PurePosixPath(name).parts
                    if len(parts)<3 or parts[0]!='reports'or parts[1]not in CASES or '\\'in name or '..'in parts or str(PurePosixPath(name))!=name:
                        raise ValueError('Canonical evidence in a known native run required')
                    source=(root/name).resolve()
                    if not source.is_relative_to(folder_for(root,parts[1]))or source.suffix!='.json':raise ValueError('Bounded native JSON evidence required')
                    value=snapshot(source,limit=64*1024*1024)
                    if 'sha256'in q and value['sha256']!=q['sha256']:raise ValueError('Native evidence advanced or checksum differs')
                    raw=source.read_bytes()
                    if hashlib.sha256(raw).hexdigest()!=value['sha256']:raise ValueError('Native evidence advanced during response')
                    return self.reply(raw)
                if set(q)-{'run','world','job'}:raise ValueError('Unknown native observer argument')
                run=q.get('run','');world_text=q.get('world','0')
                if not re.fullmatch(r'0|[1-9][0-9]*',world_text):raise ValueError('Canonical world integer required')
                world=int(world_text)
                getters={'/api/state':view,'/api/scene':scene,'/api/trajectory':trajectory,'/api/robot':robot}
                if path in getters:return self.reply(getters[path](root,run,world))
                if path=='/api/instrument':return self.reply(instrument(root,run,world,q.get('job')))
                return self.reply(dict(error='Unknown native observer route'),404)
            except(OSError,ValueError,KeyError,TypeError,IndexError)as exc:return self.reply(dict(error=str(exc)),409)
        def do_POST(self):self.reply(dict(error='Human read-only observer; no launch, robot, reset, device or inference action'),405)
        do_PUT=do_PATCH=do_DELETE=do_POST
    return Handler

"""Human-only inspection of programs, exact native observations and frozen rooms.

Configured geometry, an owned planning process, a native worker, pose/camera age,
recorded completion and independent scientific assessment remain separate facts.
No observer operation controls a device, changes a report or supplies agent input.
"""
from copy import deepcopy
from functools import lru_cache
import hashlib
import json
from pathlib import Path
import re
import time

from .observer_digest_cache import sha256_file
from .scientific_program import validate_program

RUN=re.compile(r'(?:(?:program-rehearsal-campaign|native-room-model-program|native-room-reference-program)-[a-z0-9-]{1,70}|native-room-probe-transfer-003)')
PHASE=re.compile(r'(?:execution|final-execution|rehearsal-[0-9]{3})')


def owned(path,base):
    base=Path(base).resolve();path=Path(path).resolve()
    if not path.is_relative_to(base):raise ValueError('Evidence path leaves its owned directory')
    return path


def snapshot(path,*,optional=False,limit=32*1024*1024):
    path=Path(path)
    try:
        before=path.stat()
        if before.st_size>limit:raise ValueError('Observer evidence exceeds its bounded inline size')
        raw=path.read_bytes();after=path.stat()
    except FileNotFoundError:
        if optional:return None
        raise
    key=lambda s:(s.st_dev,s.st_ino,s.st_size,s.st_mtime_ns,s.st_ctime_ns)
    if key(before)!=key(after):raise ValueError('Evidence advanced during observation; read the same run again')
    return dict(data=json.loads(raw),sha256=hashlib.sha256(raw).hexdigest(),mtime_s=after.st_mtime)


def program_digest(value):return hashlib.sha256(json.dumps(value,sort_keys=True,separators=(',',':')).encode()).hexdigest()


def process(pid,ticks=None,command=None):
    result=dict(verified=False,pid=pid,scope='Point-in-time OS identity; not a physics heartbeat or scientific outcome.')
    if type(pid)is not int or pid<=1:return result
    try:
        proc=Path('/proc')/str(pid);fields=(proc/'stat').read_text().rsplit(')',1)[1].split()
        argv=[v.decode()for v in(proc/'cmdline').read_bytes().split(b'\0')if v]
        result.update(start_ticks=int(fields[19]),parent_pid=int(fields[1]),state=fields[0],command=argv,
            verified=fields[0]not in('Z','X')and(ticks is None or int(fields[19])==ticks)and(command is None or argv==command))
    except (OSError,ValueError,IndexError):pass
    return result


def argument(command,flag):
    if not isinstance(command,list)or command.count(flag)!=1:return None
    i=command.index(flag)+1;return command[i]if i<len(command)else None


def owner_records(root):
    root=Path(root).resolve();rows=[]
    for path in sorted((root/'reports').glob('development-owned-qualification-*/launch.json')):
        launch=snapshot(path)['data'];record=snapshot(path.parent/'command/owner.json',optional=True)
        if not record:continue
        data=record['data'];output=argument(data.get('command'),'--output')
        if output is None:continue
        target=Path(output);target=(target if target.is_absolute()else root/target).resolve()
        if not target.is_relative_to(root/'reports'):continue
        jobs=launch.get('jobs',[])
        if len(jobs)!=1:continue
        supervisor=process(jobs[0].get('pid'),jobs[0].get('start_ticks'),jobs[0].get('command'))
        child=process(data.get('owned_pid'),data.get('owned_start_ticks'),data.get('command'))
        rows.append(dict(record=str(path.relative_to(root)),output=target,launch=launch,owner=data,
            supervisor=supervisor,child=child,verified=supervisor['verified']and child['verified']and child.get('parent_pid')==supervisor['pid']))
    return rows


def run_record(root,run):
    if not isinstance(run,str)or not RUN.fullmatch(run):raise ValueError('Known program campaign name required')
    folder=owned(Path(root)/'reports'/run,Path(root)/'reports')
    names=['campaign.json','run.json','qualification.json','request-admission-snapshot.json','admission-snapshot.json']
    for name in names:
        record=snapshot(folder/name,optional=True)
        if record:return folder,record,name
    raise ValueError('Program campaign has no observed or recorded admission')


def bound_inputs(folder,manifest):
    try:return bool(manifest)and all(sha256_file(owned(folder/name,folder))==sha for name,sha in manifest.items())
    except (OSError,ValueError,TypeError):return False


def catalog(root):
    root=Path(root).resolve();runs=[]
    for folder in sorted((root/'reports').iterdir()):
        if not RUN.fullmatch(folder.name):continue
        try:
            _,record,name=run_record(root,folder.name);data=record['data']
            runs.append(dict(id=folder.name,status=data.get('status'),kind='recorded_fixed_sequence'if folder.name=='native-room-probe-transfer-003'else'rehearsal_campaign'if folder.name.startswith('program-rehearsal')else data.get('program_origin'),
                source='reports/'+folder.name+'/'+name,recorded_admission_only='snapshot'in name))
        except (OSError,ValueError,KeyError):continue
    return dict(runs=runs,scope=__doc__)


def bundle(root,folder,record):
    from .room_worlds import load_bundle
    if folder.name=='native-room-probe-transfer-003':
        session=snapshot(folder/'execution/session/session.json')['data']
        if not bound_inputs(folder/'execution/session',session['scene_input_sha256']):raise ValueError('Recorded room inputs changed')
        return load_bundle(folder/'execution/session/frozen-worlds/worlds.json',4)
    if not bound_inputs(folder,record['frozen_input_sha256']):raise ValueError('Frozen program inputs no longer match their admission hashes')
    path=owned(folder/'frozen/worlds/worlds.json',folder)
    return load_bundle(path,4)


@lru_cache(maxsize=8)
def exported_scene(path,digest):
    from .room_observer import export_scene
    result=export_scene(path)
    if sha256_file(path)!=digest:raise ValueError('Frozen geometry changed while being exported')
    return result


def scene(root,run,world=0):
    folder,record,_=run_record(root,run)
    if type(world)is not int or not 0<=world<4:raise ValueError('Known laboratory required')
    source=bundle(root,folder,record['data']);path=source['templates'][world];digest=sha256_file(path)
    return dict(schema_version='program-observer-scene-1',world=world,template=str(path.relative_to(Path(root).resolve())),template_sha256=digest,
        geometry=exported_scene(str(path),digest),network=source['networks'][world],physical_state_inferred=False,
        scope='Frozen configured laboratory geometry. Dynamic robot/sample poses and live pixels are separate observations.')


def native_runtime(root,physical,owner):
    empty=dict(verified=False,worker=None,scope='Native command, parent and session identity are checked separately from pose/camera age.')
    session=snapshot(physical.parent/'session.json',optional=True)
    if not session or not owner or not owner['verified']:return empty
    data=session['data'];worker=process(data.get('owned_pid'),command=data.get('command'))
    command=worker.get('command',[])
    output=argument(command,'--output');session_id=argument(command,'--control-session-id')
    if not output:return empty
    actual_output=Path(output);actual_output=(actual_output if actual_output.is_absolute()else Path(root)/actual_output).resolve()
    verified=(worker['verified']and data.get('coordinator_pid')==owner['child']['pid']
        and worker.get('parent_pid')==owner['child']['pid']and actual_output==physical
        and session_id==data.get('session_id')and isinstance(session_id,str)and len(session_id)>=16
        and str(Path(root)/'scripts/qualify_native_labs.py')in command and argument(command,'--control-protocol')=='2')
    return dict(verified=bool(verified),worker=worker if verified else None,session_id=data.get('session_id'),scope=empty['scope'])


def camera(root,physical,world):
    image=owned(physical/f'world-{world}/live-frame.png',physical);meta=image.with_name('frame.json')
    if not image.is_file()or not meta.is_file():return None
    before=meta.read_bytes();a=image.stat();raw=image.read_bytes();b=image.stat();after=meta.read_bytes()
    if before!=after or(a.st_ino,a.st_mtime_ns,a.st_size)!=(b.st_ino,b.st_mtime_ns,b.st_size)or b.st_mtime_ns>meta.stat().st_mtime_ns:
        return None
    value=json.loads(before)
    if not raw.startswith(b'\x89PNG\r\n\x1a\n')or type(value.get('step'))is not int:return None
    return dict(step=value['step'],age_s=max(0,time.time()-b.st_mtime),sha256=hashlib.sha256(raw).hexdigest(),path=str(image.relative_to(Path(root).resolve())))


def request_assessment(root,folder,agent):
    choices=[]
    for path in(Path(root)/'reports').glob('program-rehearsal-prefix-*/snapshot.json'):
        value=snapshot(path)['data']
        if value.get('parent_campaign')!=str(folder.relative_to(Path(root).resolve())):continue
        qualification=snapshot(path.parent/'qualification.json',optional=True)
        if qualification:choices.append((path.stat().st_mtime,path.parent,qualification['data']))
    if not choices:return None
    _,base,data=max(choices,key=lambda row:row[0]);bound=bound_inputs(Path(root),data.get('input_sha256',{}))
    captured=snapshot(base/'agent.json')['data'];covered=[]
    for i,old in enumerate(captured.get('decisions',[])):
        current=agent.get('decisions',[])
        if i>=len(current):break
        if all(old.get(k)==current[i].get(k)for k in('context','choices','selected','calls')):covered.append(i)
    return dict(status=data['status'],bound_to_inputs=bound,checks=len(data.get('checks',[])),covered_decisions=covered,
        actual_model_calls=data.get('actual_model_calls'),completed_rehearsals_verified=data.get('completed_rehearsals_verified',[]),
        artifact=str((base/'qualification.json').relative_to(Path(root).resolve())),
        scope='Recorded independent request-prefix review. Does not qualify later decisions or pending physics.')


def queue(root,owner,owners):
    rows=[];seen=set();lookup={row['record']:row for row in owners};current=owner
    while current and current['record']not in seen and len(rows)<20:
        seen.add(current['record']);launch=current['launch'];path=current['output'];status=None;worker=None
        for name in('campaign.json','run.json','qualification.json','operator.json'):
            data=snapshot(path/name,optional=True)
            if data:status=data['data'];break
        active_case=(status or {}).get('active_case')
        if active_case and re.fullmatch('[a-z0-9-]{1,60}',active_case):
            detail=snapshot(path/'workers'/active_case/'owner.json',optional=True)
            if detail:
                d=detail['data'];observed=process(d.get('owned_pid'),d.get('owned_start_ticks'),d.get('command'))
                progress=snapshot(path/active_case/'process.json',optional=True)
                worker=dict(verified=observed['verified'],pid=observed.get('pid'),case=active_case,steps=(progress or {}).get('data',{}).get('steps'))
        rows.append(dict(owner=current['record'],name=path.name,reported_status=(status or {}).get('status'),owned_processes_verified=current['verified'],active_worker=worker))
        dependency=launch.get('physical_dependency')or launch.get('dependency')or argument(current['owner'].get('command'),'--after-owner-record')
        if dependency is None:break
        path=Path(dependency);path=(path if path.is_absolute()else Path(root)/path).resolve()
        current=lookup.get(str(path.relative_to(Path(root).resolve())))if path.is_relative_to(Path(root).resolve())else None
    return list(reversed(rows))


def state(root,run,phase=None,world=0):
    root=Path(root).resolve();folder,record,source_name=run_record(root,run);data=record['data']
    if type(world)is not int or not 0<=world<4:raise ValueError('Known laboratory required')
    if phase is not None and not PHASE.fullmatch(phase):raise ValueError('Known physical phase required')
    configured=bundle(root,folder,data);agent_record=snapshot(folder/'agent.json',optional=True);agent=agent_record['data']if agent_record else{}
    planned='final-execution'if run.startswith('program-rehearsal')else'execution'
    phases=deepcopy(data.get('phases')or[dict(name=planned,role='reference'if data.get('program_origin')=='reference'else'evaluation',status='not_requested'if planned=='final-execution'else data.get('status'))])
    if phase is None:phase=phases[-1]['name']
    if not any(p['name']==phase for p in phases):raise ValueError('Phase is not part of this campaign')
    selected=next(p for p in phases if p['name']==phase);physical=owned(folder/phase/'session/physical',folder)
    owners=owner_records(root);owner=next((row for row in owners if row['output']==folder),None)
    runtime=native_runtime(root,physical,owner)
    fixed=run=='native-room-probe-transfer-003'
    if fixed:
        plan=snapshot(folder/phase/'plan.json')['data'];commands=plan['commands']
        program=dict(schema_version='scientific-program-1',entry='n0',max_steps=len(commands)+1,max_commands=len(commands),
            nodes={**{f'n{i}':dict(kind='command',command=command,next=f'n{i+1}')for i,command in enumerate(commands)},f'n{len(commands)}':dict(kind='stop')})
        program_source=str((folder/phase/'plan.json').relative_to(root))
    elif agent:
        versions=agent['versions'];wanted=selected.get('program_sha256');entry=next((v for v in reversed(versions)if wanted is None or v['sha256']==wanted),None)
        if entry is None:raise ValueError('Phase program does not match a recorded model version')
        program=entry['program'];program_source=str((folder/'agent.json').relative_to(root))
    else:
        value=snapshot(folder/'frozen/program.json',optional=True)
        if value:program=value['data'];program_source=str((folder/'frozen/program.json').relative_to(root))
        else:
            value=snapshot(folder/'frozen/initial-author-review/author/program.json');program=value['data'];program_source=str((folder/'frozen/initial-author-review/author/program.json').relative_to(root))
    validate_program(program);expected=program_digest(program)
    journal_record=snapshot(folder/phase/f'program-world-{world}.json',optional=True);journal=journal_record['data']if journal_record else None
    journal_source=str((folder/phase/f'program-world-{world}.json').relative_to(root))if journal else None
    if fixed:
        traffic=snapshot(folder/phase/f'session/client-world-{world}.json')['data'];actions=[a for a in traffic['events']if a['kind']=='action']
        if[a['command']for a in actions]!=commands[:len(actions)]:raise ValueError('Recorded fixed procedure differs from actual client commands')
        rows=[dict(index=i,node=f'n{i}',kind='command',command=a['command'],status='delivered'if a['status']=='completed'else'executing',observation=a['observation'],next_observation=a.get('next_observation'))for i,a in enumerate(actions)]
        journal=dict(schema_version='recorded-fixed-plan-projection-1',program=program,program_sha256=expected,world=world,nodes=rows,
            commands_attempted=len(actions),status='recorded',terminal_evaluation=actions[-1].get('terminal_evaluation')if actions else None)
        journal_source=str((folder/phase/f'session/client-world-{world}.json').relative_to(root))
    if journal and(journal.get('program')!=program or journal.get('program_sha256')!=expected or journal.get('world')!=world):raise ValueError('Native program journal differs from the selected graph/world')
    progress=snapshot(physical/'progress.json',optional=True);body=snapshot(physical/'qualification.json',optional=True);body_path=physical/'qualification.json'
    if body is None:body=snapshot(physical/'live.json',optional=True);body_path=physical/'live.json'
    own=next((w for w in(progress or {}).get('data',{}).get('worlds',[])if w.get('id')==world),None)
    pose=None;robot=None
    if progress and own:
        from .room_pose_records import progress_robot_samples
        cfg=(body or snapshot(physical/'scene.json',optional=True)or{}).get('data',{})
        samples=progress_robot_samples([progress['data']],world,len(cfg.get('robot_bodies',[])))
        if samples:
            sample=samples[-1];sample.pop('trajectory_index',None)
            pose=dict(sample=sample,age_s=max(0,time.time()-progress['mtime_s']),source_step=progress['data']['steps'],source_sha256=progress['sha256'],source_kind='progress_snapshot')
            robot=dict(body_names=cfg['robot_bodies'],backend=cfg['backend_config'],sample_dimensions_m=cfg['specimen_dynamics']['dimensions_m'])
    assessment_path=folder/phase/('room-plan-audit.json'if fixed else'program-audit.json');assessment=snapshot(assessment_path,optional=True)
    assessment_data=None
    if assessment:
        a=assessment['data'];assessment_data=dict(status=a['status'],bound_to_inputs=bound_inputs(folder/phase,a.get('input_sha256',{})),
            execution_integrity_passed=a.get('execution_integrity_passed'),valid=a.get('scientific_valid_episodes'),invalid=a.get('scientific_invalid_episodes'),unscored=a.get('scientific_unscored_episodes'),
            artifact=str(assessment_path.relative_to(root)))
    observations=None
    if journal:
        nodes=journal.get('nodes',[])
        observations=(nodes[-1].get('next_observation')or nodes[-1].get('observation'))if nodes else journal.get('initial_observation')
    worlds=[];episodes=(body or{}).get('data',{}).get('completed_episodes',[])
    for i,network in enumerate(configured['networks']):
        live=next((w for w in(progress or{}).get('data',{}).get('worlds',[])if w.get('id')==i),None)
        architecture=network.get('spatial_architectures',[{}]*4)[i]
        ended=next((e for e in reversed(episodes)if e['id']==i),None)
        worlds.append(dict(id=i,layout=network['id'],architecture=architecture.get('geometry'),status=(live or{}).get('episode_status'),pose_observed=live is not None,
            terminal_evaluation=ended.get('terminal_evaluation')if ended else None))
    episode=next((e for e in reversed(episodes)if e['id']==world),None)or next((e for e in(body or{}).get('data',{}).get('worlds',[])if e.get('id')==world),{})
    jobs=[dict(id=e['job_id'],step=e['step'],provider=e['result'].get('provider'),energy_J=e['result'].get('elastic_strain_energy_J'))for e in episode.get('events',[])if e.get('outcome')=='assay']
    contact=(body or{}).get('data',{}).get('peak_workstation_contact_N')
    latest=agent.get('decisions',[])[-1]if agent.get('decisions')else None
    return dict(schema_version='program-operator-state-1',observed_unix_s=time.time(),run=run,reported_status=data.get('status'),recorded_admission_only='snapshot'in source_name,
        source='reports/'+run+'/'+source_name,phases=phases,selected_phase=phase,world=world,worlds=worlds,model=data.get('model'),controller='recorded_fixed_sequence'if fixed else data.get('program_origin')or'shared_model_program',
        owner_verified=bool(owner and owner['verified']),native_runtime=runtime,queue=queue(root,owner,owners),
        program=program,program_sha256=expected,program_source=program_source,journal=journal,journal_source=journal_source,
        latest_decision=deepcopy(latest),decision_index=len(agent.get('decisions',[]))-1,request_assessment=request_assessment(root,folder,agent)if agent else None,
        observations=observations,pose=pose,robot_configuration=robot,native_image=camera(root,physical,world),assessment=assessment_data,
        events_source=str(body_path.relative_to(root))if body else None,jobs=jobs,
        monitored_contact=dict(peak_N=contact[world],threshold_N=1.,scope='Declared robot/workstation contact monitor only; other hazards are not assessed.')if contact and len(contact)>world else None,
        replay_available=bool(body and body['data'].get('all_episodes_terminal')and(physical/'trajectory.jsonl').is_file()),
        configured_scene_only=pose is None,scope=__doc__)


def robot_geometry(root,run,phase,world):
    view=state(root,run,phase,world)
    if view['robot_configuration']is None:raise ValueError('No actual robot pose/configuration has been observed')
    from .room_observer import export_robot
    folder,record,_=run_record(root,run);source=bundle(root,folder,record['data']);cfg=view['robot_configuration']
    return export_robot(source['templates'][world],cfg['body_names'],cfg['backend'],cfg['sample_dimensions_m'])


def trajectory(root,run,phase,world):
    view=state(root,run,phase,world)
    if not view['replay_available']or not(view.get('assessment')or{}).get('bound_to_inputs'):raise ValueError('Completed independently bound native evidence required for pose replay')
    folder=Path(root)/'reports'/run/phase;physical=folder/'session/physical';path=physical/'trajectory.jsonl'
    if path.stat().st_size>32*1024*1024:raise ValueError('Trajectory exceeds interactive replay budget')
    raw=path.read_bytes();frames=[json.loads(line)for line in raw.splitlines()if line]
    from .room_pose_records import progress_robot_samples
    rows=progress_robot_samples(frames,world,len(view['robot_configuration']['body_names']))
    if any(b['step']<a['step']for a,b in zip(rows,rows[1:])):raise ValueError('Recorded native samples are unordered')
    return dict(world=world,frames=rows,source=str(path.relative_to(Path(root))),source_sha256=hashlib.sha256(raw).hexdigest(),
        scope='Exact recorded poses. No interpolated movement. Native pose, device boundary and camera steps remain separate.')


def inspect_job(root,physical,world,job):
    root=Path(root).resolve();physical=owned(physical,root/'reports');body=snapshot(physical/'qualification.json',optional=True)or snapshot(physical/'live.json')
    episodes=body['data'].get('completed_episodes',[])+body['data'].get('worlds',[])
    episode=next((e for e in episodes if e.get('id')==world and any(r.get('job_id')==job and r.get('outcome')=='assay'for r in e.get('events',[]))),None)
    if episode is None:raise ValueError('Known completed instrument job in the selected laboratory required')
    event=next(e for e in episode['events']if e.get('outcome')=='assay'and e['job_id']==job);result=event['result'];trace_path=owned(result['trace_artifact'],physical)
    trace=snapshot(trace_path,limit=64*1024*1024)
    if trace['sha256']!=result['trace_sha256']:raise ValueError('Instrument trace digest changed')
    captures=[c for c in episode.get('spatial_camera_records',[])if c['job_id']==job];states=[]
    for cap in sorted(captures,key=lambda c:c['frame']):
        source=owned(physical/cap['state_path'],physical);image=owned(physical/cap['path'],physical);state=snapshot(source)
        if state['sha256']!=cap['state_sha256']or sha256_file(image)!=cap['image_sha256']:raise ValueError('Native instrument readback/image digest changed')
        value=state['data'];frame=trace['data']['frames'][cap['frame']]
        if value['world']!=world or value['job_id']!=job or value['frame']!=cap['frame']:raise ValueError('Instrument readback belongs to another job/world')
        if value.get('image_sha256')!=cap['image_sha256']:raise ValueError('Native state and camera capture differ')
        states.append(dict(frame=cap['frame'],step=value['step'],provider_time_s=value['provider_time_s'],points_m=value['mesh_points_m'],crosshead_pose_m=value['crosshead_pose_m'],
            force_N=frame['upper_reaction_N'][2],height_m=frame['height_m'],energy_J=frame['energy_J'],image=str(image.relative_to(root)),image_sha256=cap['image_sha256'],state_source=str(source.relative_to(root))))
    closed=[e for e in episode['events']if e.get('outcome')=='compression_guard_closed'and e['step']<event['step']]
    if not states or not closed:raise ValueError('Native instrument snapshots and guard evidence required')
    return dict(world=world,job=job,triangles=trace['data']['surface_triangles'],frames=states,guard_closed_z_m=closed[-1]['guard_z_m'],trace=str(trace_path.relative_to(root)),trace_sha256=trace['sha256'],
        scope='Actual applied native mesh/actuator readbacks and matching PNGs. Discrete snapshots only; synthetic elasticity, not empirical material validation.')


def instrument(root,run,phase,world,job):
    view=state(root,run,phase,world)
    if not any(j['id']==job for j in view['jobs']):raise ValueError('Known own-world completed job required')
    return inspect_job(root,Path(root)/'reports'/run/phase/'session/physical',world,job)

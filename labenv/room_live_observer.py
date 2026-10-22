"""Read-only live room inspection: frozen geometry plus actual native records.

OS process identity, pose age, event timestamp and native camera timestamp are
separate evidence. Neither a live owner nor a preview qualifies the experiment.
The observer never changes agent observations, actions or evaluator results.
"""
import base64
import hashlib
import json
from pathlib import Path
import re
import time

from .room_pose_records import owned,progress_robot_samples
from .native_runtime_observer import room_runtime
from .observer_digest_cache import sha256_file
from .room_procedure_evidence import evidence_input

CONFIG_FIELDS=('num_envs','robot_bodies','backend_config','specimen_dynamics',
               'environment_origins_m','room','control_session_id','source_sha256')


def _read(path):return json.loads(Path(path).read_text())


def _snapshot(path):
    for _ in range(3):
        before=path.stat();raw=path.read_bytes();after=path.stat()
        fields=lambda s:(s.st_dev,s.st_ino,s.st_size,s.st_mtime_ns,s.st_ctime_ns)
        if fields(before)==fields(after):return json.loads(raw),hashlib.sha256(raw).hexdigest(),after
    raise ValueError('Native snapshot changed during observation; retry the same owner')


def export_live(root,physical,output):
    from .room_observer import export_scene,export_robot,write_json
    root=Path(root).resolve();physical=owned(physical,root/'reports');output=owned(output,root/'reports')
    if physical.name!='physical' or physical.parent.name!='session':raise ValueError('Owned native room session required')
    data=_read(physical/'scene.json');owner=_read(physical.parent/'session.json')
    if data.get('process_provider')!='spatial' or not data.get('room') or data.get('control_session_id')!=owner.get('session_id'):
        raise ValueError('Matching native spatial room configuration required')
    bound={}
    def bind(path,expected=None):
        path=owned(path,root/'reports');digest=sha256_file(path)
        if expected is not None and digest!=expected:raise ValueError('Changed frozen native evidence')
        bound[str(path.relative_to(root))]=digest
    bind(physical/'scene.json')
    for name,digest in owner['scene_input_sha256'].items():bind(owned(physical.parent/name,physical.parent),digest)
    for name,digest in data['source_sha256'].items():bind(owned(physical/name,physical),digest)
    if data.get('world_bundle'):
        from .room_worlds import load_bundle
        bundle=load_bundle(physical.parent/'frozen-worlds/worlds.json',data['num_envs']);networks=bundle['networks'];templates=bundle['templates']
    else:
        networks=[_read(physical.parent/'frozen-station-network.json')]*data['num_envs'];templates=[physical.parent/'frozen-template.usdc']*data['num_envs']
    output.mkdir(parents=True,exist_ok=False);files={};worlds=[];scenes={};robots={}
    for source in (Path(__file__),root/'scripts/export_live_room.py',root/'labenv/room_pose_records.py',root/'labenv/room_observer.py',root/'labenv/room_procedure_evidence.py'):
        name='source-'+source.name;(output/name).write_bytes(source.read_bytes());files[name]=sha256_file(output/name)
    def asset(name,value):
        write_json(output/name,value);files[name]=sha256_file(output/name);return name
    from .room_procedure_evidence import export_procedure
    procedure,procedure_bindings=export_procedure(root,physical)
    bound.update(procedure_bindings)
    procedure_name=asset('procedure.json',procedure)if procedure is not None else None
    config={k:data[k] for k in CONFIG_FIELDS};config_name=asset('runtime-configuration.json',config)
    for i,(network,template) in enumerate(zip(networks,templates)):
        digest=sha256_file(template);bind(template)
        if digest not in scenes:scenes[digest]=asset(f'scene-{len(scenes)}.json',export_scene(template))
        if digest not in robots:robots[digest]=asset(f'robot-{len(robots)}.json',export_robot(template,data['robot_bodies'],data['backend_config'],data['specimen_dynamics']['dimensions_m']))
        worlds.append(dict(world=i,scene=scenes[digest],robot=robots[digest],network=network,template=str(template.relative_to(root)),template_sha256=digest))
    manifest=dict(schema_version='native-live-room-observer-1',scope=__doc__,physical_run=str(physical.relative_to(root)),
        num_worlds=data['num_envs'],worlds=worlds,files_sha256=files,input_sha256=bound,runtime_configuration=config_name,procedure_evidence=procedure_name,
        source_sha256={str(p.relative_to(root)):sha256_file(p)for p in(Path(__file__),root/'labenv/room_procedure_evidence.py')},
        limits=['Read-only human observer; no robot or device commands',
          'Robot/sample meshes use actual last recorded native poses; no interpolated motion',
          'Other room/instrument geometry remains authored; native camera is separate evidence',
          'Pose, event and camera steps are reported separately; they are not asserted simultaneous',
          'Live process identity is checked independently of progress files; no workflow or scientific qualification inferred',
          'Reference odometry/IK controllers; no autonomous model success or empirical material fidelity claim'])
    write_json(output/'manifest.json',manifest);return manifest


def state(root,bundle,world=0):
    root=Path(root).resolve()
    if not isinstance(bundle,str) or not re.fullmatch(r'[a-z0-9][a-z0-9-]{0,100}',bundle):raise ValueError('Bounded live room bundle id required')
    folder=owned(root/'reports'/bundle,root/'reports');manifest=_read(owned(folder/'manifest.json',folder))
    if manifest.get('schema_version')!='native-live-room-observer-1':raise ValueError('Explicit live room manifest required')
    if type(world)is not int or not 0<=world<manifest['num_worlds']:raise ValueError('Known native laboratory required')
    for name,digest in manifest['files_sha256'].items():
        if sha256_file(owned(folder/name,folder))!=digest:raise ValueError('Changed live observer assets')
    for name,digest in manifest['input_sha256'].items():
        if sha256_file(evidence_input(root,name))!=digest:raise ValueError('Changed frozen native scene/source evidence')
    physical=owned(root/manifest['physical_run'],root/'reports');config=_read(owned(folder/manifest['runtime_configuration'],folder))
    runtime=room_runtime(root,physical)
    report=_read(owned(physical/'live.json',physical))
    if not runtime['both_processes_verified'] and (physical/'qualification.json').is_file():report=_read(owned(physical/'qualification.json',physical))
    if {k:report.get(k) for k in CONFIG_FIELDS}!=config:raise ValueError('Runtime configuration differs from frozen live scene')
    progress_path=owned(physical/'progress.json',physical);progress,progress_digest,progress_stat=_snapshot(progress_path)
    samples=progress_robot_samples([progress],world,len(config['robot_bodies']))
    if len(samples)!=1:raise ValueError('Actual native articulation channel required')
    own=next(w for w in progress['worlds'] if w['id']==world)
    current=next((w for w in report.get('worlds',[]) if w['id']==world and w.get('epoch')==own.get('epoch')),None)
    ended=next((w for w in report.get('completed_episodes',[]) if w['id']==world and w.get('epoch')==own.get('epoch')),None)
    evidence=ended or current or {}
    from .room_instrument_observer import catalog as instrument_catalog
    instrument_jobs=instrument_catalog(report,evidence,world,own.get('epoch'))
    procedure=None;procedure_execution=None
    if manifest.get('procedure_evidence')is not None:
        from .room_procedure_evidence import client_boundaries
        if manifest['procedure_evidence']not in manifest['files_sha256']:raise ValueError('Procedure asset has no bound digest')
        procedure=_read(owned(folder/manifest['procedure_evidence'],folder))
        client_path=owned(physical.parent/f'client-world-{world}.json',physical.parent)
        if client_path.is_file():
            client,client_digest,_=_snapshot(client_path)
            procedure_execution=client_boundaries(client,procedure,world,own.get('epoch'))
            procedure_execution['client_snapshot_sha256']=client_digest
    now=time.time();age=max(0.,now-progress_stat.st_mtime)
    result=dict(schema_version='native-live-room-state-1',world=world,steps=progress['steps'],epoch=own.get('epoch'),
        status='verified_owner_with_recent_pose' if runtime['both_processes_verified'] and age<10 else 'verified_owner_pose_delayed' if runtime['both_processes_verified'] else 'no_verified_live_owner',
        runtime=runtime,pose_age_s=age,observed_unix_s=now,progress_sha256=progress_digest,
        pose=samples[0],base_m=own['base_m'],tcp_m=own['tcp_m'],sample_m=own['sample_m'],
        event_evidence_step=report.get('steps'),events=evidence.get('events',[]),episode_status=own.get('episode_status'),execution_status=report.get('status'),execution_error=report.get('error'),
        terminal_evaluation=(ended or {}).get('terminal_evaluation'),workflow_qualification_inferred=False,native_image=None,
        procedure=procedure,procedure_execution=procedure_execution,instrument_catalog=instrument_jobs,scope=__doc__)
    # The PNG is replaced before metadata is written. Refuse a newer image with
    # old or changing metadata, instead of claiming an unverified camera step.
    image=owned(physical/f'world-{world}/live-frame.png',physical);metadata=owned(image.with_name('frame.json'),physical)
    if image.is_file() and metadata.is_file():
        try:
            before=metadata.read_bytes();m1=metadata.stat();s1=image.stat();raw=image.read_bytes();s2=image.stat();after=metadata.read_bytes();m2=metadata.stat()
            stable=before==after and (m1.st_ino,m1.st_mtime_ns,m1.st_size)==(m2.st_ino,m2.st_mtime_ns,m2.st_size) and (s1.st_ino,s1.st_mtime_ns,s1.st_size)==(s2.st_ino,s2.st_mtime_ns,s2.st_size) and s2.st_mtime_ns<=m2.st_mtime_ns
            camera=json.loads(before)
            if stable and raw.startswith(b'\x89PNG\r\n\x1a\n') and type(camera.get('step'))is int and camera['step']>=0:
                result['native_image']=dict(step=camera['step'],age_s=max(0.,now-s2.st_mtime),sha256=hashlib.sha256(raw).hexdigest(),png_base64=base64.b64encode(raw).decode(),scope='Actual native camera; camera timestamp is separate from displayed pose/event steps.')
        except (OSError,ValueError,KeyError):pass
    return result

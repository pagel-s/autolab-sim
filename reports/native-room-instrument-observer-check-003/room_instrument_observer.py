"""Inspect actual recorded native compression states while a room keeps running.

Read-only human channel. Captured USD mesh/actuator readbacks are checked against
their solver trace and original camera bytes. No geometry is interpolated and no
workflow, scientific conclusion or empirical material fidelity is qualified.
"""
import hashlib
import json
import math
from pathlib import Path
import re

from .room_pose_records import owned
from .observer_digest_cache import sha256_file

CAPTURE_FRAMES=[0,21,27,32,48,60]


def catalog(report,evidence,world,epoch):
    if type(world)is not int or type(epoch)is not int or min(world,epoch)<0:raise ValueError('Explicit own-world epoch required')
    groups={};events=evidence.get('events',[])
    for capture in evidence.get('spatial_camera_records',[]):
        job=capture['job_id']
        if capture['world']!=world or not re.fullmatch(fr'world-{world}-epoch-{epoch}-job-[1-9][0-9]{{0,3}}',job):
            raise ValueError('Cross-world or stale-epoch instrument capture')
        groups.setdefault(job,[]).append(capture)
    entries=[]
    for job,captures in groups.items():
        frames=sorted(c['frame']for c in captures)
        if len(frames)!=len(set(frames))or any(type(f)is not int or f not in CAPTURE_FRAMES for f in frames):raise ValueError('Distinct supported native capture frames required')
        batches=[(i,b['job_ids'].index(job))for i,b in enumerate(report.get('instrument_batches',[]))if job in b['job_ids']]
        submitted=[e for e in events if e.get('outcome')=='assay_submitted'and e.get('job_id')==job]
        started=[e for e in events if e.get('outcome')=='spatial_process_started'and e.get('job_id')==job]
        if len(batches)!=1 or len(submitted)!=1 or len(started)!=1:raise ValueError('Native job submission, batch and application identities required')
        outcomes=[e for e in events if e.get('job_id')==job and e.get('outcome')in('assay','spatial_result_refused')]
        outcome=outcomes[-1]if outcomes else None
        closed=[e for e in events if e.get('outcome')=='compression_guard_closed'and e['step']<=submitted[0]['step']]
        if not closed:raise ValueError('Applied instrument capture requires recorded closed guard')
        entries.append(dict(job_id=job,world=world,epoch=epoch,frames=frames,ready=frames==CAPTURE_FRAMES,
            captures=captures,batch_index=batches[0][0],batch_slot=batches[0][1],
            submission=submitted[0],started=started[0],guard_closed=closed[-1],
            operation_status='completed_acquisition'if outcome and outcome['outcome']=='assay'else'refused'if outcome else'not_finalized',
            operation_reason=outcome.get('reason')if outcome else None,
            reported_result=outcome.get('result')if outcome else None,
            scientific_success_inferred=False))
    return sorted(entries,key=lambda e:max(c['step']for c in e['captures']))


def project_capture(state,capture,frame,*,world,job_id,station,config,crosshead_xy):
    if (state['world']!=world or state['job_id']!=job_id or state['frame']!=capture['frame']
            or state['step']!=capture['step']or state['provider_time_s']!=capture['provider_time_s']
            or state['provider_time_s']!=frame['time_s']or state['image_sha256']!=capture['image_sha256']):
        raise ValueError('Native capture identity or timestamp differs from solver frame')
    if state['mesh_visibility']!='inherited'or state['proxy_visibility']!='invisible':raise ValueError('Actual visible mesh/readback state required')
    actual=state['mesh_points_m'];points=frame['positions_m'];center=station['sample_position_m']
    if len(actual)!=len(points)or not actual:raise ValueError('Actual native mesh node count differs from solver')
    for a,p in zip(actual,points):
        if len(a)!=3 or len(p)!=3:raise ValueError('Native and solver 3D points required')
        expected=[center[0]+p[0],center[1]+p[1],config['lower_surface_z_m']+p[2]]
        if any(type(v)not in(int,float)or not math.isfinite(v)for v in a+expected)or max(abs(x-y)for x,y in zip(a,expected))>1e-6:
            raise ValueError('Native applied mesh differs from the actual solver frame')
    pose=state['crosshead_pose_m'];expected=[*crosshead_xy,config['lower_surface_z_m']+frame['upper_platen_center_m'][2]-config['upper_offset_z_m']]
    if len(pose)!=3 or any(not math.isfinite(v)for v in pose)or max(abs(x-y)for x,y in zip(pose,expected))>1e-6:
        raise ValueError('Native actuator readback differs from solver platen')
    force=frame['upper_reaction_N'][2];height=frame['height_m'];energy=frame['energy_J']
    if any(type(v)not in(int,float)or not math.isfinite(v)for v in(force,height,energy)):raise ValueError('Finite native instrument readings required')
    return dict(frame=capture['frame'],step=state['step'],provider_time_s=state['provider_time_s'],
        points_m=actual,crosshead_pose_m=pose,force_N=force,height_m=height,energy_J=energy,
        image_sha256=capture['image_sha256'])


def build_inspection(root,physical,entry,network):
    root=Path(root).resolve();physical=owned(physical,root/'reports');bindings={}
    if entry['ready']is not True:raise ValueError('Complete six-frame native capture set is not yet available')
    def bind(path,expected=None):
        path=owned(path,physical);digest=sha256_file(path)
        if expected is not None and digest!=expected:raise ValueError('Native instrument evidence hash changed')
        bindings[str(path.relative_to(root))]=digest;return path
    def read(path,expected=None):return json.loads(bind(path,expected).read_text())
    from .room_worlds import load_bundle
    from pxr import Usd,UsdGeom
    worlds=physical.parent/'frozen-worlds/worlds.json'
    if worlds.is_file():
        bundle=load_bundle(worlds)
        if bundle['networks'][entry['world']]!=network:raise ValueError('Instrument network differs from native frozen world')
        template=bundle['templates'][entry['world']]
    else:template=physical.parent/'frozen-template.usdc'
    template=owned(template,physical.parent);bindings[str(template.relative_to(root))]=sha256_file(template)
    stage=Usd.Stage.Open(str(template));prim=stage.GetPrimAtPath('/World/'+network['spatial_instrument']['crosshead_prim'])
    if not prim.IsValid():raise ValueError('Native authored crosshead body required')
    origin=UsdGeom.XformCache().GetLocalToWorldTransform(prim).ExtractTranslation();crosshead_xy=[float(origin[0]),float(origin[1])]
    folder=physical/'spatial-batches'/f'batch-{entry["batch_index"]:03d}';batch=read(folder/'batch.json');slot=entry['batch_slot']
    if batch['status']!='passed'or batch['inputs'][slot]!=entry['submission']['parameters']:raise ValueError('Actual batch input differs from native job submission')
    for name,digest in batch['source_sha256'].items():bind(physical/name,digest)
    result=batch['results'][slot]
    if result['trace_sha256']!=entry['started']['trace_sha256']or result['specimen_id']!=entry['submission']['parameters']['specimen_id']:
        raise ValueError('Actual job result differs from native application')
    if entry['reported_result']is not None and result!=entry['reported_result']:raise ValueError('Published assay result differs from its batch')
    trace_path=owned(result['trace_artifact'],folder);trace=read(trace_path,result['trace_sha256'])
    if trace['specimen_id']!=result['specimen_id']:raise ValueError('Solver trace belongs to another specimen')
    config=network['spatial_instrument'];station=next(s for s in network['stations']if s['id']==config['station']);snapshots=[]
    for capture in sorted(entry['captures'],key=lambda c:c['frame']):
        state=read(physical/capture['state_path'],capture['state_sha256'])
        snapshot=project_capture(state,capture,trace['frames'][capture['frame']],world=entry['world'],job_id=entry['job_id'],station=station,config=config,crosshead_xy=crosshead_xy)
        image=bind(physical/capture['path'],capture['image_sha256'])
        with image.open('rb')as stream:
            if stream.read(8)!=b'\x89PNG\r\n\x1a\n':raise ValueError('Original native camera PNG required')
        snapshot['image']='/'+str(image.relative_to(root));snapshots.append(snapshot)
    nodes=len(snapshots[0]['points_m']);triangles=trace['surface_triangles']
    if not triangles or any(len(t)!=3 or any(type(v)is not int or not 0<=v<nodes for v in t)for t in triangles):raise ValueError('Actual solver surface topology required')
    return dict(schema_version='recorded-native-instrument-1',scope=__doc__,world=entry['world'],epoch=entry['epoch'],
        job_id=entry['job_id'],provider=result['provider'],specimen_id=result['specimen_id'],
        operation_status=entry['operation_status'],operation_reason=entry['operation_reason'],
        within_declared_domain=result['within_declared_domain'],scientific_success_inferred=False,
        interpolation=False,robot_poses_included=False,triangles=triangles,snapshots=snapshots,
        guard_closed_z_m=entry['guard_closed']['guard_z_m'],trace='/'+str(trace_path.relative_to(root)),trace_sha256=result['trace_sha256'],
        crosshead_reference_xy_m=crosshead_xy,material_validity=result['validity'],input_sha256=bindings)


def inspection(root,bundle,world,job_id):
    from .room_live_observer import state
    from .room_worlds import load_bundle
    root=Path(root).resolve();current=state(root,bundle,world)
    entries=[e for e in current['instrument_catalog']if e['job_id']==job_id]
    if len(entries)!=1:raise ValueError('Known current-world instrument job required')
    manifest=json.loads((root/'reports'/bundle/'manifest.json').read_text());physical=owned(root/manifest['physical_run'],root/'reports')
    worlds=physical.parent/'frozen-worlds/worlds.json'
    network=load_bundle(worlds,manifest['num_worlds'])['networks'][world]if worlds.is_file()else json.loads((physical.parent/'frozen-station-network.json').read_text())
    if manifest['worlds'][world]['network']!=network:raise ValueError('Observer layout differs from native frozen job configuration')
    return build_inspection(root,physical,entries[0],network)

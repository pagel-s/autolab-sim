"""Viewer compatibility for remote models, running episodes and non-science tasks.

Kept separate from the frozen experiment runtime. The viewer-only handler
normalizes report metadata; it never changes reports, agent inputs or scores.
"""
import json
import hashlib
from pathlib import Path
from urllib.parse import unquote,urlparse,parse_qs
from .research_viewer import ROOT,handler_for as legacy_handler_for
from .observer_digest_cache import sha256_file

def catalog(root=ROOT):
    paths=[root/'reports/contact-agent/results.json',root/'reports/contact-agent-live/results.json',
           *sorted((root/'reports/runs').glob('*/results.json')),
           *sorted((root/'reports/planning').glob('**/results.json')),
           *sorted((root/'reports/launches').glob('*/planning/**/results.json'))]
    runs=[]
    for path in paths:
        if not path.exists():continue
        try:data=json.loads(path.read_text())
        except (OSError,json.JSONDecodeError):continue
        rows=data.get('episodes',[]);scores=[e.get('score') or {} for e in rows]
        runs.append(dict(id=str(path.relative_to(root)),status=data.get('status','unknown'),name=path.parent.name,episodes=len(rows),
          valid=sum(bool(s.get('scientifically_valid')) for s in scores),scientific_scored=any(s.get('scientifically_valid') is not None for s in scores),
          operational=sum(bool(s.get('operational_success')) for s in scores),operational_scored=any(s.get('operational_success') is not None for s in scores),
          mode=data.get('spec',{}).get('final_execution','measured_contact_replay' if path.parent.name=='contact-agent' else 'unspecified'),
          split=data.get('spec',{}).get('split','exploratory'),model=data.get('remote_model') or Path(data.get('model_path') or '').parent.parent.name or 'reference / unspecified'))
    runs.sort(key=lambda r:(root/r['id']).stat().st_mtime)
    image_manifest=root/'reports/contact-vision/public/observations.json'
    return dict(runs=runs,images=json.loads(image_manifest.read_text()) if image_manifest.exists() else [])

def handler_for(console,supervisor=None):
    class CatalogHandler(legacy_handler_for(console)):
        def do_GET(self):
            spatial_files={'/spatial.html':('spatial.html','text/html'),'/spatial.js':('spatial.js','text/javascript'),
                '/spatial.css':('spatial.css','text/css'),'/spatial-three.js':('vendor/three-r128.min.js','text/javascript'),
                '/room.html':('room.html','text/html'),'/room.js':('room.js','text/javascript'),'/room.css':('room.css','text/css'),'/room-evidence.js':('room-evidence.js','text/javascript')}
            spatial_path=unquote(urlparse(self.path).path)
            if spatial_path in spatial_files:
                if not self.allowed_host():return self.reply({'error':'Local host required'},403)
                filename,mime=spatial_files[spatial_path]
                return self.reply((ROOT/'viewer'/filename).read_bytes(),content_type=mime+'; charset=utf-8')
            if spatial_path=='/api/room-live':
                if not self.allowed_host():return self.reply({'error':'Local host required'},403)
                from .room_live_observer import state
                query=parse_qs(urlparse(self.path).query)
                try:return self.reply(state(ROOT,query.get('bundle',[''])[0],int(query.get('world',['0'])[0])))
                except (OSError,ValueError,KeyError) as exc:return self.reply(dict(error=str(exc)),400)
            if spatial_path=='/api/room-instrument':
                if not self.allowed_host():return self.reply({'error':'Local host required'},403)
                from .room_instrument_observer import inspection
                query=parse_qs(urlparse(self.path).query)
                try:return self.reply(inspection(ROOT,query.get('bundle',[''])[0],int(query.get('world',['0'])[0]),query.get('job',[''])[0]))
                except (OSError,ValueError,KeyError,TypeError,IndexError,StopIteration)as exc:return self.reply(dict(error=str(exc)),400)
            if unquote(urlparse(self.path).path)=='/api/native/jobs':
                if not self.allowed_host():return self.reply({'error':'Local host required'},403)
                return self.reply(supervisor.snapshot() if supervisor else dict(enabled=False,jobs=[]))
            if unquote(urlparse(self.path).path)=='/native-operator.js':
                if not self.allowed_host():return self.reply({'error':'Local host required'},403)
                return self.reply((ROOT/'viewer/native-operator.js').read_bytes(),content_type='text/javascript; charset=utf-8')
            if unquote(urlparse(self.path).path)=='/native-labs.js':
                if not self.allowed_host():return self.reply({'error':'Local host required'},403)
                return self.reply((ROOT/'viewer/native-labs.js').read_bytes(),content_type='text/javascript; charset=utf-8')
            if unquote(urlparse(self.path).path)=='/native-labs.css':
                if not self.allowed_host():return self.reply({'error':'Local host required'},403)
                return self.reply((ROOT/'viewer/native-labs.css').read_bytes(),content_type='text/css; charset=utf-8')
            if unquote(urlparse(self.path).path)=='/native-trajectory.js':
                if not self.allowed_host():return self.reply({'error':'Local host required'},403)
                return self.reply((ROOT/'viewer/native-trajectory.js').read_bytes(),content_type='text/javascript; charset=utf-8')
            if unquote(urlparse(self.path).path)=='/api/native/trajectory':
                if not self.allowed_host():return self.reply({'error':'Local host required'},403)
                try:return self.reply(native_trajectory(ROOT,parse_qs(urlparse(self.path).query).get('run',[''])[0]))
                except (OSError,ValueError) as exc:return self.reply(dict(error=str(exc)),400)
            if unquote(urlparse(self.path).path)=='/api/native-labs':
                if not self.allowed_host():return self.reply({'error':'Local host required'},403)
                return self.reply(native_lab_catalog())
            if unquote(urlparse(self.path).path)=='/api/materials-search':
                if not self.allowed_host():return self.reply({'error':'Local host required'},403)
                from .materials_observer import materials_catalog
                return self.reply(materials_catalog(ROOT))
            if unquote(urlparse(self.path).path)=='/materials-search.js':
                if not self.allowed_host():return self.reply({'error':'Local host required'},403)
                return self.reply((ROOT/'viewer/materials-search.js').read_bytes(),content_type='text/javascript; charset=utf-8')
            if unquote(urlparse(self.path).path)=='/api/biology-repeats':
                if not self.allowed_host():return self.reply({'error':'Local host required'},403)
                return self.reply(biology_repeat_catalog())
            if unquote(urlparse(self.path).path)=='/api/facilities':
                if not self.allowed_host():return self.reply({'error':'Local host required'},403)
                return self.reply(facility_catalog())
            if unquote(urlparse(self.path).path)=='/api/catalog':
                if not self.allowed_host():return self.reply({'error':'Local host required'},403)
                return self.reply(catalog())
            return super().do_GET()
        def do_POST(self):
            path=unquote(urlparse(self.path).path)
            if not path.startswith('/api/native/jobs/'):return super().do_POST()
            origin=self.headers.get('Origin')
            if not self.allowed_host() or (origin and origin!='http://'+self.headers['Host']):
                return self.reply({'error':'Local same-origin operator requests only'},403)
            if supervisor is None:return self.reply({'error':'Operator mode is disabled'},403)
            if self.headers.get('Content-Type','').split(';')[0].strip()!='application/json':
                return self.reply({'error':'JSON content type required'},400)
            try:
                length=int(self.headers.get('Content-Length','0'))
                if not 0<length<=4096:raise ValueError('Operator request must be 1..4096 bytes')
                body=json.loads(self.rfile.read(length))
                if path=='/api/native/jobs/start':return self.reply(supervisor.launch(body),201)
                if path=='/api/native/jobs/stop' and isinstance(body,dict) and set(body)=={'id'}:
                    return self.reply(supervisor.stop(body['id']))
                raise ValueError('Unknown operator action or fields')
            except (ValueError,TypeError,RecursionError) as exc:return self.reply({'error':str(exc)},400)
            except OSError as exc:return self.reply({'error':str(exc)},503)
    return CatalogHandler


def facility_catalog(root=ROOT):
    """Unfinalized means no final report; it is not a claim a process is alive."""
    runs=[]
    configs=list((root/'reports').glob('*/station-network.json'))+list((root/'reports').glob('*/world-*/station-network.json'))
    for config in configs:
        base=config.parent
        if base.name.startswith('native-labs-'):continue
        def read(name):
            try:return json.loads((base/name).read_text())
            except (OSError,json.JSONDecodeError):return None
        network=read('station-network.json')
        if not network:continue
        interrupted=read('interruption.json')
        report=read('qualification.json');live=read('scheduler-live.json');audit=read('handoff-audit.json')
        frame=base/'live-frame.png'
        runs.append(dict(id=str(base.relative_to(root)),name=(base.parent.name+'/'+base.name if base.name.startswith('world-') else base.name),status=report.get('status','unfinalized') if report else ('interrupted' if interrupted else 'unfinalized'),
            frame_updated_s=frame.stat().st_mtime if frame.exists() else None,
            scheduler=live,control_service=read('control-service.json'),progress=read('progress.json'),audit=audit,
            final_sample_station=report.get('final_sample_station') if report else None,
            scheduler_success=report.get('facility_scheduler',{}).get('success') if report else None,
            handoffs=report.get('station_handoffs',[]) if report else [],
            science=report.get('scientific_process') if report else None,
            navigation_contact=dict(peak_N=report.get('peak_obstacle_contact_N'),threshold_N=report.get('configuration',{}).get('unintended_contact_threshold_N'),collision=report.get('collision'),scope='Navigation obstacle contacts only; other hazards are not assessed') if report else None,
            diagnostic_audit=read('diagnostic-audit.json'),visual_diagnostics=read('visual-diagnostic-trace.json'),
            diagnostic_frames=[p.name for p in sorted(base.glob('diagnostic-camera-*.png'))],
            route_planning=network.get('route_planning',[]),
            replay_available=bool(report and (base/'execution.mp4').exists())))
    runs.sort(key=lambda r:(root/r['id']/'station-network.json').stat().st_mtime)
    return dict(runs=runs)


def native_lab_catalog(root=ROOT):
    """Read-only native-world evidence. A progress file does not prove liveness."""
    from .native_runtime_observer import room_runtime
    runs=[]
    bases=list((root/'reports').glob('native-labs-*'))+list((root/'reports').glob('native-rehearsal-*/*'))+list((root/'reports').glob('native-autonomous-*/*'))+list((root/'reports').glob('native-live-*/physical'))+list((root/'reports').glob('native-session-*/session/physical'))+list((root/'reports').glob('native-plan-campaign-*/*/session/physical'))+list((root/'reports').glob('native-specimens-*/session/physical'))+list((root/'reports').glob('native-placement-*/session/physical'))+list((root/'reports').glob('native-room-*/session/physical'))+list((root/'reports').glob('native-materials-campaign-*/batches/batch-*/session/physical'))
    bases+=list((root/'reports').glob('native-room-plan-campaign-*/*/session/physical'))
    for base in sorted(bases):
        def read(name):
            try:return json.loads((base/name).read_text())
            except (OSError,ValueError):return None
        final=read('qualification.json')
        data=final or read('live.json') or read('scene.json')
        if not data or data.get('requested_stage') not in ('scene','drive','balance','pickup','archive','workflow'):continue
        progress=read('progress.json')
        frames=[]
        for frame in sorted(base.glob('world-*/live-frame.png')):
            frames.append(dict(world=int(frame.parent.name.split('-')[-1]),
                               path=str(frame.relative_to(root)),updated_s=frame.stat().st_mtime))
        plan_session=base.parent.name=='session' and base.parent.parent.parent.name.startswith(('native-plan-campaign-','native-room-plan-campaign-'))
        material_session=base.parent.name=='session' and base.parent.parent.parent.name=='batches' and base.parent.parent.parent.parent.name.startswith('native-materials-campaign-')
        campaign_folder=base.parent.parent.parent if plan_session else base.parent
        campaign=None
        if base.parent.name.startswith(('native-rehearsal-','native-autonomous-')):
            try:campaign=json.loads((base.parent/'campaign.json').read_text())
            except (OSError,ValueError):pass
        if plan_session:
            try:campaign=json.loads((campaign_folder/'campaign.json').read_text())
            except (OSError,ValueError):pass
        independent=None
        for audit_name in ('native-audit.json','operator-audit.json','experiment-audit.json','recovery-audit.json'):
            audit=read(audit_name)
            if not audit:continue
            bound=bool(final) and audit.get('qualification_sha256')==sha256_file(base/'qualification.json')
            executed=data.get('source_sha256',{})
            intact=bool(executed) and all((base/name).is_file() and sha256_file(base/name)==sha for name,sha in executed.items())
            independent=dict(status=audit.get('status'),artifact=str((base/audit_name).relative_to(root)),
                bound_to_qualification=bound and intact,executed_source_snapshots_intact=intact,
                scope='Recorded independent assessment bound to these qualification bytes and executed sources; not a general safety certification')
            break
        campaign_audit=None
        session_run=plan_session or material_session or base.parent.name=='session' and base.parent.parent.name.startswith(('native-session-','native-specimens-','native-placement-','native-room-'))
        owner=base.parent.parent if session_run else base.parent
        audit_name=('campaign-audit.json' if (base.parent/'campaign-audit.json').exists() else 'transfer-audit.json') if base.name=='final-execution' else 'control-audit.json' if base.name=='physical' else None
        if audit_name:
            try:
                assessed=json.loads((base.parent/audit_name).read_text());inputs=assessed.get('input_sha256',{})
                bound=bool(inputs) and all((base.parent/name).resolve().is_relative_to(base.parent.resolve()) and sha256_file(base.parent/name)==sha for name,sha in inputs.items())
                campaign_audit=dict(status=assessed.get('status'),bound_to_inputs=bound,checks=len(assessed.get('checks',[])),
                    artifact=str((base.parent/audit_name).relative_to(root)))
            except (OSError,ValueError,TypeError):pass
        if session_run:
            try:
                try:owner_report=json.loads((owner/'qualification.json').read_text());owner_kind=owner_report.get('controller');owner_profile=owner_report.get('profile')
                except (OSError,ValueError):owner_kind=owner_profile=None
                session_audit_name='room-episode-audit.json' if owner_profile=='room_episodes' else 'room-plan-audit.json' if owner_profile in ('room_plan','room_worlds') else 'spatial-room-audit.json' if owner_profile=='spatial_room' else 'visual-audit.json' if owner_kind=='native_placement_visual' else 'session-audit.json'
                assessed=json.loads((owner/session_audit_name).read_text());inputs=assessed.get('input_sha256',{})
                bound=bool(inputs) and all((owner/name).resolve().is_relative_to(owner.resolve()) and sha256_file(owner/name)==sha for name,sha in inputs.items())
                if owner_profile in ('spatial_room','room_plan','room_worlds','room_episodes'):
                    audit_sources=assessed.get('audit_sources_sha256',{})
                    audit_dir='room-episode-auditor' if owner_profile=='room_episodes' else 'room-plan-auditor' if owner_profile in ('room_plan','room_worlds') else 'spatial-room-auditor'
                    bound=bound and bool(audit_sources) and all((owner/audit_dir/name).resolve().is_relative_to(owner.resolve()) and sha256_file(owner/audit_dir/name)==sha for name,sha in audit_sources.items())
                campaign_audit=dict(status=assessed.get('status'),bound_to_inputs=bound,checks=len(assessed.get('checks',[])),artifact=str((owner/session_audit_name).relative_to(root)))
            except (OSError,ValueError,TypeError):pass
        if plan_session and (campaign_folder/'campaign-audit.json').is_file():
            try:
                assessed=json.loads((campaign_folder/'campaign-audit.json').read_text());inputs=assessed.get('input_sha256',{})
                bound=bool(inputs) and all((campaign_folder/name).resolve().is_relative_to(campaign_folder.resolve()) and sha256_file(campaign_folder/name)==sha for name,sha in inputs.items())
                campaign_audit=dict(status=assessed.get('status'),bound_to_inputs=bound,checks=len(assessed.get('checks',[])),artifact=str((campaign_folder/'campaign-audit.json').relative_to(root)))
            except (OSError,ValueError,TypeError):pass
        worlds=data.get('worlds',[])
        for world in worlds:
            if data.get('range_sensor_sdk'):world['range_scan']=read(f'range-scan-world-{world.get("id")}.json')
            if data.get('world_networks') and type(world.get('id'))is int and 0<=world['id']<len(data['world_networks']):world['room_layout_id']=data['world_networks'][world['id']]['id']
            world['agent']=native_agent_summary(owner,world.get('id'),root,epoch=world.get('epoch') if session_run else None)
            if session_run:
                history=[]
                for episode in data.get('completed_episodes',[]):
                    if episode.get('id')!=world.get('id'):continue
                    terminal=episode.get('terminal_evaluation',{})
                    history.append(dict(epoch=episode.get('epoch'),status=terminal.get('status'),
                        operational_success=terminal.get('operational_success'),scientifically_valid=terminal.get('scientifically_valid'),
                        reward=terminal.get('reward'),reason=terminal.get('termination_reason'),commands=len(episode.get('requested_commands',[])),
                        artifact=str((base/f'episodes/world-{world["id"]}-epoch-{episode["epoch"]}.json').relative_to(root))))
                world['episode_history']=history
        nested=base.parent.name.startswith(('native-rehearsal-','native-autonomous-','native-live-'))
        decision_stage='after physical rehearsal' if campaign and campaign.get('rehearsal_requested') else 'initial planning'
        rationale=campaign.get('model_rationale') if campaign else None
        if campaign and not rationale:
            try:rationale=json.loads((base.parent/'initial-planning/planning.json').read_text())['decision']['rationale']
            except (OSError,ValueError,KeyError):pass
        scientific_plan=data.get('scientific_plan');planning_artifact=None
        if plan_session:
            planning_phase='revised-planning' if owner.name=='final-execution' and campaign and campaign.get('rehearsal_requested') else 'initial-planning'
            decision_stage='after physical rehearsal' if planning_phase=='revised-planning' else 'initial planning'
            try:
                planning_file=campaign_folder/planning_phase/'planning.json'
                rationale=json.loads(planning_file.read_text())['decision']['rationale'];planning_artifact=str(planning_file.relative_to(root))
            except (OSError,ValueError,KeyError):pass
            if campaign and campaign.get('profile')=='room_tool_campaign':
                try:
                    planning_file=campaign_folder/planning_phase/'author.json';authored=json.loads(planning_file.read_text())
                    rationale='\n'.join('Planning decision '+str(i+1)+': '+d['explanation']+' Selected '+json.dumps(d['selected'])
                        for i,d in enumerate(authored.get('decisions',[])) if d.get('status')=='selected')
                    planning_artifact=str(planning_file.relative_to(root))
                except (OSError,ValueError,KeyError,TypeError):pass
            try:scientific_plan=json.loads((owner/'plan.json').read_text())
            except (OSError,ValueError):pass
        runs.append(dict(id=str(base.relative_to(root)),name=base.parent.parent.parent.parent.name+'/'+owner.name if material_session else campaign_folder.name+'/'+owner.name if plan_session else owner.name+'/session' if session_run else base.parent.name+'/'+base.name if nested else base.name,
            status=data.get('status','unfinalized') if final else 'unfinalized',
            finalized=bool(final),requested_stage=data.get('requested_stage'),runtime=room_runtime(root,base),
            independent_audit=independent,
            campaign_audit=campaign_audit,
            workflow_qualified=data.get('workflow_qualified',False),num_envs=data.get('num_envs'),
            gpu_dynamics_enabled=data.get('gpu_dynamics_enabled'),steps=data.get('steps'),
            control=data.get('control'),error=data.get('error'),worlds=worlds,
            contact_monitoring=data.get('contact_monitoring'),peak_workstation_contact_N=data.get('peak_workstation_contact_N'),room=data.get('room'),
            room_layouts=[network['id'] for network in data.get('world_networks',[])],
            progress=progress,frames=frames,reset_isolation=data.get('reset_isolation'),
            operations_completed=data.get('operations_completed'),scientific_plan=scientific_plan,
            execution_mode=data.get('execution_mode'),requested_scientific_plans=data.get('requested_scientific_plans'),
            process_provider=data.get('process_provider'),specimen_ids=[row['id'] for row in data.get('specimens',{}).get('specimens',[])],
            model_rationale=rationale,model_decision_stage=decision_stage,
            model_planning_artifact=planning_artifact,
            rehearsal_requested=campaign.get('rehearsal_requested') if campaign else None,
            proposal_origin=('model authored' if campaign.get('initial_proposal_model_authored') else campaign.get('proposal_origin')) if campaign else None,
            session_summary=(dict(episodes=len(data.get('completed_episodes',[])),valid=sum(e.get('terminal_evaluation',{}).get('scientifically_valid') is True for e in data.get('completed_episodes',[])),
                invalid=sum(e.get('terminal_evaluation',{}).get('scientifically_valid') is False for e in data.get('completed_episodes',[])),unscored=sum(e.get('terminal_evaluation',{}).get('scientifically_valid') is None for e in data.get('completed_episodes',[])),
                resets=data.get('episode_resets',[]),protocol=data.get('control_protocol_version')) if session_run else None),
            environment_steps_per_second=data.get('environment_steps_per_second')))
    runs.sort(key=lambda r:(root/r['id']).stat().st_mtime)
    return dict(runs=runs)


def native_trajectory(root,run):
    """Human-only recorded poses; no interpolation or replay of camera pixels."""
    import math
    root=Path(root).resolve();base=(root/run).resolve()
    if not base.is_relative_to(root/'reports') or not any(p.startswith(('native-labs-','native-rehearsal-','native-autonomous-','native-live-','native-session-','native-plan-campaign-','native-specimens-','native-materials-campaign-','native-placement-','native-room-')) for p in base.relative_to(root/'reports').parts):
        raise ValueError('Expected a native run inside repository reports')
    file=(base/'trajectory.jsonl').resolve()
    if not file.is_relative_to(root/'reports'):raise ValueError('Trajectory cannot leave reports')
    raw=file.read_bytes()
    if len(raw)>12*1024*1024:raise ValueError('Trajectory exceeds interactive inspection budget')
    frames=[];dropped=0
    for line in raw.splitlines():
        try:
            row=json.loads(line);step=row['steps'];worlds=[]
            if type(step)is not int or step<0:raise ValueError('Invalid step')
            for world in row['worlds']:
                if type(world['id'])is not int:raise ValueError('Invalid world')
                clean={k:world[k] for k in ('id','base_m','sample_m','tcp_m','command','done')}
                if 'epoch' in world:
                    if type(world['epoch'])is not int or world['epoch']<0:raise ValueError('Invalid recorded epoch')
                    for key in ('epoch','episode_status','operations_completed'):
                        if key in world:clean[key]=world[key]
                for key in ('base_m','sample_m','tcp_m'):
                    if len(clean[key])!=3 or any(type(v)not in(int,float) or not math.isfinite(v) for v in clean[key]):raise ValueError('Invalid pose')
                worlds.append(clean)
            if frames and step<frames[-1]['steps']:raise ValueError('Unordered trajectory')
            boundary=row.get('boundary')
            if boundary is not None and (not isinstance(boundary,dict) or boundary.get('kind') not in ('episode_end','episode_reset') or type(boundary.get('world'))is not int or type(boundary.get('epoch'))is not int):raise ValueError('Invalid episode boundary')
            if frames and step==frames[-1]['steps'] and boundary is None and 'boundary' not in frames[-1]:frames.pop()
            frame=dict(steps=step,worlds=worlds)
            if boundary is not None:frame['boundary']=boundary
            frames.append(frame)
        except (ValueError,KeyError,TypeError):dropped+=1
    metadata={}
    for name in ('qualification.json','live.json'):
        try:metadata=json.loads((base/name).read_text());break
        except (OSError,ValueError):pass
    if metadata.get('control_protocol_version')==2:
        previous_step=-1;previous_epochs={}
        for frame in frames:
            for world in frame['worlds']:
                resets=[r for r in metadata.get('episode_resets',[]) if r.get('world')==world['id']]
                epoch=world.get('epoch',max([0]+[r['epoch'] for r in resets if r['step']<frame['steps']]))
                world['epoch']=epoch
                world['reset_before_sample']=(world['id'] in previous_epochs and previous_epochs[world['id']]!=epoch) or any(previous_step<=r['step']<frame['steps'] for r in resets)
                previous_epochs[world['id']]=epoch
                closed=next((e for e in metadata.get('completed_episodes',[]) if e.get('id')==world['id'] and e.get('epoch')==epoch),None)
                if world['done'] and closed:
                    world['operations_completed']=closed.get('operations_completed',False)
                    world['episode_status']=closed.get('terminal_evaluation',{}).get('status')
            previous_step=frame['steps']
    try:network=json.loads((base/'station-network.json').read_text())
    except (OSError,ValueError):network={}
    return dict(run=run,frames=frames,dropped_records=dropped,trajectory_sha256=hashlib.sha256(raw).hexdigest(),
        stations=[dict(id=s['id'],position_m=s['sample_position_m']) for s in network.get('stations',[])],
        scope='Actual sampled simulator positions at recorded physics steps. Lines join samples within episodes; reset boundaries break the path. Intervening motion and camera frames are not reconstructed. A closed episode need not be a completed experiment. Contact peaks have their separately declared monitoring scope.')


_agent_summary_cache={}
def native_agent_summary(parent,world,root=ROOT,epoch=None):
    path=parent/(f'agent-world-{world}-epoch-{epoch}.json' if epoch is not None else f'agent-world-{world}.json')
    try:
        stat=path.stat();key=(str(path),stat.st_mtime_ns,stat.st_size)
        if key in _agent_summary_cache:return _agent_summary_cache[key]
        if stat.st_size>32*1024*1024:return dict(error='Raw agent evidence exceeds inline observer budget; inspect its artifact')
        raw=json.loads(path.read_text());decisions=[]
        for row in raw.get('decisions',[]):
            images=[]
            for image in row.get('images',[]):
                file=(parent/image['image']).resolve()
                if file.is_relative_to(root.resolve()/'reports') and file.suffix=='.png':
                    images.append({**image,'path':str(file.relative_to(root.resolve()))})
            decisions.append(dict(revision=row.get('observation',{}).get('revision'),status=row.get('status'),command=row.get('command'),
                command_number=len(row.get('observation',{}).get('commands',[]))+1,
                explanation=row.get('explanation'),error=row.get('error'),images=images,
                calls=[dict(status=c.get('status'),seconds=c.get('wall_seconds'),usage=c.get('inference',{}).get('provider_usage')) for c in row.get('calls',[])]))
        result=dict(controller=raw.get('controller'),model_revision=raw.get('model_revision'),cost=raw.get('cost'),decisions=decisions,
            artifact=str(path.relative_to(root)))
        # Keep one sanitized state per file, never the raw prompts/image data.
        for old in [k for k in _agent_summary_cache if k[0]==str(path)]:del _agent_summary_cache[old]
        _agent_summary_cache[key]=result
        return result
    except (OSError,ValueError,KeyError,TypeError):return None


def biology_repeat_catalog(root=ROOT):
    runs=[]
    for base in sorted((root/'reports').glob('biology-fresh-repeats-*')):
        path=base/'qualification.json'
        if not path.exists():path=base/'progress.json'
        try:data=json.loads(path.read_text())
        except (OSError,ValueError):continue
        frames=sorted((base/'frames').glob('*.png'),key=lambda p:p.stat().st_mtime)
        runs.append(dict(id=str(base.relative_to(root)),name=base.name,status=data.get('status','unfinalized'),error=data.get('error'),
            repeat_requests=data.get('repeat_requests',[]),independent_preparations_analyzed=data.get('independent_preparations_analyzed'),
            episodes=[dict(index=e['index'],provenance=e['provenance'],preparation_id=e['preparation_id'],physical_success=e['physical_success'],physics_steps=e['backend'].get('physics_steps'),peak_contact_N=e['backend'].get('peak_unintended_contact_N')) for e in data.get('episodes',[])],
            frames=[str(p.relative_to(root)) for p in frames[-4:]],analysis_available=(base/'repeat-analysis.json').exists()))
    return dict(runs=runs)

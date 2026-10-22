"""Export frozen native rooms and exact recorded evidence for a browser observer.

This does not run physics or invent intermediate samples. Robot articulation is
shown only where actual link poses were recorded. USD geometry is rendered by
the browser, separately from Isaac pixels.
"""
import hashlib
import json
import math
from pathlib import Path

from pxr import Usd,UsdGeom,UsdShade,UsdPhysics
from .room_pose_records import owned,progress_robot_samples
from .room_agent_observer import decision_rows,outcome_summary

ROOT=Path(__file__).resolve().parents[1]


def digest(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def write_json(path,data):Path(path).write_text(json.dumps(data,separators=(',',':'),allow_nan=False)+'\n')


def surface(prim):
    material=UsdShade.MaterialBindingAPI(prim).ComputeBoundMaterial()[0]
    color=[.42,.5,.52];roughness=.5;metallic=0.;opacity=1.
    if material:
        shader=material.ComputeSurfaceSource()[0]
        if shader:
            for name in ('diffuseColor','roughness','metallic','opacity'):
                value=shader.GetInput(name).Get()
                if value is None:continue
                if name=='diffuseColor':color=list(value)
                elif name=='roughness':roughness=float(value)
                elif name=='metallic':metallic=float(value)
                else:opacity=float(value)
    display=UsdGeom.Gprim(prim).GetDisplayColorAttr().Get()
    if not material and display:color=list(display[0])
    return dict(color=color,roughness=roughness,metallic=metallic,opacity=opacity)


def geometry(prim):
    if prim.IsA(UsdGeom.Cube):return dict(kind='box',size=float(UsdGeom.Cube(prim).GetSizeAttr().Get()))
    if prim.IsA(UsdGeom.Cylinder):
        g=UsdGeom.Cylinder(prim);return dict(kind='cylinder',radius=float(g.GetRadiusAttr().Get()),height=float(g.GetHeightAttr().Get()),axis=str(g.GetAxisAttr().Get()))
    if prim.IsA(UsdGeom.Sphere):return dict(kind='sphere',radius=float(UsdGeom.Sphere(prim).GetRadiusAttr().Get()))
    if prim.IsA(UsdGeom.Mesh):
        g=UsdGeom.Mesh(prim);points=[list(p) for p in g.GetPointsAttr().Get() or []]
        counts=list(g.GetFaceVertexCountsAttr().Get() or []);indices=list(g.GetFaceVertexIndicesAttr().Get() or []);holes=set(g.GetHoleIndicesAttr().Get() or [])
        triangles=[];offset=0
        for i,count in enumerate(counts):
            face=indices[offset:offset+count];offset+=count
            if i not in holes:
                for k in range(1,count-1):triangles.append([face[0],face[k],face[k+1]])
        if offset!=len(indices) or any(not 0<=v<len(points) for face in triangles for v in face):raise ValueError('Invalid native mesh topology')
        if g.GetOrientationAttr().Get()=='leftHanded':triangles=[list(reversed(face)) for face in triangles]
        return dict(kind='mesh',points=points,triangles=triangles,polygon_tessellation='triangle fan; source face holes omitted',subdivision=str(g.GetSubdivisionSchemeAttr().Get()))
    return None


def export_scene(path):
    stage=Usd.Stage.Open(str(path));cache=UsdGeom.XformCache();objects=[];omitted={};unsupported=[]
    if not stage:raise ValueError('Cannot read native USD scene')
    for prim in Usd.PrimRange.Stage(stage,Usd.TraverseInstanceProxies()):
        if not prim.IsA(UsdGeom.Gprim):continue
        name=str(prim.GetPath());group='/'.join(name.split('/')[:3])
        if group in ('/World/Arm','/World/Mobile','/World/PickSample'):
            omitted[group]=omitted.get(group,0)+1;continue
        image=UsdGeom.Imageable(prim)
        if image.ComputeVisibility()=='invisible' or image.ComputePurpose() not in ('default','render'):continue
        shape=geometry(prim)
        if shape is None:unsupported.append(dict(path=name,type=prim.GetTypeName()));continue
        matrix=cache.GetLocalToWorldTransform(prim)
        values=[float(matrix[i][j]) for i in range(4) for j in range(4)]
        if not all(math.isfinite(v) for v in values):raise ValueError('Nonfinite native transform')
        objects.append(dict(path=name,group=group,matrix=values,geometry=shape,material=surface(prim)))
    roots={}
    for name in ('CompressionCrosshead','CompressionGuard','DiagnosticSupport'):
        prim=stage.GetPrimAtPath('/World/'+name)
        if prim:roots[name]=list(cache.GetLocalToWorldTransform(prim).ExtractTranslation())
    return dict(schema_version='native-room-observer-scene-1',objects=objects,root_positions_m=roots,
        omitted=omitted,unsupported=unsupported,scope='Frozen USD geometry, not recorded dynamic body poses. Robot geometry and sample proxy omitted: only recorded position markers are shown. Browser tessellation/shading differs from Isaac.')


def export_robot(path,body_names,backend,sample_dimensions):
    """Visual shapes in their own rigid-link frames; actual poses stay separate."""
    stage=Usd.Stage.Open(str(path));cache=UsdGeom.XformCache();objects=[]
    for name in ('left','right'):UsdGeom.Cylinder(stage.GetPrimAtPath('/World/Mobile/'+name)).GetRadiusAttr().Set(backend['wheel_radius_m'])
    for name in ('caster0','caster1'):UsdGeom.Sphere(stage.GetPrimAtPath('/World/Mobile/'+name)).GetRadiusAttr().Set(backend['caster_radius_m'])
    for prim in Usd.PrimRange.Stage(stage,Usd.TraverseInstanceProxies()):
        name=str(prim.GetPath())
        if not prim.IsA(UsdGeom.Gprim) or not name.startswith(('/World/Mobile/','/World/Arm/')):continue
        image=UsdGeom.Imageable(prim)
        if image.ComputeVisibility()=='invisible' or image.ComputePurpose()not in ('default','render'):continue
        body=prim
        while body and not body.HasAPI(UsdPhysics.RigidBodyAPI):body=body.GetParent()
        if not body or body.GetName()not in body_names:raise ValueError('Visual robot shape lacks a measured link frame')
        shape=geometry(prim)
        if shape is None:raise ValueError('Unsupported native robot visual geometry')
        matrix=cache.GetLocalToWorldTransform(prim)*cache.GetLocalToWorldTransform(body).GetInverse()
        objects.append(dict(path=name,body=body.GetName(),body_index=body_names.index(body.GetName()),matrix=[float(matrix[r][c]) for r in range(4) for c in range(4)],geometry=shape,material=surface(prim)))
    if not objects:raise ValueError('No native robot visual geometry')
    return dict(schema_version='native-recorded-robot-1',body_names=body_names,objects=objects,
        sample_dimensions_m=list(sample_dimensions),runtime_geometry_overrides=dict(wheel_radius_m=backend['wheel_radius_m'],caster_radius_m=backend['caster_radius_m']),
        scope='Authored visual meshes in rigid-link frames. Apply only actual recorded native xyzw link poses, without interpolation. Sample uses the executed rigid-envelope dimensions.')


def export_run(physical,output,include_unsuccessful=False):
    physical=owned(physical,ROOT/'reports');folder=physical.parent.parent;output=owned(output,ROOT/'reports')
    data=json.loads((physical/'qualification.json').read_text());owner=json.loads((physical.parent/'session.json').read_text())
    if data.get('status')!='evaluated' or not data.get('all_episodes_terminal') or owner.get('status')!='completed' or owner.get('returncode')!=0 or not owner.get('shutdown',{}).get('stopped'):raise ValueError('A completed, cleanly stopped native run is required')
    audit_path=next((folder/name for name in ('room-episode-audit.json','room-plan-audit.json','spatial-room-audit.json') if (folder/name).is_file()),None)
    if audit_path is None:raise ValueError('Independent room audit is required')
    audit=json.loads(audit_path.read_text())
    integrity=bool(audit.get('checks')) and all(c['passed'] for c in audit['checks']) and audit.get('status')in('passed','qualified_with_truncations','invalid_science')
    summary=outcome_summary(data['completed_episodes'])
    successful=integrity and audit.get('status')=='passed' and summary['operational_success']==summary['episodes'] and summary['scientific_valid']==summary['episodes'] and audit.get('task_valid_episodes',summary['episodes'])==summary['episodes']
    if not successful and not (include_unsuccessful and (integrity or audit.get('status')=='failed') and bool(audit.get('checks'))):raise ValueError('Passed independent room audit required unless unsuccessful terminal evidence is explicitly requested')
    inputs={}
    def bind(path):
        path=owned(path,ROOT/'reports');inputs[str(path.relative_to(ROOT))]=digest(path);return path
    def read(path):return json.loads(bind(path).read_text())
    for name,sha in audit['input_sha256'].items():
        if digest(owned(folder/name,folder))!=sha:raise ValueError('Changed independent room evidence')
    auditor=folder/{'room-plan-audit.json':'room-plan-auditor','spatial-room-audit.json':'spatial-room-auditor','room-episode-audit.json':'room-episode-auditor'}[audit_path.name]
    for name,sha in audit.get('audit_sources_sha256',{}).items():
        if digest(bind(owned(auditor/name,auditor)))!=sha:raise ValueError('Changed original room auditor snapshot')
    bind(audit_path);read(physical/'qualification.json');read(physical.parent/'session.json')
    for name,sha in owner['scene_input_sha256'].items():
        if digest(bind(physical.parent/name))!=sha:raise ValueError('Changed frozen native scene')
    n=data['num_envs'];networks=[];templates=[]
    if data.get('world_bundle'):
        from .room_worlds import load_bundle
        bundle=load_bundle(bind(physical.parent/'frozen-worlds/worlds.json'),n)
        networks=bundle['networks'];templates=bundle['templates']
    else:
        networks=[read(physical/'station-network.json')]*n;templates=[physical.parent/'frozen-template.usdc']*n
        if digest(templates[0])!=data['template_sha256']:raise ValueError('Native template identity differs')
    trajectory=bind(physical/'trajectory.jsonl');frames=[json.loads(line) for line in trajectory.read_text().splitlines() if line]
    previous=-1
    for frame in frames:
        if type(frame.get('steps'))is not int or frame['steps']<previous:raise ValueError('Unordered recorded trajectory')
        previous=frame['steps']
        for world in frame['worlds']:
            if type(world.get('id'))is not int or not 0<=world['id']<n:raise ValueError('Unknown recorded world')
            for key in ('base_m','sample_m','tcp_m'):
                if len(world[key])!=3 or not all(type(v)in(int,float) and math.isfinite(v) for v in world[key]):raise ValueError('Invalid recorded position')
    agent_records={};agent_source=None
    if 'independent_model_contexts'in audit:
        if not integrity or audit.get('execution_integrity_passed')is not True:raise ValueError('Audited agent execution integrity is required for model explanations')
        agent_source=read(folder/'qualification.json')
        for episode in data['completed_episodes']:
            name=f"agent-world-{episode['id']}-epoch-{episode['epoch']}.json";path=folder/name
            if digest(path)!=audit['input_sha256'].get(name):raise ValueError('Model context lacks its original independent audit binding')
            record=read(path);agent_records[(episode['id'],episode['epoch'])]=decision_rows(record,episode)
    output.mkdir(parents=True,exist_ok=False);assets={};worlds=[];scene_cache={};robot_cache={}
    def asset(name,value):
        write_json(output/name,value);assets[name]=digest(output/name);return name
    for i in range(n):
        template=bind(templates[i]);sha=digest(template)
        if sha not in scene_cache:scene_cache[sha]=asset(f'scene-{len(scene_cache)}.json',export_scene(template))
        episodes=[e for e in data['completed_episodes'] if e['id']==i];jobs=[]
        for episode in episodes:
            for event in episode['events']:
                if event.get('outcome')!='assay':continue
                result=event['result'];trace_path=owned(result['trace_artifact'],physical);trace=read(trace_path)
                if digest(trace_path)!=result['trace_sha256']:raise ValueError('Changed solver trace')
                captures=[c for c in episode.get('spatial_camera_records',[]) if c['job_id']==event['job_id']];snapshots=[]
                if not captures:raise ValueError('Native instrument snapshots are required')
                for capture in sorted(captures,key=lambda c:c['frame']):
                    state_path=owned(physical/capture['state_path'],physical);state=read(state_path);image=owned(physical/capture['path'],physical);bind(image)
                    if digest(state_path)!=capture['state_sha256'] or digest(image)!=capture['image_sha256']:raise ValueError('Changed native camera state/image')
                    f=trace['frames'][capture['frame']]
                    if state['world']!=i or state['frame']!=capture['frame'] or state['job_id']!=event['job_id']:raise ValueError('Wrong native snapshot identity')
                    snapshots.append(dict(frame=capture['frame'],step=state['step'],provider_time_s=state['provider_time_s'],points_m=state['mesh_points_m'],
                        crosshead_pose_m=state['crosshead_pose_m'],image='/'+str(image.relative_to(ROOT)),image_sha256=capture['image_sha256'],force_N=f['upper_reaction_N'][2],height_m=f['height_m'],energy_J=f['energy_J']))
                closed=next(e for e in episode['events'] if e.get('outcome')=='compression_guard_closed' and e['step']<snapshots[0]['step'])
                jobs.append(dict(job_id=event['job_id'],epoch=episode['epoch'],specimen_id=result['specimen_id'],triangles=trace['surface_triangles'],snapshots=snapshots,
                    guard_closed_z_m=closed['guard_z_m'],trace_sha256=result['trace_sha256'],trace='/'+str(trace_path.relative_to(ROOT)),result=result))
        robot=None;robot_samples=progress_robot_samples(frames,i,len(data['robot_bodies']));range_path=physical/f'range-scans-world-{i}.jsonl'
        sample_source='trajectory_progress' if robot_samples else 'range_queries'
        if not robot_samples and range_path.is_file():
            rows=[json.loads(line) for line in bind(range_path).read_text().splitlines() if line]
            for row in rows:
                if not row.get('robot_collision_envelope'):continue
                e=row['robot_collision_envelope']
                if row['world']!=i or len(e['body_poses_m_xyzw'])!=len(data['robot_bodies']):raise ValueError('Wrong recorded articulation identity')
                robot_samples.append(dict(step=row['step'],scan_id=row['scan_id'],root_pose_m_xyzw=e['root_pose_m_xyzw'],body_poses_m_xyzw=e['body_poses_m_xyzw'],sample_pose_m_xyzw=e['sample_pose_m_xyzw']))
        if robot_samples:
            if sha not in robot_cache:robot_cache[sha]=asset(f'robot-{len(robot_cache)}.json',export_robot(template,data['robot_bodies'],data['backend_config'],data['specimen_dynamics']['dimensions_m']))
            robot=robot_cache[sha]
        evidence=asset(f'evidence-{i}.json',dict(frames=[dict(steps=f['steps'],boundary=f.get('boundary'),world=next(w for w in f['worlds'] if w['id']==i)) for f in frames],
            episodes=episodes,jobs=jobs,trajectory_sha256=digest(trajectory),**(dict(agent_decisions=[r for e in episodes for r in agent_records[(i,e['epoch'])]],
            agent_scope='Public model explanations and exact released observations, bound to delivered commands and native completion events. Statements may be wrong. No synchronized inference/pose timestamp is inferred.') if agent_source else {}),**(dict(robot_samples=robot_samples,robot_sample_source=sample_source,
            robot_sample_scope=('Actual discrete root/link/sample states and commands from progress records, including manipulation and reset boundaries. Gaps are not interpolated.' if sample_source=='trajectory_progress' else 'Actual discrete link/root/sample states captured at range queries, mainly during navigation. Manipulation between captures is not reconstructed.')) if robot_samples else {})))
        worlds.append(dict(world=i,scene=scene_cache[sha],template='/'+str(template.relative_to(ROOT)),template_sha256=sha,network=networks[i],evidence=evidence,
            scientific_valid_episodes=sum(e['terminal_evaluation'].get('scientifically_valid')is True for e in episodes),outcome_summary=outcome_summary(episodes),**(dict(robot=robot) if robot else {})))
    sources=[Path(__file__),ROOT/'labenv/room_agent_observer.py',ROOT/'scripts/export_room_observer.py']
    manifest=dict(schema_version='native-room-observer-1',status='exported_recorded_evidence',physical_run=str(physical.relative_to(ROOT)),num_worlds=n,worlds=worlds,
        files_sha256=assets,input_sha256=inputs,source_sha256={str(p.relative_to(ROOT)):digest(p) for p in sources},room_audit=dict(path='/'+str(audit_path.relative_to(ROOT)),sha256=digest(audit_path),checks=len(audit['checks']),status=audit['status']),
        evidence_kind='passed_workflow_record' if successful else 'audited_incomplete_workflow_record' if integrity else 'unsuccessful_terminal_record',outcome_summary=summary,
        scope=__doc__,limits=['Recorded observer; no new physics or live control','Static authored room geometry; position-marker and actual articulation modes use their own discrete recorded samples; no interpolation or invented motion',
            'Instrument replay uses six native applied-state snapshots per job; no interpolation','Rigid handling and separate synthetic elastic deformation remain distinct','Browser geometry/shading is not Isaac camera output; no empirical material fidelity claim'])
    if agent_source:manifest['agent']=dict(model=agent_source['model'],model_revision=agent_source['model_revision'],controller=agent_source['controller'],contexts=audit['independent_model_contexts'],
        task_valid_episodes=audit['task_valid_episodes'],inference_cost=audit['inference_cost'],scope='Actual historical model execution. Public explanations are not verified reasoning or evaluator judgments; no new inference or physics is run by this view.')
    if not successful:manifest['limits'].insert(0,('Original execution integrity passed; some episodes were incomplete, invalid or unscored. ' if integrity else 'Original workflow audit FAILED. ')+
        'This export preserves the recorded outcomes; it does not promote incomplete episodes to recovery or scientific success.')
    write_json(output/'manifest.json',manifest);return manifest

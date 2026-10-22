"""Export frozen native rooms and exact recorded evidence for a browser observer.

This does not run physics, reconstruct robot link poses or invent intermediate
samples. USD geometry is rendered by the browser, separately from Isaac pixels.
"""
import hashlib
import json
import math
from pathlib import Path

from pxr import Usd,UsdGeom,UsdShade

ROOT=Path(__file__).resolve().parents[1]


def digest(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def owned(path,base):
    path=Path(path).resolve();base=Path(base).resolve()
    if not path.is_relative_to(base):raise ValueError('Observer input escaped its owned directory')
    return path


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


def export_run(physical,output):
    physical=owned(physical,ROOT/'reports');folder=physical.parent.parent;output=owned(output,ROOT/'reports')
    data=json.loads((physical/'qualification.json').read_text());owner=json.loads((physical.parent/'session.json').read_text())
    if data.get('status')!='evaluated' or not data.get('all_episodes_terminal') or owner.get('status')!='completed' or owner.get('returncode')!=0 or not owner.get('shutdown',{}).get('stopped'):raise ValueError('A completed, cleanly stopped native run is required')
    audit_path=next((folder/name for name in ('room-plan-audit.json','spatial-room-audit.json') if (folder/name).is_file()),None)
    if audit_path is None:raise ValueError('Independent room audit is required')
    audit=json.loads(audit_path.read_text())
    if audit.get('status')!='passed' or not audit.get('checks') or not all(c['passed'] for c in audit['checks']):raise ValueError('Passed independent room audit is required')
    inputs={}
    def bind(path):
        path=owned(path,ROOT/'reports');inputs[str(path.relative_to(ROOT))]=digest(path);return path
    def read(path):return json.loads(bind(path).read_text())
    for name,sha in audit['input_sha256'].items():
        if digest(owned(folder/name,folder))!=sha:raise ValueError('Changed independent room evidence')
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
    output.mkdir(parents=True,exist_ok=False);assets={};worlds=[];scene_cache={}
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
        evidence=asset(f'evidence-{i}.json',dict(frames=[dict(steps=f['steps'],boundary=f.get('boundary'),world=next(w for w in f['worlds'] if w['id']==i)) for f in frames],
            episodes=episodes,jobs=jobs,trajectory_sha256=digest(trajectory)))
        worlds.append(dict(world=i,scene=scene_cache[sha],template='/'+str(template.relative_to(ROOT)),template_sha256=sha,network=networks[i],evidence=evidence,
            scientific_valid_episodes=sum(e['terminal_evaluation'].get('scientifically_valid')is True for e in episodes)))
    sources=[Path(__file__),ROOT/'scripts/export_room_observer.py']
    manifest=dict(schema_version='native-room-observer-1',status='exported_recorded_evidence',physical_run=str(physical.relative_to(ROOT)),num_worlds=n,worlds=worlds,
        files_sha256=assets,input_sha256=inputs,source_sha256={str(p.relative_to(ROOT)):digest(p) for p in sources},room_audit=dict(path='/'+str(audit_path.relative_to(ROOT)),sha256=digest(audit_path),checks=len(audit['checks'])),
        scope=__doc__,limits=['Recorded observer; no new physics or live control','Static authored room geometry; robot base/TCP/sample markers use exact recorded samples, not reconstructed articulation',
            'Instrument replay uses six native applied-state snapshots per job; no interpolation','Rigid handling and separate synthetic elastic deformation remain distinct','Browser geometry/shading is not Isaac camera output; no empirical material fidelity claim'])
    write_json(output/'manifest.json',manifest);return manifest

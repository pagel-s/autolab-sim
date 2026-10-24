"""Independent native scene/body assignment audit; never a workflow qualification."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import sys
import numpy as np
from pxr import Usd,UsdGeom

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from labenv.room_worlds import load_bundle,world_context
from labenv.architected_geometry import build_mesh
from labenv.native_control_audit import source_snapshots_intact


def assess(base,bundle_path,*,scene_only=True):
    base=Path(base).resolve()
    bundle=load_bundle(bundle_path);data=json.loads((base/'qualification.json').read_text());checks=[];inputs={}
    def bind(path):
        path=Path(path).resolve();inputs[str(path.relative_to(ROOT))]=hashlib.sha256(path.read_bytes()).hexdigest();return inputs[str(path.relative_to(ROOT))]
    def check(name,value):checks.append(dict(name=name,passed=bool(value)))
    qualification_sha=bind(base/'qualification.json');bind(bundle_path)
    check('native_gpu_initialization_complete',data['gpu_dynamics_enabled']is True and data['workflow_qualified']is False and data['physics_replication_enabled']is False
        and (data['status']=='scene_passed' and data['requested_stage']=='scene' and data['steps']==240 if scene_only else data['status']=='evaluated' and data['requested_stage']=='workflow' and data['all_episodes_terminal']is True and data['steps']>=240))
    check('actual_executed_native_sources_preserved',source_snapshots_intact(base,data['source_sha256']))
    for name in data['source_sha256']:bind(base/name)
    check('actual_runtime_sdk_sources_preserved',len(data.get('native_sdk_world_sources',{}))==4 and all(bind(base/row['artifact'])==row['sha256'] for row in data.get('native_sdk_world_sources',{}).values()))
    check('native_bundle_and_world_count_match',data['world_bundle']['sha256']==bundle['sha256'] and data['world_bundle']['manifest']==bundle['manifest'] and data['num_envs']==len(bundle['templates']) and data['world_networks']==bundle['networks'])
    readbacks={r['world']:r for r in data['world_initialization_readbacks']};mapped={r['world']:r for r in data['native_world_mapping']}
    positions=[]
    for i,(template,network) in enumerate(zip(bundle['templates'],bundle['networks'])):
        bind(template);bind(Path(bundle_path).parent/bundle['manifest']['worlds'][i]['network'])
        context=world_context(network,data['backend_config'],'workflow');stage=Usd.Stage.Open(str(template));cache=UsdGeom.XformCache()
        wanted=dict(robot=[*context['initial_station']['dock_xy_m'],.18],sample=context['sample_initial_position'],support=context['support_position'])
        if data.get('physical_cases')is not None:wanted['support'][2]+=data['physical_cases']['cases'][i]['support_height_delta_m']
        for name,key in [('compression_crosshead',network['spatial_instrument']['crosshead_prim']),('compression_guard',network['compression_guard']['prim'])]:wanted[name]=list(cache.GetLocalToWorldTransform(stage.GetPrimAtPath('/World/'+key)).ExtractTranslation())
        actual=readbacks[i]['actual_local_body_positions_m'];declared=readbacks[i]['declared_local_body_positions_m']
        check(f'world-{i}-defaults_match_own_room_not_first_world',set(declared)==set(wanted) and all(np.allclose(declared[name],value,rtol=0,atol=1e-6) for name,value in wanted.items()))
        check(f'world-{i}-actual_bodies_at_own_room_ports',set(actual)==set(wanted) and all(math.dist(actual[name][:2],value[:2])<=.005 for name,value in wanted.items()) and all(abs(actual[name][2]-wanted[name][2])<=1e-5 for name in ('support','compression_crosshead','compression_guard')))
        record=mapped[i];check(f'world-{i}-actual_clone_source_matches_assignment',record['actual_source_templates']==[str(template)] and record['template_sha256']==bind(template) and record['layout_id']==network['id'] and record['clone_source_prim']==f'/World/envs/env_{i}/Cell')
        position=record['actual_usd_port_positions_m']['CompressionPad'];positions.append(position)
        port=context['stations'][network['spatial_instrument']['station']]['sample_position_m']
        check(f'world-{i}-composed_compression_port_matches_network',np.allclose(position[:2],port[:2],atol=1e-6,rtol=0))
        geometry=json.loads((base/f'architecture-world-{i}.json').read_text());row=network['spatial_architectures'][i];mesh=build_mesh(geometry['dimensions_m'],row['geometry']);mass=mesh['volume_m3']*row['solid_density_kg_m3'];bind(base/f'architecture-world-{i}.json')
        check(f'world-{i}-actual_mass_inertia_match_assigned_architecture',geometry['mesh_sha256']==mesh['mesh_sha256'] and math.isclose(data['specimen_dynamics']['body_mass_kg'][i],mass,rel_tol=1e-5) and np.allclose(data['specimen_dynamics']['body_inertia_kg_m2'][i],np.asarray(mesh['inertia_per_kg_m2']).reshape(9)*mass,rtol=1e-5,atol=1e-12))
        bind(base/f'world-{i}/live-frame.png');frame=json.loads((base/f'world-{i}/frame.json').read_text());bind(base/f'world-{i}/frame.json');check(f'world-{i}-actual_native_image_at_scene_boundary',frame['step']==data['steps'])
    check('physically_distinct_instrument_layouts_present',len({tuple(round(x,5) for x in p) for p in positions})>=2)
    sources=[Path(__file__),ROOT/'labenv/room_worlds.py',ROOT/'labenv/architected_geometry.py']
    report=dict(status='passed' if all(c['passed'] for c in checks) else 'failed',assessment='heterogeneous_native_scene',workflow_qualified=False,checks=checks,input_sha256=inputs,
        qualification_sha256=qualification_sha,source_sha256={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in sources},scope=__doc__)
    return report


def audit(base,bundle_path,output):
    output=Path(output).resolve();output.mkdir(parents=True,exist_ok=False);report=assess(base,bundle_path)
    for source in [Path(__file__),ROOT/'labenv/room_worlds.py',ROOT/'labenv/architected_geometry.py']:(output/source.name).write_bytes(source.read_bytes())
    (output/'qualification.json').write_text(json.dumps(report,indent=2)+'\n');(Path(base)/'operator-audit.json').write_text(json.dumps(report,indent=2)+'\n');return report


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--physical',type=Path,required=True);p.add_argument('--bundle',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args();r=audit(a.physical,a.bundle,a.output);print(r['status'],len(r['checks']));raise SystemExit(0 if r['status']=='passed' else 1)

"""Check scene/interface construction; never replace actual dynamic qualification."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
from pxr import Gf,Sdf,Usd,UsdGeom,UsdPhysics

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from labenv.native_instrument_detail import update_readout,read_rendered_readout,DISPLAY
from scripts.build_detailed_room import physical_shapes


def check(room,output):
    room=Path(room).resolve();output=Path(output).resolve();output.mkdir(parents=True,exist_ok=False)
    build=json.loads((room/'build.json').read_text());stage=Usd.Stage.Open(Usd.Stage.Open(str(room/'native-room.usdc')).Flatten())
    source=Usd.Stage.Open(str(ROOT/build['source_room']/'native-room.usdc'));original=physical_shapes(source);actual=physical_shapes(stage)
    checks=[]
    def record(name,passed):checks.append(dict(name=name,passed=bool(passed)))
    record('all_original_colliders_and_physics_materials_unchanged',all(actual.get(k)==v for k,v in original.items()))
    added=set(actual)-set(original)
    record('two_added_housing_colliders_belong_to_monitored_frame',added==set(build['added_monitored_colliders']) and len(added)==2
        and all(str(p).startswith('/World/Bench3/') for p in added) and stage.GetPrimAtPath('/World/Bench3').HasAPI(UsdPhysics.RigidBodyAPI))
    record('self_contained_usd_geometry_no_external_texture_layers',set(stage.GetUsedLayers())=={stage.GetRootLayer(),stage.GetSessionLayer()})
    for group,key in [('source_sha256',None),('input_sha256',None),('output_sha256',room)]:
        record(group+'_intact',all(hashlib.sha256(((key/name) if key else ROOT/name).read_bytes()).hexdigest()==sha for name,sha in build[group].items()))
    record('missing_readings_display_dashes',read_rendered_readout(stage,'/World')['force']['digits']=='----')
    update_readout(stage,'/World',phase='testing',force_N=.6544,height_m=.03676)
    rendered=read_rendered_readout(stage,'/World')
    record('actual_scene_segments_show_process_numbers',rendered==dict(force=dict(digits='0065',decimal_after=[1]),height=dict(digits='0368',decimal_after=[2]),phase=['testing']))
    Sdf.CopySpec(stage.GetRootLayer(),'/World',stage.GetRootLayer(),'/Sibling')
    update_readout(stage,'/Sibling',phase='complete',force_N=.4659,height_m=.0368)
    record('sibling_display_write_does_not_change_active_world',read_rendered_readout(stage,'/World')==rendered and read_rendered_readout(stage,'/Sibling')['phase']==['complete'])
    for name,child in [('CompressionCrosshead','Detail/LoadCellBand6'),('CompressionGuard','Detail/HandleMount1')]:
        parent=stage.GetPrimAtPath('/World/'+name);point=stage.GetPrimAtPath('/World/'+name+'/'+child)
        before=UsdGeom.XformCache().GetLocalToWorldTransform(point).ExtractTranslation()
        op=next(o for o in UsdGeom.Xformable(parent).GetOrderedXformOps() if o.GetOpType()==UsdGeom.XformOp.TypeTranslate)
        op.Set(op.Get()+Gf.Vec3d(0,0,.1));after=UsdGeom.XformCache().GetLocalToWorldTransform(point).ExtractTranslation()
        record(name+'_detail_follows_actual_actuator_transform',abs(after[2]-before[2]-.1)<1e-8)
    record('known_monitor_display_path_present',bool(stage.GetPrimAtPath(DISPLAY)))
    report=dict(status='passed' if all(c['passed'] for c in checks) else 'failed',checks=checks,scope=__doc__,rendered_readout=rendered,
        build_sha256=hashlib.sha256((room/'build.json').read_bytes()).hexdigest(),source_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest())
    (output/'qualification.json').write_text(json.dumps(report,indent=2)+'\n');(output/Path(__file__).name).write_bytes(Path(__file__).read_bytes())
    return report


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--room',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    r=check(a.room,a.output);print(r['status'],len(r['checks']));raise SystemExit(0 if r['status']=='passed' else 1)

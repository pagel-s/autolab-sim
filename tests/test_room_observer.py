"""Observer exports must preserve authored geometry and omit unrecorded motion."""
from pathlib import Path
import tempfile
import unittest
from pxr import Usd,UsdGeom,Gf,UsdShade,Sdf
from labenv.room_observer import export_scene,export_robot,export_run,owned,progress_robot_samples
import json
from copy import deepcopy

ROOT=Path(__file__).resolve().parents[1]


class RoomObserverTests(unittest.TestCase):
    def progress(self):
        p=[1.,2.,.18,0.,0.,0.,1.];sample=[1.5,2.,.85,0.,0.,0.,1.]
        row=dict(id=0,base_m=p[:3],sample_m=sample[:3],epoch=0,command=dict(kind='tcp'),articulation=dict(root_pose_m_xyzw=p,body_poses_m_xyzw=[p,p],sample_pose_m_xyzw=sample))
        before=dict(steps=80,boundary=dict(kind='episode_end'),worlds=[row]);after=deepcopy(before)
        after['boundary']=dict(kind='episode_reset');after['worlds'][0]['epoch']=1;after['worlds'][0]['command']=dict(kind='wait')
        return [before,after]

    def test_progress_articulation_keeps_equal_step_reset_and_own_commands(self):
        frames=self.progress();samples=progress_robot_samples(frames,0,2)
        self.assertEqual([s['trajectory_index'] for s in samples],[0,1]);self.assertEqual([s['step'] for s in samples],[80,80])
        self.assertEqual([s['epoch'] for s in samples],[0,1]);self.assertEqual([s['command']['kind'] for s in samples],['tcp','wait'])
        self.assertEqual(samples[1]['boundary']['kind'],'episode_reset')

    def test_partial_inconsistent_or_nonfinite_articulation_cannot_be_invented(self):
        frames=self.progress();del frames[1]['worlds'][0]['articulation']
        with self.assertRaisesRegex(ValueError,'partial channels'):progress_robot_samples(frames,0,2)
        frames=self.progress();frames[0]['worlds'][0]['articulation']['sample_pose_m_xyzw'][0]=100.
        with self.assertRaisesRegex(ValueError,'disagree'):progress_robot_samples(frames,0,2)
        frames=self.progress();frames[0]['worlds'][0]['articulation']['body_poses_m_xyzw'][0][0]=float('nan')
        with self.assertRaisesRegex(ValueError,'Finite native'):progress_robot_samples(frames,0,2)
        frames=self.progress()
        for f in frames:del f['worlds'][0]['articulation']
        self.assertEqual(progress_robot_samples(frames,0,2),[])

    def test_unsuccessful_terminal_run_requires_explicit_negative_evidence_mode(self):
        with tempfile.TemporaryDirectory(dir=ROOT/'reports',prefix='.observer-negative-test-') as tmp:
            output=Path(tmp)/'export'
            with self.assertRaisesRegex(ValueError,'unsuccessful terminal evidence'):
                export_run(ROOT/'reports/native-room-spatial-range-003/session/physical',output)
            self.assertFalse(output.exists())

    def test_robot_instance_geometry_uses_actual_body_frames_and_runtime_wheels(self):
        base=ROOT/'reports/native-range-room-scene-006';q=json.loads((base/'session/physical/qualification.json').read_text())
        model=export_robot(base/'session/frozen-template.usdc',q['robot_bodies'],q['backend_config'],q['specimen_dynamics']['dimensions_m'])
        self.assertEqual(model['body_names'],q['robot_bodies']);self.assertEqual(model['sample_dimensions_m'],q['specimen_dynamics']['dimensions_m'])
        self.assertTrue(any(o['path'].endswith('/geometry/panda_link7') and o['geometry']['kind']=='mesh' for o in model['objects']))
        for obj in model['objects']:
            self.assertEqual(q['robot_bodies'][obj['body_index']],obj['body'])
            if obj['path'].endswith(('/Mobile/left','/Mobile/right')):self.assertEqual(obj['geometry']['radius'],.102)

    def test_transformed_cylinder_preserves_axis_and_full_affine_transform(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'scene.usda';stage=Usd.Stage.CreateNew(str(path));shape=UsdGeom.Cylinder.Define(stage,'/World/Frame/Axis')
            shape.CreateAxisAttr('X');shape.CreateHeightAttr(2.);shape.CreateRadiusAttr(.2)
            shape.AddTranslateOp().Set(Gf.Vec3d(4,5,6));shape.AddRotateZOp().Set(31.);shape.AddScaleOp().Set(Gf.Vec3f(2,3,4));stage.GetRootLayer().Save()
            result=export_scene(path);obj=result['objects'][0];matrix=UsdGeom.XformCache().GetLocalToWorldTransform(shape.GetPrim())
            self.assertEqual(obj['geometry'],dict(kind='cylinder',radius=.2,height=2.,axis='X'))
            self.assertEqual(obj['matrix'],[matrix[i][j] for i in range(4) for j in range(4)])

    def test_hidden_shapes_and_unrecorded_robot_poses_are_not_presented_as_motion(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'scene.usda';stage=Usd.Stage.CreateNew(str(path))
            for name in ('Arm/Link','Mobile/Chassis','PickSample','Bench/Visible','Bench/Hidden'):UsdGeom.Cube.Define(stage,'/World/'+name)
            UsdGeom.Imageable(stage.GetPrimAtPath('/World/Bench/Hidden')).MakeInvisible();stage.GetRootLayer().Save();result=export_scene(path)
            self.assertEqual([o['path'] for o in result['objects']],['/World/Bench/Visible']);self.assertEqual(sum(result['omitted'].values()),3)

    def test_native_opacity_is_preserved(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'scene.usda';stage=Usd.Stage.CreateNew(str(path));shape=UsdGeom.Cube.Define(stage,'/World/Guard/Glass');mat=UsdShade.Material.Define(stage,'/World/Material')
            shader=UsdShade.Shader.Define(stage,'/World/Material/Shader');shader.CreateIdAttr('UsdPreviewSurface');shader.CreateInput('opacity',Sdf.ValueTypeNames.Float).Set(.045)
            mat.CreateSurfaceOutput().ConnectToSource(shader.ConnectableAPI(),'surface');UsdShade.MaterialBindingAPI.Apply(shape.GetPrim()).Bind(mat);stage.GetRootLayer().Save()
            self.assertAlmostEqual(export_scene(path)['objects'][0]['material']['opacity'],.045)

    def test_owned_input_cannot_escape_through_parent_or_symlink(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)/'owned';root.mkdir();outside=Path(tmp)/'outside';outside.write_text('outside');(root/'alias').symlink_to(outside)
            for path in (root/'../outside',root/'alias'):
                with self.assertRaises(ValueError):owned(path,root)


if __name__=='__main__':unittest.main()

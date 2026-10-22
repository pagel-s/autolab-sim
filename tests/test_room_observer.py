"""Observer exports must preserve authored geometry and omit unrecorded motion."""
from pathlib import Path
import tempfile
import unittest
from pxr import Usd,UsdGeom,Gf,UsdShade,Sdf
from labenv.room_observer import export_scene,owned


class RoomObserverTests(unittest.TestCase):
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

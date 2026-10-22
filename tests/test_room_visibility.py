import unittest
from pxr import Usd,UsdGeom
from labenv.room_instrument_runtime import set_visibility


class RoomRenderIsolationTests(unittest.TestCase):
    def test_explicit_visibility_isolates_inherited_native_worlds(self):
        stage=Usd.Stage.CreateInMemory()
        a=UsdGeom.Xform.Define(stage,'/World/env0');UsdGeom.Cube.Define(stage,'/World/env0/Proxy')
        b=UsdGeom.Xform.Define(stage,'/World/env1');b.GetPrim().GetInherits().AddInherit(a.GetPath())
        proxy0=stage.GetPrimAtPath('/World/env0/Proxy');proxy1=stage.GetPrimAtPath('/World/env1/Proxy')
        set_visibility(proxy0,True);set_visibility(proxy1,True)
        set_visibility(proxy0,False)
        self.assertEqual(UsdGeom.Imageable(proxy0).ComputeVisibility(),'invisible')
        self.assertEqual(UsdGeom.Imageable(proxy1).ComputeVisibility(),'inherited')
        set_visibility(proxy0,True);set_visibility(proxy1,False)
        self.assertEqual(UsdGeom.Imageable(proxy0).ComputeVisibility(),'inherited')
        self.assertEqual(UsdGeom.Imageable(proxy1).ComputeVisibility(),'invisible')

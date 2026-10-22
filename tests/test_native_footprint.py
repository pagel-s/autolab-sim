"""Check self-collision bounds against independently transformed USD geometry."""
import json
import math
from pathlib import Path
import unittest
import numpy as np
from pxr import Usd,UsdGeom
from labenv.native_footprint import collision_model,capture,rotate,yaw_envelope

ROOT=Path(__file__).resolve().parents[1]


class FootprintTests(unittest.TestCase):
    def test_instance_collision_meshes_and_deployed_corners_are_not_lost(self):
        stage=Usd.Stage.Open(str(ROOT/'reports/native-range-room-template-001/native-room.usdc'))
        names=json.loads((ROOT/'reports/native-room-spatial-range-002/session/physical/qualification.json').read_text())['robot_bodies']
        model=collision_model(stage,'/World',names);cache=UsdGeom.XformCache();poses=[]
        for name in names:
            prim=stage.GetPrimAtPath('/World/'+('Mobile/' if name in names[:9] else 'Arm/')+name)
            transform=cache.GetLocalToWorldTransform(prim);q=transform.ExtractRotationQuat()
            poses.append([*transform.ExtractTranslation(),*q.GetImaginary(),q.GetReal()])
        measured=capture(model,poses[0],poses)
        self.assertEqual(len(model['colliders']),22)
        self.assertTrue(any('/geometry/panda_link7' in r['path'] for r in model['colliders']))
        self.assertTrue(np.allclose(measured['bounds_xy_m'],[-.465,-.415,.465,.415],atol=1e-6))
        self.assertGreater(measured['rotation_radius_m'],.62)

    def test_quaternion_rotation_and_translation_preserve_the_collision_envelope(self):
        points=[[-.45,-.3,0],[.45,.3,.1]];q=[0,0,math.sin(.6),math.cos(.6)]
        rotated=rotate(points,q)
        expected=[[x*math.cos(1.2)-y*math.sin(1.2),x*math.sin(1.2)+y*math.cos(1.2),z] for x,y,z in points]
        self.assertTrue(np.allclose(rotated,expected))
        with self.assertRaises(ValueError):rotate(points,[0,0,0,0])

    def test_continuous_yaw_bound_contains_interior_extrema_not_only_endpoints(self):
        bounds=[-.465,-.415,.465,.415];result=yaw_envelope(bounds,.9)
        for angle in np.linspace(-.9,.9,401):
            q=[0,0,math.sin(angle/2),math.cos(angle/2)]
            points=rotate([[x,y,0] for x in (bounds[0],bounds[2]) for y in (bounds[1],bounds[3])],q)
            self.assertTrue(all(result[k]-1e-12<=p[k]<=result[k+2]+1e-12 for p in points for k in range(2)))
        self.assertAlmostEqual(result[2],math.hypot(.465,.415))


if __name__=='__main__':unittest.main()

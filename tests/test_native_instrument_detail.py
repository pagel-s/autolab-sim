from pathlib import Path
import unittest
from pxr import Usd,UsdGeom,Sdf
from labenv.native_instrument_detail import add_detail,update_readout,read_rendered_readout,DISPLAY


class NativeInstrumentDetailTests(unittest.TestCase):
    def setUp(self):
        source=Path(__file__).resolve().parents[1]/'reports/native-architected-room-template-001/native-room.usdc'
        self.stage=Usd.Stage.Open(Usd.Stage.Open(str(source)).Flatten());add_detail(self.stage)

    def test_missing_sensor_values_are_dashes_and_measured_values_drive_actual_segments(self):
        initial=read_rendered_readout(self.stage,'/World')
        self.assertEqual(initial['force']['digits'],'----');self.assertEqual(initial['phase'],['setup'])
        update_readout(self.stage,'/World',phase='testing',force_N=.6544,height_m=.03676)
        actual=read_rendered_readout(self.stage,'/World')
        self.assertEqual(actual['force'],dict(digits='0065',decimal_after=[1]))
        self.assertEqual(actual['height'],dict(digits='0368',decimal_after=[2]))

    def test_out_of_range_becomes_fault_and_nan_is_refused(self):
        update_readout(self.stage,'/World',phase='testing',force_N=150,height_m=.04)
        self.assertEqual(read_rendered_readout(self.stage,'/World')['phase'],['fault'])
        self.assertEqual(read_rendered_readout(self.stage,'/World')['force']['digits'],'----')
        for force,height in [(99.999,.04),(.5,.99999),(.5,-.01)]:
            update_readout(self.stage,'/World',phase='testing',force_N=force,height_m=height)
            self.assertEqual(read_rendered_readout(self.stage,'/World')['phase'],['fault'])
        with self.assertRaises(ValueError):update_readout(self.stage,'/World',phase='testing',force_N=float('nan'))

    def test_dynamic_details_follow_the_correct_actuator_and_sibling_visibility_is_separate(self):
        self.assertTrue(self.stage.GetPrimAtPath('/World/CompressionGuard/Detail/HandleMount1'))
        self.assertTrue(self.stage.GetPrimAtPath('/World/CompressionCrosshead/Detail/LoadCellBand6'))
        root=self.stage.GetRootLayer();Sdf.CopySpec(root,'/World',root,'/Sibling')
        update_readout(self.stage,'/Sibling',phase='complete',force_N=.46,height_m=.0368)
        self.assertEqual(read_rendered_readout(self.stage,'/World')['phase'],['setup'])
        self.assertEqual(read_rendered_readout(self.stage,'/Sibling')['phase'],['complete'])
        self.assertEqual(UsdGeom.Imageable(self.stage.GetPrimAtPath(DISPLAY+'/Force/Digit0/g')).ComputeVisibility(),'inherited')

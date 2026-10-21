import unittest
from labenv.pick_approach import pick_transit

class PickApproachTests(unittest.TestCase):
    def setUp(self):self.route=[dict(frame='robot_base',offset=[0,.1,.4])]
    def test_unqualified_station_keeps_original_route(self):
        self.assertEqual(pick_transit({},self.route,[0,0,1],[0,0,1]),self.route)
    def test_qualified_station_at_retreat_can_approach_directly(self):
        self.assertEqual(pick_transit({'direct_pick_from_retreat':True},self.route,[0,.0007,1],[0,0,1]),[])
    def test_robot_elsewhere_must_keep_transit(self):
        self.assertEqual(pick_transit({'direct_pick_from_retreat':True},self.route,[0,.04,1],[0,0,1]),self.route)
    def test_missing_retreat_keeps_station_override(self):
        custom=[dict(frame='compression',offset=[0,0,.2])]
        self.assertEqual(pick_transit({'direct_pick_from_retreat':True,'pick_transit':custom},self.route,[0,0,1],None),custom)

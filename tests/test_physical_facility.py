import json
import unittest
from pathlib import Path
from labenv.physical_facility import validate_station_network

class StationNetworkTests(unittest.TestCase):
    def setUp(self):
        self.c=json.loads((Path(__file__).resolve().parents[1]/'configs/facilities/materials.physical-network.json').read_text())
    def test_distinct_stations_preserve_configuration(self):
        result=validate_station_network(self.c)
        result['stations'][0]['id']='changed'
        self.assertEqual(self.c['stations'][0]['id'],'preparation')
    def test_duplicate_station_rejected(self):
        self.c['stations'][1]['id']='preparation'
        with self.assertRaises(ValueError):validate_station_network(self.c)
    def test_wrong_destination_dock_rejected(self):
        self.c['transfer']['waypoints_m'][-1]=[0,0]
        with self.assertRaises(ValueError):validate_station_network(self.c)
    def test_turning_before_undocking_rejected(self):
        self.c['transfer']['waypoints_m'][0]=[1.5,1.2]
        with self.assertRaises(ValueError):validate_station_network(self.c)
    def test_nonfinite_geometry_rejected(self):
        self.c['stations'][1]['sample_position_m'][0]=float('nan')
        with self.assertRaises(ValueError):validate_station_network(self.c)
    def test_self_transfer_rejected(self):
        self.c['transfer']['destination']='preparation'
        with self.assertRaises(ValueError):validate_station_network(self.c)

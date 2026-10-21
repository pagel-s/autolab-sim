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

    def test_archive_chain_preserves_custody(self):
        path=Path(__file__).resolve().parents[1]/'configs/facilities/materials.physical-network-archive.json'
        config=validate_station_network(json.loads(path.read_text()))
        self.assertEqual(config['subsequent_transfers'][0]['source'],config['transfer']['destination'])
        self.assertEqual(config['subsequent_transfers'][0]['destination'],'archive')

    def test_discontinuous_transfer_rejected(self):
        self.c['subsequent_transfers']=[dict(source='preparation',destination='measurement',waypoints_m=[[1.5,1.],[1.8,3.]])]
        with self.assertRaisesRegex(ValueError,'custody'):validate_station_network(self.c)

    def test_subsequent_transfer_checks_undock_and_endpoint(self):
        path=Path(__file__).resolve().parents[1]/'configs/facilities/materials.physical-network-archive.json'
        config=json.loads(path.read_text())
        config['subsequent_transfers'][0]['waypoints_m'][0]=[1.5,3.1]
        with self.assertRaisesRegex(ValueError,'reverse'):validate_station_network(config)
        config['subsequent_transfers'][0]['waypoints_m'][0]=[1.5,3.]
        config['subsequent_transfers'][0]['waypoints_m'][-1]=[1.8,4.9]
        with self.assertRaisesRegex(ValueError,'terminate'):validate_station_network(config)

import json
import unittest
from pathlib import Path
from labenv.physical_facility import validate_station_network

class StationNetworkTests(unittest.TestCase):
    def test_configured_placement_retraction_requires_bounded_finite_clearance(self):
        config=json.loads((Path(__file__).resolve().parents[1]/'configs/facilities/materials.physical-network.json').read_text())
        config['stations'][0]['placement_retract_offset_m']=.14
        self.assertEqual(validate_station_network(config)['stations'][0]['placement_retract_offset_m'],.14)
        for value in (float('nan'),True,.09,.3):
            config['stations'][0]['placement_retract_offset_m']=value
            with self.assertRaisesRegex(ValueError,'retraction'):validate_station_network(config)
        config['stations'][0]['placement_retract_offset_m']=.14
        for value in (float('nan'),True,.09,.3):
            config['stations'][0]['pickup_approach_offset_m']=value
            with self.assertRaisesRegex(ValueError,'approach'):validate_station_network(config)
        config['stations'][0]['pickup_approach_offset_m']=.14
        validate_station_network(config)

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

    def test_native_rooms_require_nonoverlapping_world_spacing(self):
        self.c.update(room=dict(size_m=[10.,7.]),environment_spacing_m=8.)
        with self.assertRaisesRegex(ValueError,'overlap'):validate_station_network(self.c)
        self.c['environment_spacing_m']=12.
        self.assertEqual(validate_station_network(self.c)['room']['size_m'],[10.,7.])

    def test_bad_contact_filters_cannot_drop_collision_monitoring(self):
        for names in ([],['Bench0','Bench0'],['Bench.*'],[['Bench0']],['../Bench0']):
            self.c['contact_partners']=names
            with self.assertRaises(ValueError):validate_station_network(self.c)

    def test_explicit_nested_shape_contact_monitoring_cannot_escape_cell(self):
        self.c['contact_partners']=['Bench0','RoomShell/UnmappedServiceCart']
        validate_station_network(self.c)
        for name in ('RoomShell/../Bench0','/World/Bench0','RoomShell/.*','RoomShell//Cart'):
            self.c['contact_partners']=[name]
            with self.assertRaises(ValueError):validate_station_network(self.c)

    def test_observer_configuration_is_bounded(self):
        self.c['observer_camera']=dict(eye_m=[9.,-5.,7.5],target_m=[1.2,3.,.7],resolution_px=[1200,900])
        validate_station_network(self.c)
        for resolution in ([12000,900],[640.5,480],[0,0]):
            self.c['observer_camera']['resolution_px']=resolution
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

from copy import deepcopy
import json
from pathlib import Path
import unittest
from labenv.room_layout import validate_layout,translated_network,segment_hits,visibility_path,compile_routes,expanded

ROOT=Path(__file__).resolve().parents[1]


class RoomLayoutTests(unittest.TestCase):
    def config(self):return json.loads((ROOT/'configs/rooms/distributed.room-layout.json').read_text())
    def network(self):return json.loads((ROOT/'reports/native-detailed-room-template-003/station-network.json').read_text())

    def test_physical_port_coordinates_change_without_changing_material_or_capabilities(self):
        original=self.network();new=translated_network(original,self.config());ports={s['id']:s for s in new['stations']}
        self.assertEqual(ports['measurement']['sample_position_m'],[4.2,3.5,.936])
        self.assertEqual(ports['preparation'],original['stations'][0])
        self.assertEqual(new['spatial_architectures'],original['spatial_architectures'])
        self.assertEqual(new['spatial_instrument'],original['spatial_instrument'])
        self.assertEqual(original,self.network())

    def test_unrepresentable_poses_nonfinite_inputs_and_unsupported_contracts_fail(self):
        for mutate in (lambda c:c.update(extra=True),lambda c:c['offsets_xy_m'].update(preparation=[.1,0]),
                       lambda c:c['offsets_xy_m'].update(measurement=[float('nan'),0]),
                       lambda c:c['obstacles'].append(deepcopy(c['obstacles'][0])),
                       lambda c:c['obstacles'][0].update(size_m=[1.,-.1,1.])):
            config=self.config();mutate(config)
            with self.assertRaises(ValueError):validate_layout(config)
        config=self.config();config['offsets_xy_m']['measurement'][1]=1.;config['offsets_xy_m']['compression'][1]=-1.
        with self.assertRaises(ValueError):translated_network(self.network(),config)

    def test_thin_obstacle_is_not_skipped_and_every_returned_segment_is_clear(self):
        obstacle=[2.00001,-.1,2.00002,.1]
        self.assertTrue(segment_hits([0.,0.],[4.,0.],obstacle))
        path=visibility_path([0.,0.],[4.,0.],[obstacle],[-1.,-1.,5.,1.])
        self.assertGreater(len(path),2)
        self.assertTrue(all(not segment_hits(a,b,obstacle) for a,b in zip(path,path[1:])))

    def test_blocked_staging_or_sealed_room_cannot_produce_a_fake_route(self):
        for start,obstacles in [([2.5,0.],[[2.,-1.,3.,1.]]),([0.,0.],[[2.,-2.,3.,2.]])]:
            with self.assertRaises(ValueError):visibility_path(start,[4.,0.],obstacles,[-1.,-1.,5.,1.])

    def test_dock_corridors_remain_straight_while_transit_can_detour(self):
        network=self.network();obstacles=[dict(id='cart',bounds_xy_m=[2.5,1.8,3.4,2.2])]
        new=compile_routes(network,obstacles,[-3.,-1.,9.,9.]);route=new['transfer'];a=network['stations'][0]['dock_xy_m'];b=network['stations'][1]['dock_xy_m']
        self.assertEqual(route['waypoints_m'][0],[a[0]-.3,a[1]])
        self.assertEqual(route['waypoints_m'][-2:],[ [b[0]-.3,b[1]],b])
        self.assertTrue(new['room']['route_compilation']['routes'][0]['straight_transit_blocked'])
        self.assertTrue(all(not segment_hits(x,y,expanded(obstacles[0]['bounds_xy_m'],.55)) for x,y in zip(route['waypoints_m'][:-2],route['waypoints_m'][1:-1])))

    def test_shortest_route_does_not_invent_extra_instrument_ports(self):
        network=self.network();compiled=compile_routes(network,[],[-3.,-1.,9.,9.])
        self.assertEqual(compiled['stations'],network['stations'])
        self.assertEqual(len(compiled['subsequent_transfers']),2)
        self.assertEqual(len(compiled['additional_transfers']),2)
        self.assertEqual(len(compiled['room']['route_compilation']['routes']),5)

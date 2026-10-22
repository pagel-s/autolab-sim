"""Reject ambiguous world identities, device changes and escaped frozen files."""
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from labenv.room_worlds import load_bundle,validate_networks,world_context

ROOT=Path(__file__).resolve().parents[1]


class RoomWorldTests(unittest.TestCase):
    def networks(self):return [json.loads((ROOT/'reports'/('native-room-variant-'+name+'-template-004')/'station-network.json').read_text()) for name in ('compact','distributed')]

    def test_different_ports_and_routes_preserve_common_device_contract(self):
        networks=self.networks();validate_networks(networks,2)
        backend=json.loads((ROOT/'configs/facilities/native-mobile-backend.json').read_text())
        a,b=[world_context(n,backend,'workflow') for n in networks]
        self.assertNotEqual(a['measurement']['sample_position_m'],b['measurement']['sample_position_m'])
        self.assertNotEqual(a['support_position'],b['support_position']);self.assertEqual(a['source'],b['source'])

    def test_material_and_sensor_semantics_cannot_change_silently(self):
        for change in ('material','sensor'):
            networks=self.networks()
            if change=='material':networks[1]['spatial_instrument']['material']['young_pa']*=2
            else:networks[1]['contact_partners'].append('InventedSensor')
            with self.assertRaises(ValueError):validate_networks(networks,2)

    def write_bundle(self,base):
        manifest=dict(schema_version='native-room-worlds-1',worlds=[],files_sha256={})
        for i,network in enumerate(self.networks()):
            template=f'room-{i}.usdc';name=f'network-{i}.json';(base/template).write_bytes(b'Static test bytes, not simulator evidence');(base/name).write_text(json.dumps(network))
            manifest['worlds'].append(dict(world=i,template=template,network=name))
            for file in (template,name):manifest['files_sha256'][file]=hashlib.sha256((base/file).read_bytes()).hexdigest()
        path=base/'worlds.json';path.write_text(json.dumps(manifest));return path,manifest

    def test_reordered_worlds_do_not_silently_remap_physics(self):
        with tempfile.TemporaryDirectory() as tmp:
            base=Path(tmp);path,manifest=self.write_bundle(base);load_bundle(path,2)
            manifest['worlds'].reverse();path.write_text(json.dumps(manifest))
            with self.assertRaisesRegex(ValueError,'ordered'):load_bundle(path,2)

    def test_changed_or_escaped_files_are_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            base=Path(tmp);path,original=self.write_bundle(base)
            (base/'room-0.usdc').write_bytes(b'substituted scene')
            with self.assertRaisesRegex(ValueError,'hashes'):load_bundle(path,2)
            bad=deepcopy(original);bad['worlds'][0]['template']='../outside.usdc';path.write_text(json.dumps(bad))
            with self.assertRaisesRegex(ValueError,'relative'):load_bundle(path,2)


if __name__=='__main__':unittest.main()

import unittest
from copy import deepcopy
from pathlib import Path

from labenv.facility import Facility, ContractMobileBackend, load_facility, validate_facility, clear_segment
from scripts.run_facility import run_reference

ROOT = Path(__file__).resolve().parents[1]


class FixtureProviders:
    def result(self, provider, sample, job):
        return dict(sample_id=sample['id'], job_id=job, provenance='test_fixture',
                    curve=[[0, 0, 0], [1, .01, 1]])


class FacilityTests(unittest.TestCase):
    def config(self, domain='materials'):
        return load_facility(ROOT/f'configs/facilities/{domain}.facility.json')

    def env(self, domain='materials'):
        return Facility(self.config(domain), providers=FixtureProviders())

    def act(self, env, action, **kwargs):
        return env.step(dict(action=action, **kwargs))[1]

    def test_two_domains_same_scheduler_and_concurrent_jobs(self):
        for domain in ('materials', 'biology'):
            env = self.env(domain)
            report = run_reference(env)
            self.assertTrue(report['success'])
            self.assertFalse(report['mobile_physics_validated'])
            jobs = list(env.jobs.values())
            self.assertTrue(any(a['start_s'] < b['end_s'] and b['start_s'] < a['end_s']
                                for i, a in enumerate(jobs) for b in jobs[i+1:]))

    def test_docking_rejection_then_refinement(self):
        env = self.env()
        self.act(env, 'navigate', station='balance')
        self.assertFalse(self.act(env, 'dock', station='balance', refine=False)['accepted'])
        self.assertIsNone(env.observe()['robot']['docked'])
        self.assertTrue(self.act(env, 'dock', station='balance', refine=True)['accepted'])

    def test_no_pick_without_identity_and_no_pick_while_processing(self):
        env = self.env()
        self.act(env, 'navigate', station='printer_a')
        self.act(env, 'dock', station='printer_a', refine=False)
        self.assertFalse(self.act(env, 'pick', sample='specimen-001')['accepted'])
        self.act(env, 'inspect', sample='specimen-001')
        self.act(env, 'start', sample='specimen-001', station='printer_a', step='print')
        self.assertFalse(self.act(env, 'pick', sample='specimen-001')['accepted'])
        self.act(env, 'wait', seconds=120)
        self.assertFalse(self.act(env, 'pick', sample='specimen-001')['accepted'])
        self.act(env, 'start', sample='specimen-001', station='printer_a', step='cool')
        self.act(env, 'wait', seconds=40)
        self.assertTrue(self.act(env, 'pick', sample='specimen-001')['accepted'])

    def test_occupied_slot_preserves_custody(self):
        env = self.env()
        self.act(env, 'navigate', station='printer_a')
        self.act(env, 'dock', station='printer_a', refine=False)
        self.act(env, 'inspect', sample='specimen-001')
        self.act(env, 'pick', sample='specimen-001')
        self.act(env, 'stow')
        self.act(env, 'navigate', station='printer_b')
        self.act(env, 'dock', station='printer_b', refine=False)
        self.act(env, 'unstow')
        self.assertFalse(self.act(env, 'place', station='printer_b', slot='bed')['accepted'])
        self.assertEqual(env.observe()['robot']['holding'], 'specimen-001')

    def test_device_outage_and_dependency_rejection(self):
        env = self.env()
        self.assertFalse(self.act(env, 'start', sample='specimen-001', station='compression', step='compress')['accepted'])
        self.act(env, 'navigate', station='printer_a')
        self.act(env, 'dock', station='printer_a', refine=False)
        self.act(env, 'inspect', sample='specimen-001')
        env.c['layout']['stations']['printer_a']['downtime_s'] = [[env.time+10, env.time+100]]
        self.assertFalse(self.act(env, 'start', sample='specimen-001', station='printer_a', step='print')['accepted'])
        self.assertEqual(env.jobs, {})

    def test_no_unreleased_measurements_or_source_bindings(self):
        env = self.env()
        self.assertNotIn('source', str(env.observe()['samples']))
        self.assertFalse(self.act(env, 'read', job='job-0')['accepted'])
        self.assertFalse(self.act(env, 'read_page', handle='measurement-0', field='curve', offset=0, limit=2)['accepted'])
        self.assertIsNone(env.terminal_error)

    def test_backend_exception_terminal_and_private(self):
        class Broken(ContractMobileBackend):
            def navigate(self, path):
                raise RuntimeError('private backend details')
        env = Facility(self.config(), backend=Broken(), providers=FixtureProviders())
        response = self.act(env, 'navigate', station='balance')
        self.assertNotIn('private backend', str(response))
        self.assertTrue(env.observe()['terminated'])
        self.assertIn('private backend', env.report()['backend_error'])
        self.assertFalse(self.act(env, 'wait', seconds=1)['accepted'])

    def test_backend_cannot_override_docking_tolerance(self):
        class Inaccurate(ContractMobileBackend):
            def dock(self, station, refine):
                return dict(accepted=True, position_error_m=.1, yaw_error_deg=0)
        env = Facility(self.config(), backend=Inaccurate(), providers=FixtureProviders())
        self.act(env, 'navigate', station='balance')
        self.assertFalse(self.act(env, 'dock', station='balance', refine=False)['accepted'])
        self.assertIsNone(env.docked)

    def test_facility_http_boundary_and_own_action_schema(self):
        from http.server import HTTPServer
        import json
        import threading
        from urllib.request import urlopen, Request
        from urllib.error import HTTPError
        from labenv.facility_api import FacilityAPI, action_schema
        from labenv.http_api import handler_for
        api = FacilityAPI(self.env())
        server = HTTPServer(('127.0.0.1', 0), handler_for(api, api.reset, schema_factory=action_schema))
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        base = f'http://127.0.0.1:{server.server_port}'
        try:
            with urlopen(base+'/actions') as r:
                schema = json.load(r)
            self.assertIn('navigate', str(schema))
            with urlopen(Request(base+'/step', data=b'{"action":"navigate","station":"balance"}',
                                 headers={'Content-Type': 'application/json'})) as r:
                payload = json.load(r)
            self.assertTrue(payload['info']['accepted'])
            self.assertEqual(payload['observation']['evidence_mode'], 'operational_contract')
            self.assertNotIn('configuration', payload)
            with self.assertRaises(HTTPError) as e:
                urlopen(base+'/report')
            self.assertEqual(e.exception.code, 404)
            e.exception.close()
        finally:
            server.shutdown()
            server.server_close()
            thread.join(timeout=2)

    def test_bad_actions_rejected_without_mutation(self):
        env = self.env()
        for action in (dict(action='wait', seconds=float('nan')), dict(action='wait', seconds=True),
                       dict(action='navigate', station=[]), dict(action='dock', station='balance', refine='yes'),
                       dict(action='start', sample='specimen-001', step='missing', station='printer_a')):
            self.assertFalse(env.step(action)[1]['accepted'])
            self.assertIsNone(env.terminal_error)
        self.assertEqual(env.time, 0)
        self.assertEqual(env.jobs, {})

    def test_cycle_and_incompatible_carrier_rejected(self):
        c = self.config()
        c['workflow']['steps'][1]['requires'] = ['archive']
        with self.assertRaises(ValueError):
            validate_facility(c)
        c = self.config()
        c['samples'][0]['carrier'] = 'plate_carrier'
        with self.assertRaises(ValueError):
            validate_facility(c)

    def test_missing_capability_and_provider_rejected(self):
        c = self.config()
        c['catalog']['balance']['capabilities'] = []
        with self.assertRaises(ValueError):
            validate_facility(c)
        c = self.config()
        c['workflow']['steps'][1]['provider'] = 'invented_physics'
        with self.assertRaises(ValueError):
            validate_facility(c)

    def test_navigation_collision_and_disconnection_rejected(self):
        c = self.config()
        c['layout']['obstacles'].append(dict(center=[-1.4, 0], size=[.2, .2]))
        with self.assertRaises(ValueError):
            validate_facility(c)
        c = self.config()
        c['layout']['edges'] = c['layout']['edges'][:-1]
        with self.assertRaises(ValueError):
            validate_facility(c)
        self.assertFalse(clear_segment([-1, 0], [1, 0], [dict(center=[0, 0], size=[.1, .1])], .2))

    def test_station_relocation_is_configuration_only_but_validated(self):
        c = self.config()
        c['layout']['stations']['balance']['position_m'][0] += .1
        validate_facility(c)
        self.assertTrue(run_reference(Facility(c, providers=FixtureProviders()))['success'])
        c['layout']['stations']['balance']['position_m'][0] += 2
        with self.assertRaises(ValueError):
            validate_facility(c)

    def test_extra_printer_needs_no_scheduler_change(self):
        c = self.config()
        station = deepcopy(c['layout']['stations']['printer_a'])
        station['position_m'] = [-3.2, 1.65, .82]
        # Add capability at a separate named dock using the same valid aisle approach.
        station['dock_node'] = 'extra_dock'
        c['layout']['nodes']['extra_dock'] = [-3.2, .50]
        c['layout']['edges'].append(['aisle_left', 'extra_dock'])
        c['layout']['obstacles'].append(dict(id='extra_bench', center=[-3.2, 1.65], size=[.9, .9]))
        c['layout']['stations']['extra_printer'] = station
        self.assertTrue(run_reference(Facility(c, providers=FixtureProviders()))['success'])

    def test_observation_is_copy_and_budget_is_bounded(self):
        env = self.env()
        obs = env.observe()
        obs['samples']['specimen-001']['completed'].append('archive')
        self.assertEqual(env.samples['specimen-001']['completed'], [])
        env.c['max_actions'] = 1
        self.act(env, 'wait', seconds=1)
        self.assertTrue(env.observe()['truncated'])
        self.assertFalse(self.act(env, 'wait', seconds=1)['accepted'])

    def test_navigation_requires_secured_load(self):
        env = self.env()
        self.act(env, 'navigate', station='printer_a')
        self.act(env, 'dock', station='printer_a', refine=False)
        self.act(env, 'inspect', sample='specimen-001')
        self.act(env, 'pick', sample='specimen-001')
        before = env.node
        self.assertFalse(self.act(env, 'navigate', station='transfer')['accepted'])
        self.assertEqual(env.node, before)
        self.assertTrue(self.act(env, 'stow')['accepted'])
        self.assertIsNone(env.observe()['robot']['holding'])
        self.assertEqual(env.observe()['robot']['secured_load'], 'specimen-001')
        self.assertTrue(self.act(env, 'navigate', station='transfer')['accepted'])
        self.assertFalse(self.act(env, 'unstow')['accepted'])
        self.act(env, 'dock', station='transfer', refine=False)
        self.assertTrue(self.act(env, 'unstow')['accepted'])

    def test_carrier_conversion_preserves_two_empty_buildplates(self):
        env = self.env()
        self.assertTrue(run_reference(env)['success'])
        self.assertEqual(len(env.retained_carriers), 2)
        self.assertEqual({v['state'] for v in env.retained_carriers.values()}, {'retained_empty'})
        self.assertEqual({v['carrier'] for v in env.samples.values()}, {'specimen_carrier'})
        self.assertEqual({v['carrier'] for v in env.retained_carriers.values()}, {'build_plate'})
        self.assertEqual(len({v['slot'] for v in env.retained_carriers.values()}), 2)

    def prepared_at(self, station, completed):
        env = self.env()
        # Isolated gate fixture; complete workflows are exercised separately.
        env.samples['specimen-001'].update(station=station, slot=env.c['layout']['stations'][station]['slots'][0],
            carrier='specimen_carrier', identified=True, completed=completed, state={'inspection_valid': True})
        env.node = env.c['layout']['stations'][station]['dock_node']
        env.docked = station
        return env

    def test_guard_blocks_processing_and_loading(self):
        env = self.prepared_at('compression', ['identify', 'print', 'cool', 'condition', 'detach', 'verify', 'weigh'])
        self.assertFalse(self.act(env, 'pick', sample='specimen-001')['accepted'])
        self.assertTrue(self.act(env, 'access', station='compression', mode='open')['accepted'])
        self.assertFalse(self.act(env, 'start', station='compression', sample='specimen-001', step='compress')['accepted'])
        self.act(env, 'access', station='compression', mode='closed')
        self.assertTrue(self.act(env, 'start', station='compression', sample='specimen-001', step='compress')['accepted'])
        self.assertFalse(self.act(env, 'access', station='compression', mode='open')['accepted'])

    def test_carrier_return_capacity_blocks_detachment(self):
        env = self.prepared_at('transfer', ['identify', 'print', 'cool', 'condition'])
        env.samples['specimen-001']['carrier'] = 'build_plate'
        env.retained_carriers = {str(i): dict(station='transfer', slot=slot) for i, slot in
                                enumerate(env.c['layout']['stations']['transfer']['retained_carrier_slots'])}
        self.assertFalse(self.act(env, 'start', sample='specimen-001', station='transfer', step='detach')['accepted'])
        self.assertEqual(env.samples['specimen-001']['carrier'], 'build_plate')
        self.assertEqual(env.jobs, {})

    def test_buildplate_cannot_be_placed_on_specimen_balance(self):
        env = self.env()
        self.act(env, 'navigate', station='printer_a')
        self.act(env, 'dock', station='printer_a', refine=False)
        self.act(env, 'inspect', sample='specimen-001')
        self.act(env, 'pick', sample='specimen-001')
        self.act(env, 'stow')
        self.act(env, 'navigate', station='balance')
        self.act(env, 'dock', station='balance', refine=True)
        self.act(env, 'unstow')
        self.assertFalse(self.act(env, 'place', station='balance', slot='pan')['accepted'])
        self.assertEqual(env.held, 'specimen-001')


    def test_preparation_consumption_and_seal_completion(self):
        env = self.env('biology')
        self.assertTrue(run_reference(env)['success'])
        self.assertEqual(env.resources, {k: 2 for k in env.resources})
        for sample in env.samples.values():
            self.assertFalse(sample['state']['sealed'])
            self.assertLess(sample['completed'].index('seal'), sample['completed'].index('incubate'))
            self.assertLess(sample['completed'].index('unseal'), sample['completed'].index('read'))
        env.reset()
        self.assertEqual(env.resources['tip_sets'], 4)

    def test_depleted_tips_reject_without_partial_consumption(self):
        env = self.env('biology')
        env.samples['plate-ORI']['completed'] = ['identify']
        env.resources['tip_sets'] = 0
        before = deepcopy(env.resources)
        self.assertFalse(self.act(env, 'start', sample='plate-ORI', station='input', step='dispense')['accepted'])
        self.assertEqual(before, env.resources)
        self.assertFalse(env.jobs)

    def test_seal_only_changes_on_completion_and_blocks_incompatible_state(self):
        env = self.env('biology')
        sample = env.samples['plate-ORI']
        sample.update(station='sealer', slot='load', completed=['identify', 'dispense'])
        self.assertTrue(self.act(env, 'start', sample='plate-ORI', station='sealer', step='seal')['accepted'])
        self.assertNotIn('sealed', sample['state'])
        self.act(env, 'wait', seconds=15)
        self.assertTrue(sample['state']['sealed'])
        sample.update(station='incubator_a', slot='load')
        sample['state']['sealed'] = False
        self.assertFalse(self.act(env, 'start', sample='plate-ORI', station='incubator_a', step='incubate')['accepted'])

    def test_invalid_resource_and_state_configurations(self):
        for mutation in ('negative', 'unknown', 'state'):
            c = self.config('biology')
            if mutation == 'negative':
                c['resources']['tip_sets'] = -1
            elif mutation == 'unknown':
                c['workflow']['steps'][1]['consumes']['unknown'] = 1
            else:
                c['workflow']['steps'][2]['state_updates']['sealed'] = 'yes'
            with self.assertRaises(ValueError):
                validate_facility(c)

    def test_quarantine_is_separate_from_success_archive(self):
        env = self.prepared_at('quarantine', list(self.env().steps)[:-1])
        self.assertFalse(self.act(env, 'archive', sample='specimen-001', step='archive')['accepted'])
        self.assertFalse(env.success)


if __name__ == '__main__':
    unittest.main()

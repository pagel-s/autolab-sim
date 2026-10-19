import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from labenv.semiconductor_campaign import SemiconductorCampaign
from labenv.materials_campaign import MaterialsCampaign, RecordedMaterialsBackend
from scripts import run_campaign_contracts as runner

class Source:
    records={(f,0):{} for f in ('a','b','c')}
    def positions(self, film):return [dict(index=0,source_pose={'X Pose':0,'Y Pose':0,'Theta Pose':0})]

class Probe:
    valid=True
    def position(self,*args):pass
    def contact(self):return True
    def valid_contact(self):return self.valid

class ContactHardeningTests(unittest.TestCase):
    def campaign(self,probe):
        with patch('labenv.semiconductor_campaign.RecordedSemiconductor',Source):
            return SemiconductorCampaign(backend=probe)

    def test_contact_loss_invalidates_pair_and_requires_reapproach(self):
        probe=Probe();env=self.campaign(probe)
        env.step(dict(action='position',pose='pose-000'))
        env.step(dict(action='contact'))
        env.step(dict(action='acquire'))
        self.assertTrue(env.observe()['acquired']['dark'])
        probe.valid=False
        self.assertEqual(env.step(dict(action='read_result'))[1]['outcome'],'rejected')
        self.assertEqual(env.observe()['acquired'],dict(dark=False,illuminated=False))
        probe.valid=True
        self.assertEqual(env.step(dict(action='contact'))[1]['code'],'reposition before retrying contact')
        env.step(dict(action='position',pose='pose-000'));env.step(dict(action='contact'))
        env.step(dict(action='illumination',enabled=True))
        self.assertEqual(env.step(dict(action='acquire'))[1]['code'],'dark acquisition required first')
        self.assertEqual(env.used,0)

    def test_backend_value_error_is_terminal_not_agent_rejection(self):
        probe=Probe()
        def fail(*args):raise ValueError('/private/backend/details')
        probe.position=fail;env=self.campaign(probe)
        obs,info=env.step(dict(action='position',pose='pose-000'))
        self.assertEqual(info['outcome'],'failed');self.assertTrue(obs['finished'])
        self.assertNotIn('/private',json.dumps([obs,info]))
        self.assertIn('/private',env.backend_errors[0]['error'])
        self.assertEqual(len(env.trace),1)
        with self.assertRaisesRegex(RuntimeError,'ended'):env.step(dict(action='contact'))

    def test_new_dark_acquisition_or_contact_cannot_reuse_old_light(self):
        env=self.campaign(Probe())
        env.step(dict(action='position',pose='pose-000'));env.step(dict(action='contact'))
        env.step(dict(action='acquire'));env.step(dict(action='illumination',enabled=True))
        env.step(dict(action='acquire'))
        env.step(dict(action='illumination',enabled=False));env.step(dict(action='acquire'))
        self.assertEqual(env.step(dict(action='read_result'))[1]['outcome'],'rejected')
        env.step(dict(action='illumination',enabled=True));env.step(dict(action='acquire'))
        env.step(dict(action='contact'))
        self.assertEqual(env.observe()['acquired'],dict(dark=False,illuminated=False))

    def test_budget_types_rejected_before_source_loading(self):
        for budget,count in [(True,12),(1.5,12),(1,12.5),(1,True)]:
            with self.assertRaises(ValueError):MaterialsCampaign(RecordedMaterialsBackend(),budget=budget,candidate_count=count)

class RunnerHardeningTests(unittest.TestCase):
    def test_missing_new_report_cannot_reuse_previous_success(self):
        with TemporaryDirectory() as directory,patch.object(runner,'ROOT',Path(directory)):
            p=Path(directory)/'reports/campaigns/test.json';p.parent.mkdir(parents=True)
            old='{"passed":true}';p.write_text(old)
            with patch.object(runner.subprocess,'run') as call:
                with self.assertRaisesRegex(RuntimeError,'produced no report'):runner.run('stub.py',[],'test.json')
                self.assertEqual(call.call_args.kwargs['timeout'],300)
            self.assertEqual(p.read_text(),old)

    def test_new_report_is_used_and_failed_matrix_replaces_old_success(self):
        with TemporaryDirectory() as directory,patch.object(runner,'ROOT',Path(directory)):
            p=Path(directory)/'reports/campaigns/test.json';p.parent.mkdir(parents=True);p.write_text('{"old":true}')
            with patch.object(runner.subprocess,'run',side_effect=lambda *a,**k:p.write_text('{"new":true}')):
                self.assertEqual(runner.run('stub.py',[],'test.json'),{'new':True})
            matrix=p.parent/'contract-matrix.json';matrix.write_text('{"passed":true}')
            with patch.object(runner,'run_matrix',side_effect=RuntimeError('interrupted run')):
                with self.assertRaises(RuntimeError):runner.main()
            result=json.loads(matrix.read_text())
            self.assertFalse(result['passed']);self.assertEqual(result['status'],'failed')

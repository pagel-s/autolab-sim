"""Prevent native smoke checks and interrupted runs becoming workflow claims."""
import json
import hashlib
import tempfile
import unittest
from pathlib import Path
from labenv.research_catalog import native_lab_catalog, facility_catalog


class NativeCatalogTests(unittest.TestCase):
    def test_tool_authorship_is_discovered_as_actual_planning_decisions(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);campaign=root/'reports/native-room-plan-campaign-tools-test';owner=campaign/'final-execution';base=owner/'session/physical';base.mkdir(parents=True)
            (campaign/'campaign.json').write_text(json.dumps(dict(profile='room_tool_campaign',initial_proposal_model_authored=True,rehearsal_requested=True)))
            planning=campaign/'revised-planning';planning.mkdir();author=planning/'author.json'
            author.write_text(json.dumps(dict(decisions=[dict(status='selected',explanation='Read the actual second development room.',selected=dict(tool='inspect_rehearsal_world',world=1))])))
            (base/'qualification.json').write_text(json.dumps(dict(status='evaluated',requested_stage='workflow',worlds=[dict(id=0)],completed_episodes=[])))
            row=native_lab_catalog(root)['runs'][0]
            self.assertIn('Read the actual second development room.',row['model_rationale']);self.assertIn('inspect_rehearsal_world',row['model_rationale'])
            self.assertEqual(row['model_planning_artifact'],str(author.relative_to(root)));self.assertEqual(row['model_decision_stage'],'after physical rehearsal')

    def test_furnished_room_episode_audit_and_epochs_retain_separate_binding(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);owner=root/'reports/native-room-episodes-test';base=owner/'session/physical';base.mkdir(parents=True)
            (owner/'qualification.json').write_text(json.dumps(dict(profile='room_episodes',episode_profile='reset')))
            terminal=dict(status='budget_exhausted',scientifically_valid=None,operational_success=False,reward=0.)
            raw=json.dumps(dict(status='evaluated',requested_stage='workflow',worlds=[dict(id=0,epoch=1)],
                completed_episodes=[dict(id=0,epoch=0,requested_commands=[],terminal_evaluation=terminal)])).encode()
            (base/'qualification.json').write_bytes(raw)
            auditor=owner/'room-episode-auditor';auditor.mkdir();source=auditor/'audit.py';source.write_bytes(b'original auditor')
            (owner/'room-episode-audit.json').write_text(json.dumps(dict(status='qualified_with_truncations',checks=[dict(passed=True)],
                input_sha256={'session/physical/qualification.json':hashlib.sha256(raw).hexdigest()},
                audit_sources_sha256={'audit.py':hashlib.sha256(source.read_bytes()).hexdigest()})))
            row=native_lab_catalog(root)['runs'][0]
            self.assertTrue(row['campaign_audit']['bound_to_inputs']);self.assertIsNone(row['worlds'][0]['episode_history'][0]['scientifically_valid'])
            source.write_bytes(b'replacement auditor')
            self.assertFalse(native_lab_catalog(root)['runs'][0]['campaign_audit']['bound_to_inputs'])

    def test_furnished_room_campaign_discovery_and_separate_auditor_binding(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);campaign=root/'reports/native-room-plan-campaign-test';owner=campaign/'development-rehearsal';base=owner/'session/physical';base.mkdir(parents=True)
            (campaign/'campaign.json').write_text(json.dumps(dict(initial_proposal_model_authored=True,rehearsal_requested=True)))
            planning=campaign/'initial-planning';planning.mkdir();(planning/'planning.json').write_text(json.dumps(dict(decision=dict(rationale='Test the loading observations.'))))
            (owner/'qualification.json').write_text(json.dumps(dict(profile='room_plan')))
            raw=json.dumps(dict(status='evaluated',requested_stage='workflow',worlds=[dict(id=0)],completed_episodes=[])).encode();(base/'qualification.json').write_bytes(raw)
            auditor=owner/'room-plan-auditor';auditor.mkdir();(auditor/'audit.py').write_bytes(b'original auditor')
            (owner/'room-plan-audit.json').write_text(json.dumps(dict(status='invalid_science',checks=[dict(passed=True)],
                input_sha256={'session/physical/qualification.json':hashlib.sha256(raw).hexdigest()},audit_sources_sha256={'audit.py':hashlib.sha256(b'original auditor').hexdigest()})))
            row=native_lab_catalog(root)['runs'][0]
            self.assertEqual(row['name'],'native-room-plan-campaign-test/development-rehearsal');self.assertTrue(row['rehearsal_requested'])
            self.assertEqual(row['model_rationale'],'Test the loading observations.');self.assertTrue(row['campaign_audit']['bound_to_inputs'])
            self.assertEqual(row['campaign_audit']['status'],'invalid_science')
            (auditor/'audit.py').write_bytes(b'substitute auditor')
            self.assertFalse(native_lab_catalog(root)['runs'][0]['campaign_audit']['bound_to_inputs'])

    def test_model_authored_session_campaign_retains_optional_rehearsal_decision(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);campaign=root/'reports/native-plan-campaign-test';owner=campaign/'final-execution';base=owner/'session/physical';base.mkdir(parents=True)
            (campaign/'campaign.json').write_text(json.dumps(dict(initial_proposal_model_authored=True,rehearsal_requested=False)))
            planning=campaign/'initial-planning';planning.mkdir()
            (planning/'planning.json').write_text(json.dumps(dict(decision=dict(rationale='Proceed after releasing external support.'))))
            plan=dict(schema_version='native-scientific-plan-1',commands=[dict(action='accept_result')]);(owner/'plan.json').write_text(json.dumps(plan))
            (base/'qualification.json').write_text(json.dumps(dict(status='evaluated',requested_stage='workflow',worlds=[dict(id=0)],completed_episodes=[])))
            row=native_lab_catalog(root)['runs'][0]
            self.assertEqual(row['name'],'native-plan-campaign-test/final-execution')
            self.assertEqual(row['proposal_origin'],'model authored');self.assertFalse(row['rehearsal_requested'])
            self.assertEqual(row['model_rationale'],'Proceed after releasing external support.');self.assertEqual(row['scientific_plan'],plan)

    def test_session_history_keeps_budget_failure_separate_and_binds_audit(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);owner=root/'reports/native-session-test';base=owner/'session/physical';base.mkdir(parents=True)
            episodes=[dict(id=0,epoch=0,requested_commands=[{'action':'accept_result'}],terminal_evaluation=dict(
                status='budget_exhausted',scientifically_valid=None,operational_success=False,reward=0.,termination_reason='command_budget')),
                dict(id=0,epoch=1,requested_commands=[],terminal_evaluation=dict(status='science_completed',scientifically_valid=True,operational_success=True,reward=1.))]
            raw=json.dumps(dict(status='evaluated',requested_stage='balance',num_envs=1,
                operations_completed=False,worlds=[dict(id=0,epoch=1)],completed_episodes=episodes,
                scientific_valid_episodes=1,scientific_invalid_episodes=0,scientific_unscored_episodes=1)).encode()
            (base/'qualification.json').write_bytes(raw)
            (owner/'session-audit.json').write_text(json.dumps(dict(status='qualified_with_truncations',checks=[{}],input_sha256={'session/physical/qualification.json':hashlib.sha256(raw).hexdigest()})))
            row=native_lab_catalog(root)['runs'][0]
            self.assertEqual(row['name'],'native-session-test/session')
            self.assertFalse(row['operations_completed']);self.assertEqual(row['session_summary']['unscored'],1)
            self.assertEqual([e['reward'] for e in row['worlds'][0]['episode_history']],[0.,1.])
            self.assertTrue(row['campaign_audit']['bound_to_inputs'])
            (base/'qualification.json').write_bytes(raw+b'\n')
            self.assertFalse(native_lab_catalog(root)['runs'][0]['campaign_audit']['bound_to_inputs'])

    def test_independent_audit_is_bound_to_exact_qualification_and_sources(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);base=root/'reports/native-labs-bound';base.mkdir(parents=True)
            (base/'controller.py').write_bytes(b'executed source')
            raw=json.dumps(dict(status='passed',requested_stage='workflow',source_sha256={
                'controller.py':hashlib.sha256(b'executed source').hexdigest()})).encode()
            (base/'qualification.json').write_bytes(raw)
            (base/'native-audit.json').write_text(json.dumps(dict(status='passed',qualification_sha256=hashlib.sha256(raw).hexdigest())))
            self.assertTrue(native_lab_catalog(root)['runs'][0]['independent_audit']['bound_to_qualification'])
            (base/'controller.py').write_bytes(b'changed source')
            self.assertFalse(native_lab_catalog(root)['runs'][0]['independent_audit']['bound_to_qualification'])
            (base/'controller.py').write_bytes(b'executed source');(base/'qualification.json').write_bytes(raw+b'\n')
            self.assertFalse(native_lab_catalog(root)['runs'][0]['independent_audit']['bound_to_qualification'])
    def test_nested_rehearsal_and_model_decision_are_observable(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);base=root/'reports/native-rehearsal-test/final-execution';base.mkdir(parents=True)
            (base.parent/'campaign.json').write_text(json.dumps(dict(model_rationale='Need a fresh mass',proposal_origin='supplied')))
            (base/'qualification.json').write_text(json.dumps(dict(status='evaluated',requested_stage='workflow',
                operations_completed=True,worlds=[dict(id=0,operations_completed=True,scientific_evaluation=dict(scientifically_valid=False))])))
            row=native_lab_catalog(root)['runs'][0]
            self.assertEqual(row['model_rationale'],'Need a fresh mass')
            self.assertFalse(row['workflow_qualified']);self.assertTrue(row['operations_completed'])

    def test_initial_model_plan_and_decision_to_skip_rehearsal_remain_visible(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);base=root/'reports/native-autonomous-test/final-execution';base.mkdir(parents=True)
            (base.parent/'campaign.json').write_text(json.dumps(dict(proposal_origin='model authored',rehearsal_requested=False)))
            planning=base.parent/'initial-planning';planning.mkdir()
            (planning/'planning.json').write_text(json.dumps(dict(decision=dict(rationale='Choose direct execution.'))))
            (base/'qualification.json').write_text(json.dumps(dict(status='failed',requested_stage='workflow')))
            row=native_lab_catalog(root)['runs'][0]
            self.assertEqual(row['model_decision_stage'],'initial planning')
            self.assertFalse(row['rehearsal_requested'])
            self.assertEqual(row['model_rationale'],'Choose direct execution.')
    def test_partial_and_unfinalized_keep_separate_status(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            for name,filename,data in (
                ('scene','qualification.json',dict(status='scene_passed',requested_stage='scene',num_envs=2)),
                ('running','scene.json',dict(status='running',requested_stage='workflow',num_envs=2))):
                base=root/'reports'/('native-labs-'+name);base.mkdir(parents=True)
                (base/filename).write_text(json.dumps(data))
                (base/'station-network.json').write_text('{}')
            rows={r['name']:r for r in native_lab_catalog(root)['runs']}
            self.assertFalse(rows['native-labs-scene']['workflow_qualified'])
            self.assertTrue(rows['native-labs-scene']['finalized'])
            self.assertEqual(rows['native-labs-running']['status'],'unfinalized')
            self.assertEqual(facility_catalog(root)['runs'],[])

    def test_failure_and_world_images_are_preserved(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);base=root/'reports/native-labs-test';base.mkdir(parents=True)
            (base/'qualification.json').write_text(json.dumps(dict(status='failed',requested_stage='workflow',error='undocking failed',
                worlds=[dict(id=i,status='running') for i in range(2)])))
            for i in range(2):
                d=base/f'world-{i}';d.mkdir();(d/'live-frame.png').write_bytes(b'frame')
            row=native_lab_catalog(root)['runs'][0]
            self.assertEqual(row['status'],'failed');self.assertEqual(row['error'],'undocking failed')
            self.assertEqual([f['world'] for f in row['frames']],[0,1])
            self.assertEqual(len({f['path'] for f in row['frames']}),2)

    def test_partial_json_does_not_break_observer(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);base=root/'reports/native-labs-test';base.mkdir(parents=True)
            (base/'qualification.json').write_text('{')
            self.assertEqual(native_lab_catalog(root)['runs'],[])

    def test_software_regression_is_not_a_physical_laboratory(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);base=root/'reports/native-labs-software-test';base.mkdir(parents=True)
            (base/'qualification.json').write_text(json.dumps(dict(status='passed',test_count=221)))
            self.assertEqual(native_lab_catalog(root)['runs'],[])

"""Synthetic strict contract-owner fixtures, no real process/model launch."""
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from labenv.cfps_actor_contract_v1 import V1,V2
from labenv.cfps_contract_audit_v1 import audit_campaign,token_command
from labenv.cfps_contract_terminal_v1 import assess_terminal,campaign_command,owner_checks,review_command
from labenv.cfps_runtime_binding_v2 import prepare_profile,supervisor_command
from labenv.cfps_structured_terminal_v2 import owner_checks as legacy_owner_checks
from tests import test_cfps_structured_terminal_v1 as receipts
from tests import test_cfps_contract_agent_v1 as wires

ROOT=Path(__file__).resolve().parents[1]


def receipt(campaign,owner,profile,contract=V2):
    value=receipts.receipt_fixture(campaign,owner)
    value['design']['actor_contract']=contract
    child=campaign_command(campaign,value['design']['model_service'],profile,actor_contract=contract)
    outer=supervisor_command(owner,child,profile)
    value['launch']['jobs'][0]['command']=outer
    value['life']['command']=child
    value['proof']['launch']=receipts.snap(value['launch'])
    live=value['proof']['child_owner']['record'];live['command']=child
    value['proof']['child_owner']=receipts.snap(live)
    value['proof']['supervisor']['command']=outer;value['proof']['child']['command']=child
    for row,role in [(value['proof']['supervisor'],'supervisor'),(value['proof']['child'],'actor'),
                     (value['token_proof']['child'],'token')]:
        binding=profile['roles'][role]
        row['runtime']=dict(role=role,executable=binding['resolved_executable'],executable_sha256=binding['sha256'],
            environment=deepcopy(profile['environment']),stat_before=row['stat_before'],stat_after=row['stat_after'])
    return value


class CFPSContractTerminalTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.profile=prepare_profile()

    def test_canonical_new_entry_contract_and_real_token_runtime_are_distinct(self):
        campaign=ROOT/'reports/UNIT-CONTRACT-CAMPAIGN';owner=ROOT/'reports/UNIT-CONTRACT-OWNER/launch.json'
        value=receipt(campaign,owner,self.profile)
        child=value['life']['command']
        self.assertIn(str(ROOT/'scripts/run_cfps_contract_agent_v1.py'),child)
        self.assertEqual(child[child.index('--actor-contract')+1],V2)
        self.assertEqual(value['token_life']['command'],token_command(campaign,value['design']['model_service']))
        self.assertNotEqual(child[0],value['token_life']['command'][0])
        self.assertTrue(owner_checks(**value,profile=self.profile,campaign=campaign,owner_record=owner)['passed'])
        self.assertFalse(legacy_owner_checks(**value,profile=self.profile,campaign=campaign,owner_record=owner)['passed'])
        review=review_command(campaign,owner,ROOT/'reports/UNIT-R',ROOT/'reports/UNIT-P.json',self.profile,actor_contract=V2)
        self.assertEqual(review[review.index('--actor-contract')+1],V2)
        self.assertIn(str(ROOT/'scripts/review_cfps_contract_terminal_v1.py'),review)

    def test_exact_contract_generation_runtime_receipt_and_lifetime_are_not_substitutable(self):
        campaign=ROOT/'reports/UNIT-CONTRACT-CAMPAIGN';owner=ROOT/'reports/UNIT-CONTRACT-OWNER/launch.json'
        original=receipt(campaign,owner,self.profile)
        for mutation in ('contract','entry','service','ticks','ppid','runtime','interrupted','forced','outlives','owner'):
            value=deepcopy(original)
            if mutation=='contract':value['design']['actor_contract']=V1
            elif mutation=='entry':value['life']['command'][4]=str(ROOT/'scripts/run_cfps_structured_agent_v1.py')
            elif mutation=='service':value['design']['model_service']=str(ROOT/'reports/OTHER')
            elif mutation=='ticks':value['life']['owned_start_ticks']+=1
            elif mutation=='ppid':value['proof']['child']['stat_after']=receipts.stat(42002,999,1002)
            elif mutation=='runtime':value['token_proof']['child']['runtime']['environment']['CUDA_VISIBLE_DEVICES']='0'
            elif mutation=='interrupted':value['life']['interruption_signal']=2
            elif mutation=='forced':value['token_life']['forced_kill']=True
            elif mutation=='outlives':value['token_life']['finished_utc']='2026-10-24T00:05:00+00:00'
            else:value['proof']['child_owner']['sha256']='wrong'
            with self.subTest(mutation=mutation):
                self.assertFalse(owner_checks(**value,profile=self.profile,campaign=campaign,owner_record=owner)['passed'])

    def test_legacy_reason_contract_remains_explicitly_selectable_without_fallback(self):
        campaign=ROOT/'reports/UNIT-CONTRACT-CAMPAIGN';owner=ROOT/'reports/UNIT-CONTRACT-OWNER/launch.json'
        value=receipt(campaign,owner,self.profile,V1)
        self.assertTrue(owner_checks(**value,profile=self.profile,campaign=campaign,owner_record=owner)['passed'])
        with self.assertRaises(ValueError):campaign_command(campaign,ROOT/'reports/S',self.profile,actor_contract='future')

    def test_full_composition_currentness_contract_and_worker_cleanup_fail_closed(self):
        with tempfile.TemporaryDirectory(prefix='UNIT-cfps-contract-owner-',dir=ROOT/'reports') as name:
            directory=Path(name);campaign=directory/'campaign';campaign.mkdir()
            wires.whole_fixture(campaign)
            owner=directory/'owner/launch.json';value=receipt(campaign,owner,self.profile)
            def write(path,data):
                path.parent.mkdir(parents=True,exist_ok=True);path.write_text(json.dumps(data,indent=2)+'\n')
            run=wires.read(campaign,'run.json');run['coordinator_pid']=42002
            design=wires.read(campaign,'design.json');design['model_service']=value['design']['model_service']
            write(campaign/'design.json',design)
            run['design_sha256']=hashlib.sha256((campaign/'design.json').read_bytes()).hexdigest()
            extras=['labenv/cfps_runtime_binding_v2.py','labenv/cfps_structured_terminal_v2.py',
                'scripts/review_cfps_structured_terminal_v2.py','scripts/prepare_cfps_runtime_profile_v2.py',
                'labenv/cfps_structured_terminal_v1.py','labenv/contact_acquisition_baseline_v1.py',
                'labenv/contact_protocol_assessment_v1.py','labenv/owned_job_dependency.py']
            current=directory/'UNIT-current-source.txt';current.write_text('original synthetic fixture')
            extras.append(str(current.relative_to(ROOT)))
            token=wires.read(campaign,'token-review/qualification.json')
            for relative in extras:
                raw=(ROOT/relative).read_bytes();digest=hashlib.sha256(raw).hexdigest();run['source_sha256'][relative]=digest
                for prefix in ('frozen','token-review/sources'):
                    target=campaign/prefix/relative;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(raw)
                token['input_sha256']['sources/'+relative]=digest
            write(campaign/'run.json',run);write(campaign/'token-review/qualification.json',token)
            write(campaign/'token-command/owner.json',value['token_life'])
            profile_path=directory/'profile.json';write(profile_path,self.profile)
            value['launch']['runtime_binding']=dict(path=str(profile_path),sha256=hashlib.sha256(profile_path.read_bytes()).hexdigest())
            value['proof']['launch']=receipts.snap(value['launch'])
            write(owner,value['launch']);write(owner.parent/'command/owner.json',value['life'])
            base=audit_campaign(campaign);self.assertTrue(base['execution_integrity_passed'],base)
            write(campaign/'qualification.json',base)
            reviewer=receipts.observed(42004,42000,1004,review_command(campaign,owner,directory/'review',profile_path,self.profile,actor_contract=V2))
            role=self.profile['roles']['reviewer']
            reviewer['runtime']=dict(role='reviewer',executable=role['resolved_executable'],executable_sha256=role['sha256'],
                environment=deepcopy(self.profile['environment']),stat_before=reviewer['stat_before'],stat_after=reviewer['stat_after'])
            def assess(contract=V2):
                return assess_terminal(campaign,owner,value['proof'],value['token_proof'],profile_path,reviewer,actor_contract=contract)
            with patch('labenv.cfps_contract_terminal_v1.active_generation',return_value=False):
                result=assess()
                self.assertTrue(result['execution_integrity_passed'],result)
                self.assertFalse(result['recorded_source_recommendation_completed'])
                self.assertTrue(result['terminal_supervisor_qualified'])
                self.assertFalse(result['legacy_mixed_outer_canonical_qualified'])
                self.assertFalse(assess(V1)['execution_integrity_passed'])
                current.write_text('changed synthetic fixture')
                failed=assess();self.assertFalse(failed['execution_integrity_passed'])
                self.assertFalse(failed['assessment']['execution_integrity_passed'])
                current.write_text('original synthetic fixture')
            with patch('labenv.cfps_contract_terminal_v1.active_generation',return_value=True):
                self.assertFalse(assess()['terminal_supervisor_qualified'])


if __name__=='__main__':unittest.main()

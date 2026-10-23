"""Cross-stage failures must not become rehearsal benefit or valid final science."""
from copy import deepcopy
from pathlib import Path
import sys
import unittest

from labenv.program_campaign_audit import audit,digest,link_phases

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'scripts'))
from watch_program_rehearsal_evidence import ready


def fixture():
    initial=dict(schema_version='scientific-program-1',entry='weigh',max_steps=2,max_commands=1,nodes=dict(weigh=dict(kind='command',command=dict(action='weigh'),next='stop'),stop=dict(kind='stop')))
    final=deepcopy(initial);final['nodes']['weigh']['command']=dict(action='inspect_support')
    agent=dict(status='finalized',initial_program=initial,final_program=final,final_program_sha256=digest(final),rehearsals=[dict(profile='broad_alignment',program_sha256=digest(initial),decision=0)],
        decisions=[dict(selected=dict(tool='rehearse_program'),public_result=dict(status='new_physical_records_available')),
            dict(selected=dict(tool='read_rehearsal_record'),public_result=dict(status='public_record_read')),
            dict(selected=dict(tool='revise_program'),public_result=dict(status='replaced')),
            dict(selected=dict(tool='execute_final'))])
    records={};phases=[]
    for name,program,valid in [('rehearsal-000',initial,2),('final-execution',final,4)]:
        assessment=dict(execution_integrity_passed=True,scientific_valid_episodes=valid,scientific_invalid_episodes=4-valid,scientific_unscored_episodes=0)
        body=dict(all_episodes_terminal=True,num_envs=4,episodes_per_world=1,completed_episodes=[dict(id=i)for i in range(4)],steps=100)
        records[name]=dict(program=program,assessment=assessment,physical=body)
        phases.append(dict(name=name,role='evaluation'if name=='final-execution'else'development_rehearsal',status='completed',physical_execution_qualified=True,
            program_sha256=digest(program),physics_steps=100,**{k:v for k,v in assessment.items()if k.startswith('scientific_')}))
    campaign=dict(final_program_sha256=digest(final),phases=phases)
    prefix=dict(execution_integrity_passed=True,finalization_requested=True,completed_rehearsals_verified=['rehearsal-000'])
    return campaign,agent,prefix,records


class CampaignAuditTests(unittest.TestCase):
    def test_even_valid_revision_and_transfer_are_not_comparative_benefit(self):
        result=link_phases(*fixture())
        self.assertTrue(result['execution_integrity_passed']);self.assertTrue(result['scientific_success_qualified'])
        self.assertTrue(result['fresh_rehearsals_qualified']);self.assertTrue(result['record_inspection_preceded_revision'])
        self.assertEqual(result['shared_physics_steps'],200)
        self.assertFalse(result['comparative_rehearsal_benefit_established']);self.assertFalse(result['mechanistic_diagnosis_qualified']);self.assertFalse(result['empirically_validated'])

    def test_scientifically_invalid_final_transfer_keeps_physical_completion(self):
        campaign,agent,prefix,records=fixture();counts=dict(scientific_valid_episodes=2,scientific_invalid_episodes=2,scientific_unscored_episodes=0)
        campaign['phases'][-1].update(counts);records['final-execution']['assessment'].update(counts)
        result=link_phases(campaign,agent,prefix,records)
        self.assertTrue(result['execution_integrity_passed']);self.assertFalse(result['scientific_success_qualified']);self.assertEqual(result['final_scientific_invalid'],2)

    def test_unscored_termination_is_not_a_scientifically_invalid_or_valid_result(self):
        campaign,agent,prefix,records=fixture();counts=dict(scientific_valid_episodes=0,scientific_invalid_episodes=0,scientific_unscored_episodes=4)
        campaign['phases'][-1].update(counts);records['final-execution']['assessment'].update(counts)
        result=link_phases(campaign,agent,prefix,records)
        self.assertTrue(result['final_transfer_qualified']);self.assertFalse(result['scientific_success_qualified']);self.assertEqual(result['final_scientific_unscored'],4)

    def test_changed_graph_and_valid_final_do_not_imply_inspection_preceded_revision(self):
        campaign,agent,prefix,records=fixture();agent['decisions'][1]['public_result']=dict(status='refused')
        result=link_phases(campaign,agent,prefix,records)
        self.assertTrue(result['program_changed']);self.assertFalse(result['record_inspection_preceded_revision'])

    def test_wrong_phase_role_graph_world_identity_or_counter_is_rejected(self):
        for change in('role','graph','world','counter','prefix','cost'):
            c,a,p,r=fixture()
            if change=='role':c['phases'][0]['role']='evaluation'
            elif change=='graph':r['final-execution']['program']=deepcopy(a['initial_program'])
            elif change=='world':r['final-execution']['physical']['completed_episodes'][3]['id']=0
            elif change=='counter':c['phases'][-1]['scientific_valid_episodes']=3
            elif change=='prefix':p['completed_rehearsals_verified']=[]
            else:c['phases'][-1]['physics_steps']=101
            self.assertFalse(link_phases(c,a,p,r)['execution_integrity_passed'],change)

    def test_finalization_must_be_explicit_and_independently_replayed(self):
        for change in(dict(finalization_requested=False),dict(execution_integrity_passed=False)):
            c,a,p,r=fixture();p.update(change);self.assertFalse(link_phases(c,a,p,r)['final_transfer_qualified'])

    def test_actual_request_only_prefix_cannot_qualify_a_full_campaign(self):
        result=audit(ROOT/'reports/program-rehearsal-campaign-001',ROOT,ROOT/'reports/program-rehearsal-prefix-002',ROOT/'reports/development-owned-qualification-039')
        self.assertFalse(result['execution_integrity_passed']);self.assertFalse(result['scientific_success_qualified']);self.assertFalse(result['comparative_rehearsal_benefit_established'])

    def test_capture_waits_for_actual_completed_selected_calls(self):
        self.assertFalse(ready(dict(decisions=[])))
        row=dict(selected=dict(tool='execute_final'),calls=[dict(status='completed'),dict(status='requesting')])
        self.assertFalse(ready(dict(decisions=[row])))
        row['calls'][1]['status']='completed';self.assertTrue(ready(dict(decisions=[row])))
        del row['selected'];self.assertFalse(ready(dict(decisions=[row])))


if __name__=='__main__':unittest.main()

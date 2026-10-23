from copy import deepcopy
from pathlib import Path
import tempfile
import unittest

from labenv.scientific_program import run_program
from labenv.scientific_program_audit import audit_trace
from tests.test_scientific_program import PublicClient,program


class RecordingClient(PublicClient):
    def __init__(self,force=.05):super().__init__(force);self.trace=dict(world=0,events=[])
    def reset(self):
        obs,info=super().reset();self.trace['events'].append(dict(kind='reset',observation=deepcopy(obs)));return obs,info
    def step(self,command):
        before=deepcopy(self.obs);result=super().step(command)
        row=dict(kind='action',status='completed',observation=before,command=deepcopy(command),next_observation=deepcopy(result[0]))
        if result[2]or result[3]:row['terminal_evaluation']=deepcopy(result[4]['terminal_evaluation'])
        self.trace['events'].append(row);return result


class ProgramAuditTests(unittest.TestCase):
    def sample(self,force=.05,p=None):
        p=p or program();client=RecordingClient(force)
        with tempfile.TemporaryDirectory()as tmp:journal=run_program(client,p,Path(tmp)/'program.json')
        return p,journal,client.trace,journal['terminal_evaluation']

    def test_actual_driver_trace_replays_both_observation_branches(self):
        for force in (0.,.05):
            result=audit_trace(*self.sample(force));self.assertTrue(result['causal_integrity_passed'])
            self.assertFalse(result['physical_qualification']);self.assertFalse(result['scientific_validity_derived'])

    def test_fabricated_branch_reading_or_result_is_rejected(self):
        for key,value in [('result',False),('reading',dict(field='external_support_sensor.force_N',unit='N',available=True,reason=None,source_index=1,value=0.))]:
            p,journal,client,terminal=self.sample();journal['nodes'][0][key]=value
            self.assertFalse(audit_trace(p,journal,client,terminal)['causal_integrity_passed'])

    def test_actual_request_substitution_or_extra_action_is_rejected(self):
        for mode in ('substitution','extra'):
            p,journal,client,terminal=self.sample()
            if mode=='substitution':client['events'][1]['command']=dict(action='accept_result')
            else:client['events'].append(deepcopy(client['events'][1]))
            self.assertFalse(audit_trace(p,journal,client,terminal)['causal_integrity_passed'])

    def test_stale_read_refusal_is_preserved_without_science_upgrade(self):
        p=program();p['entry']='withdraw';p['nodes']['withdraw']['next']='check'
        result=audit_trace(*self.sample(p=p));self.assertTrue(result['causal_integrity_passed']);self.assertFalse(result['physical_qualification'])

    def test_nodes_after_stop_are_not_silently_ignored(self):
        p=program();p['entry']='end';p,journal,client,terminal=self.sample(p=p)
        journal['nodes'].append(deepcopy(journal['nodes'][0]));self.assertFalse(audit_trace(p,journal,client,terminal)['causal_integrity_passed'])


if __name__=='__main__':unittest.main()

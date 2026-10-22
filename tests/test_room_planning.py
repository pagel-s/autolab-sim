"""Public scientific agency boundaries; no simulator/model dependency."""
from copy import deepcopy
import json
from pathlib import Path
import unittest
from labenv.room_planning import public_task,planning_messages,parse_decision,query_plan
from labenv.room_plan_campaign_audit import task_outcomes

ROOT=Path(__file__).resolve().parents[1]


class RoomPlanningTests(unittest.TestCase):
    def setUp(self):
        self.task=public_task(json.loads((ROOT/'reports/native-detailed-room-template-003/station-network.json').read_text()))
        self.plan=dict(schema_version='native-scientific-plan-1',commands=[dict(action='accept_result')])
        self.decision=dict(rationale='An incomplete experiment should be refused.',request_rehearsal=True,plan=self.plan)

    def test_public_task_independent_of_hidden_mass_case_and_layout_coordinates(self):
        network=json.loads((ROOT/'reports/native-detailed-room-template-003/station-network.json').read_text())
        network['stations'][0]['sample_position_m']=[999,999,999]
        network['spatial_architectures'][0]['solid_density_kg_m3']=1234
        self.assertEqual(public_task(network),self.task)

    def test_unsafe_plan_is_not_repaired_or_rehearsal_forced(self):
        parsed,normalization=parse_decision(json.dumps(self.decision))
        self.assertEqual(parsed,self.decision);self.assertIsNone(normalization)
        self.decision['request_rehearsal']=False
        self.assertFalse(parse_decision(json.dumps(self.decision))[0]['request_rehearsal'])

    def test_only_container_normalization_no_command_substitution(self):
        self.decision['plan']=deepcopy(self.plan['commands'])
        parsed,normalization=parse_decision(json.dumps(self.decision))
        self.assertEqual(parsed['plan'],self.plan);self.assertEqual(normalization,'bare_command_array_to_versioned_container_only')
        self.decision['plan']=[dict(action='elastic_test',force_N=-30),dict(action='accept_result')]
        with self.assertRaises(ValueError):parse_decision(json.dumps(self.decision))

    def test_failed_inference_preserved_without_retry(self):
        calls=[]
        class Model:
            count=0
            def infer(self,*args,**kwargs):self.count+=1;return dict(text='invalid JSON')
        model=Model()
        with self.assertRaises(ValueError):query_plan(model,planning_messages(self.task),on_call=lambda rows:calls.extend(rows))
        self.assertEqual(model.count,1);self.assertEqual(calls[0]['inference']['text'],'invalid JSON')

    def test_revision_cannot_receive_private_evaluator_fields_or_worker_failure(self):
        public=dict(schema_version='native-rehearsal-evidence-4',worlds=[],execution_error=None)
        planning_messages(self.task,public,self.plan)
        for key,value in [('scientifically_valid',True),('execution_error','native worker failed')]:
            bad={**public,key:value}
            with self.assertRaises(ValueError):planning_messages(self.task,bad,self.plan)

    def test_valid_measurement_at_wrong_strain_does_not_satisfy_task(self):
        episode=dict(id=0,terminal_evaluation=dict(scientifically_valid=True),events=[
            dict(outcome='assay_submitted',job_id='j',parameters=dict(max_strain=.05)),dict(outcome='assay',job_id='j')])
        self.assertFalse(task_outcomes(dict(completed_episodes=[episode]),.08)[0]['task_valid'])
        episode['events'][0]['parameters']['max_strain']=.08
        self.assertTrue(task_outcomes(dict(completed_episodes=[episode]),.08)[0]['task_valid'])


if __name__=='__main__':unittest.main()

from copy import deepcopy
import json
from pathlib import Path
import tempfile
import unittest

from labenv.scientific_program import validate_program,read_field,evaluate_condition,run_program


def observation(force=.05):
    return dict(id=0,revision=1,status='awaiting_action',commands=[],observations=[dict(type='episode',epoch=0,command_budget=20),
        dict(type='external_support_sensor',force_N=force,revision=0),
        dict(type='instrument_state',mass_current=False,assay_current=False,support_revision=0)])


def program():
    return dict(schema_version='scientific-program-1',entry='check',max_steps=20,max_commands=10,nodes={
        'check':dict(kind='branch',condition=dict(field='external_support_sensor.force_N',operator='gt',value=.005,unit='N'),if_true='withdraw',if_false='weigh'),
        'withdraw':dict(kind='command',command=dict(action='withdraw_support'),next='weigh'),
        'weigh':dict(kind='command',command=dict(action='weigh'),next='accept'),
        'accept':dict(kind='command',command=dict(action='accept_result'),next='end'),
        'end':dict(kind='stop')})


class PublicClient:
    """Transport fixture only; no simulated physical/scientific result is inferred."""
    world=0
    def __init__(self,force=.05):self.obs=observation(force);self.commands=[];self.aborts=[]
    def reset(self):return deepcopy(self.obs),dict(epoch=0)
    def step(self,command):
        self.commands.append(deepcopy(command));self.obs['commands'].append(deepcopy(command));self.obs['revision']+=1
        state=self.obs['observations'][-1]
        if command['action']=='withdraw_support':state['support_revision']+=1;state['mass_current']=False
        terminal=command['action']=='accept_result'
        if terminal:self.obs['status']='archived'
        return deepcopy(self.obs),0.,terminal,False,dict(terminal_evaluation=dict(world=0,epoch=0,fixture_only=True))if terminal else dict(epoch=0)
    def abort(self,reason):self.aborts.append(reason);return dict(world=0,epoch=0,fixture_only=True,reason=reason)


class ProgramContractTests(unittest.TestCase):
    def test_no_prescribed_diagnosis_or_automatic_acceptance_is_required(self):
        p=dict(schema_version='scientific-program-1',entry='stop',max_steps=1,max_commands=1,nodes={'stop':dict(kind='stop')})
        self.assertEqual(validate_program(p),p)
        p['nodes']['stop']=dict(kind='command',command=dict(action='accept_result'),next='stop')
        self.assertEqual(validate_program(p),p)

    def test_private_fields_bad_units_and_executable_values_are_refused(self):
        for condition in [dict(field='terminal_evaluation.reward',operator='gt',value=0.,unit='N'),
            dict(field='external_support_sensor.force_N',operator='gt',value=.005,unit='kg'),
            dict(field='external_support_sensor.force_N',operator='gt',value='__import__("os")',unit='N'),
            dict(field='instrument_state.mass_current',operator='eq',value=1,unit='boolean')]:
            p=program();p['nodes']['check']['condition']=condition
            with self.subTest(condition=condition),self.assertRaises(ValueError):validate_program(p)

    def test_all_edges_and_limits_are_validated_without_repair(self):
        for mutate in [lambda p:p.__setitem__('max_steps',0),lambda p:p.__setitem__('entry',[]),
            lambda p:p['nodes']['check'].__setitem__('if_false','missing')]:
            p=program();mutate(p)
            with self.assertRaises(ValueError):validate_program(p)

    def test_missing_or_stale_measurement_is_not_a_numeric_zero(self):
        obs=observation();obs['observations'][-1]['support_revision']=1
        reading=read_field(obs,'external_support_sensor.force_N');self.assertFalse(reading['available'])
        available=dict(field='external_support_sensor.force_N',operator='available')
        self.assertFalse(evaluate_condition(available,obs)[0])
        with self.assertRaises(ValueError):evaluate_condition(program()['nodes']['check']['condition'],obs)

    def test_operationally_current_mass_is_not_scored_as_scientifically_valid(self):
        obs=observation();obs['observations'].insert(-1,dict(type='balance',mass_kg=.003,revision=0));obs['observations'][-1]['mass_current']=True
        reading=read_field(obs,'balance.mass_kg');self.assertTrue(reading['available']);self.assertEqual(reading['value'],.003)
        self.assertNotIn('scientifically_valid',reading)

    def test_latest_command_refusal_remains_observable(self):
        obs=observation();obs['observations'].extend([dict(type='command_result',status='completed',reason=None),dict(type='command_result',status='refused',reason='wrong_port')])
        result,reading=evaluate_condition(dict(field='command_result.status',operator='eq',value='refused',unit='status'),obs)
        self.assertTrue(result);self.assertEqual(reading['source_index'],len(obs['observations'])-1)


class ProgramExecutionTests(unittest.TestCase):
    def execute(self,client,p):
        with tempfile.TemporaryDirectory()as tmp:return run_program(client,p,Path(tmp)/'program.json')

    def test_observations_change_the_delivered_branch_without_command_insertion(self):
        for force,expected in [(0.,['weigh','accept_result']),(.05,['withdraw_support','weigh','accept_result'])]:
            client=PublicClient(force);result=self.execute(client,program())
            self.assertEqual([c['action']for c in client.commands],expected)
            self.assertEqual(result['status'],'terminal');self.assertFalse(result['physical_qualification'])
            self.assertFalse(result['scientific_validity_claimed']);self.assertEqual(result['commands_attempted'],len(expected))

    def test_stop_and_missing_condition_abort_only_this_world_without_a_recipe(self):
        p=program();p['entry']='end';client=PublicClient();result=self.execute(client,p)
        self.assertEqual(client.commands,[]);self.assertEqual(client.aborts,['program_stopped_before_terminal']);self.assertEqual(result['status'],'policy_error')
        client=PublicClient();client.obs['observations']=[r for r in client.obs['observations']if r['type']!='external_support_sensor']
        result=self.execute(client,program());self.assertEqual(client.commands,[]);self.assertEqual(client.aborts,['program_condition_unavailable'])

    def test_stale_condition_after_an_intervention_is_not_silently_reused(self):
        p=program();p['entry']='withdraw';p['nodes']['withdraw']['next']='check';client=PublicClient()
        result=self.execute(client,p);self.assertEqual([c['action']for c in client.commands],['withdraw_support'])
        self.assertEqual(result['reason'],'program_condition_unavailable')

    def test_branch_loop_and_command_loop_exhaust_explicit_budgets(self):
        p=program();p['max_steps']=3;p['nodes']['check']['if_true']='check';client=PublicClient();result=self.execute(client,p)
        self.assertEqual(len(result['nodes']),3);self.assertEqual(client.aborts,['program_step_budget_exhausted'])
        p=program();p['entry']='weigh';p['max_commands']=1;p['nodes']['weigh']['next']='weigh';client=PublicClient();result=self.execute(client,p)
        self.assertEqual(len(client.commands),1);self.assertEqual(client.aborts,['program_command_budget_exhausted'])

    def test_cross_world_or_epoch_response_is_rejected(self):
        class WrongWorld(PublicClient):
            def step(self,command):
                result=list(super().step(command));result[0]['id']=1;return tuple(result)
        with self.assertRaises(ValueError):self.execute(WrongWorld(),program())

    def test_existing_journal_or_source_snapshot_is_not_overwritten(self):
        with tempfile.TemporaryDirectory()as tmp:
            output=Path(tmp)/'program.json';output.with_suffix('.source.py').write_text('original')
            with self.assertRaises(ValueError):run_program(PublicClient(),program(),output)
            self.assertEqual(output.with_suffix('.source.py').read_text(),'original')


if __name__=='__main__':unittest.main()

"""Public projections and real thread scheduling with explicit software clients.

These tests do not load Arena, accept an SDK license or simulate robot physics.
"""
from copy import deepcopy
import json
from pathlib import Path
from threading import Event
import unittest
import gymnasium as gym
import numpy as np

from labenv.room_gym import NativeRoomEnv,ConcurrentRoomBatch,action_contract,room_observation
from labenv.room_gym_policy import reference_action
from labenv.room_episode_policy import reference_command
from labenv.room_arena_audit import assess_delivery

ROOT=Path(__file__).resolve().parents[1]
PORTS=['preparation','measurement','compression','archive']


def public(world,epoch,commands=None):
    return dict(id=world,revision=1,status='awaiting_action',commands=commands or [],observations=[dict(type='episode',epoch=epoch,command_budget=12),
        dict(type='instrument_state',mass_current=False,assay_current=False,support_revision=0),dict(type='sample_location',station='measurement',custody='instrument')])


class Client:
    def __init__(self,world,*,terminal_on_reset=False):
        self.world=world;self.epoch=-1;self.commands=[];self.resets=[];self.terminal_on_reset=terminal_on_reset
        self.reset_hook=None;self.step_hook=None;self.closed=False;self.trace=[]
    def evaluation(self):
        invalid=self.world==1 and self.epoch==0
        return dict(world=self.world,epoch=self.epoch,reward=0. if invalid else 1.,terminated=True,truncated=False,
            operational_success=True,scientifically_valid=not invalid)
    def reset(self):
        self.epoch+=1;self.resets.append(self.epoch)
        if self.reset_hook:self.reset_hook(self.epoch)
        info=dict(epoch=self.epoch)
        if self.terminal_on_reset:info['terminal_evaluation']=dict(self.evaluation(),reward=0.,terminated=False,truncated=True,operational_success=False,scientifically_valid=None)
        observation=public(self.world,self.epoch);self.trace.append(dict(kind='reset',epoch=self.epoch,observation=observation,**({'terminal_evaluation':info['terminal_evaluation']} if 'terminal_evaluation'in info else {})))
        return observation,info
    def step(self,command):
        if self.step_hook:self.step_hook()
        self.commands.append((self.epoch,deepcopy(command)))
        observation=public(self.world,self.epoch,[command]);terminal=self.evaluation()
        self.trace.append(dict(kind='action',epoch=self.epoch,command=deepcopy(command),observation=public(self.world,self.epoch),next_observation=observation,terminal_evaluation=terminal))
        return observation,terminal['reward'],terminal['terminated'],terminal['truncated'],dict(epoch=self.epoch,terminal_evaluation=terminal)


class RoomGymTests(unittest.TestCase):
    def batch(self,clients,epochs=2):
        batch=ConcurrentRoomBatch([NativeRoomEnv(c,PORTS) for c in clients],epochs);self.addCleanup(batch.close);return batch

    def test_stationary_unmasked_actions_are_layout_order_independent(self):
        self.assertEqual(action_contract(PORTS),action_contract(list(reversed(PORTS))))
        c=Client(0);env=NativeRoomEnv(c,PORTS);env.reset()
        for command in (dict(action='accept_result'),dict(action='spatial_compression',strain=.25),dict(action='move_sample',destination='preparation')):
            env.step(env.contract['actions'].index(command));self.assertEqual(c.commands[-1][1],command)
        for action in (True,np.bool_(False),-1,99,1.2,'0'):
            with self.assertRaises(ValueError):env.command(action)

    def test_numeric_public_projection_matches_reference_on_actual_recorded_observations(self):
        base=ROOT/'reports/native-room-spatial-heterogeneous-001/session';network=json.loads((base/'frozen-worlds/world-0/station-network.json').read_text())
        observations=[e['observation'] for e in json.loads((base/'client-world-0.json').read_text())['events'] if e.get('kind')=='action']
        contract=action_contract(PORTS)
        for obs in observations:
            encoded=room_observation(obs,contract);self.assertEqual(contract['actions'][reference_action(encoded,contract)],reference_command(obs,network))
        corrupted=deepcopy(observations[0]);corrupted['true_mass_kg']=999
        with self.assertRaises(ValueError):room_observation(corrupted,contract)

    def test_nonfinite_observed_measurement_is_rejected_without_substitution(self):
        obs=public(0,0);obs['observations'][1]['mass_current']=True
        obs['observations'].append(dict(type='balance',mass_kg=float('inf'),revision=0))
        with self.assertRaises(ValueError):room_observation(obs,action_contract(PORTS))

    def test_unscored_none_survives_batched_info_after_a_boolean_scientific_result(self):
        clients=[Client(0),Client(1)];original=clients[1].evaluation
        clients[1].evaluation=lambda:dict(original(),scientifically_valid=None,operational_success=False,reward=0.,terminated=False,truncated=True)
        batch=self.batch(clients,epochs=1);batch.reset();_,_,terminated,truncated,info=batch.step(np.asarray([0,0],dtype=np.int64))
        scientific=info['final_info']['terminal_evaluation']['scientifically_valid']
        self.assertIs(scientific[0],True);self.assertIsNone(scientific[1]);self.assertTrue(info['final_info']['terminal_evaluation']['_scientifically_valid'].all())
        self.assertEqual(terminated.tolist(),[True,False]);self.assertEqual(truncated.tolist(),[False,True])
        self.assertEqual(batch.terminal_metrics()['unscored_rate'],.5);self.assertEqual(batch.terminal_metrics()['scientific_invalid_rate'],0.)

    def test_one_reset_can_finish_while_sibling_device_command_is_still_active(self):
        reset_seen=Event();sibling_started=Event();clients=[Client(0),Client(1)]
        def own_reset(epoch):
            if epoch==1:
                self.assertTrue(sibling_started.wait(3));reset_seen.set()
        def sibling_step():sibling_started.set();self.assertTrue(reset_seen.wait(3))
        clients[0].reset_hook=own_reset;clients[1].step_hook=sibling_step;batch=self.batch(clients);batch.configure_episode_limit(4);batch.reset()
        obs,reward,terminated,truncated,info=batch.step(np.asarray([3,3],dtype=np.int64))
        self.assertTrue(reset_seen.is_set());self.assertTrue(terminated.all());self.assertFalse(truncated.any())
        self.assertEqual(obs['progress'][:,0].tolist(),[1,1]);self.assertEqual(batch.reset_world_ids.tolist(),[0,1]);self.assertEqual(batch.completed_episode_count,2)
        self.assertIsInstance(batch,gym.vector.VectorEnv)
        self.assertEqual(info['final_info']['terminal_evaluation']['scientifically_valid'][1],False)
        self.assertEqual(info['final_obs'][0]['progress'][0],0)
        self.assertEqual(info['epoch'].tolist(),[1,1]);self.assertTrue(info['_final_obs'].all())
        self.assertTrue(batch.single_observation_space.contains(info['final_obs'][0]))
        self.assertNotIn('scientifically_valid',obs);self.assertNotIn('terminal_evaluation',obs)

    def test_completed_worlds_get_no_further_commands_or_policy_resets(self):
        clients=[Client(0),Client(1)];batch=self.batch(clients,epochs=1);batch.configure_episode_limit(2);batch.reset()
        batch.step(np.asarray([[3],[3]],dtype=np.int64));self.assertEqual(batch.reset_world_ids.tolist(),[])
        self.assertEqual(batch.completed_episode_count,2);obs,reward,terminated,truncated,_=batch.step(np.asarray([0,0],dtype=np.int64))
        self.assertEqual([len(c.commands) for c in clients],[1,1]);self.assertEqual(obs['active'].tolist(),[0,0]);self.assertFalse(terminated.any());self.assertTrue((reward==0).all())
        metrics=batch.terminal_metrics();self.assertEqual(metrics['operational_success_rate'],1.);self.assertEqual(metrics['scientific_valid_rate'],.5);self.assertEqual(metrics['scientific_invalid_rate'],.5)

    def test_all_action_syntax_is_validated_before_any_world_is_mutated(self):
        clients=[Client(0),Client(1)];batch=self.batch(clients);batch.reset()
        for actions in ([3.,3.],np.asarray([True,False]),np.asarray([3,999]),np.asarray([3])):
            with self.assertRaises(ValueError):batch.step(actions)
        self.assertFalse(any(c.commands for c in clients));self.assertEqual(batch.completed_episode_count,0)

    def test_capacity_and_lifetime_are_not_silently_reauthored(self):
        clients=[Client(0),Client(1)];batch=self.batch(clients)
        with self.assertRaises(ValueError):batch.configure_episode_limit(3)
        self.assertFalse(any(c.resets for c in clients));batch.configure_episode_limit(4);batch.reset()
        with self.assertRaises(ValueError):batch.reset()
        batch.close();self.assertFalse(any(c.closed for c in clients))
        with self.assertRaises(ValueError):batch.step(np.asarray([0,0]))

    def test_terminal_before_first_action_is_retained_without_inventing_commands(self):
        clients=[Client(0,terminal_on_reset=True),Client(1,terminal_on_reset=True)];batch=self.batch(clients);batch.configure_episode_limit(4)
        obs,_=batch.reset();self.assertEqual(batch.completed_episode_count,4);self.assertEqual(obs['active'].tolist(),[0,0])
        self.assertFalse(any(c.commands for c in clients));self.assertEqual(batch.terminal_metrics()['unscored_rate'],1.)

    def test_cross_world_terminal_substitution_is_refused(self):
        client=Client(0);batch=self.batch([client],epochs=1);batch.reset();original=client.evaluation
        client.evaluation=lambda:{**original(),'world':1}
        with self.assertRaises(ValueError):batch.step(np.asarray([3],dtype=np.int64))
        self.assertEqual(batch.completed_episode_count,0)

    def test_native_terminal_flags_and_reward_cannot_be_relabelled_by_adapter(self):
        client=Client(0);batch=self.batch([client],epochs=1);batch.reset();original=client.step
        def substituted(command):
            observation,reward,terminated,truncated,info=original(command)
            return observation,0.,terminated,truncated,info
        client.step=substituted
        with self.assertRaises(ValueError):batch.step(np.asarray([0],dtype=np.int64))
        self.assertEqual(batch.completed_episode_count,0)

    def test_delivery_audit_rejects_changed_actions_contexts_and_reset_notifications(self):
        clients=[Client(0),Client(1)];batch=self.batch(clients,epochs=1);batch.reset();batch.step(np.asarray([0,0],dtype=np.int64))
        fixture=dict(schema_version='native-room-batch-1',contract=batch.contract,events=deepcopy(batch._events),terminal_evaluations=deepcopy(batch._terminals))
        policy=dict(decisions=[[dict(world=i,epoch=0,action=0,command=dict(action='weigh')) for i in range(2)]],reset_events=[None])
        traces={i:dict(events=c.trace) for i,c in enumerate(clients)}
        self.assertTrue(all(c['passed'] for c in assess_delivery(fixture,policy,traces,PORTS,refusal_control=False)))
        changed=deepcopy(fixture);next(e for e in changed['events'] if e['kind']=='action')['command']=dict(action='accept_result')
        self.assertFalse(all(c['passed'] for c in assess_delivery(changed,policy,traces,PORTS,refusal_control=False)))
        changed=deepcopy(fixture);next(e for e in changed['events'] if e['kind']=='action')['before_public_observation']['id']=1
        self.assertFalse(all(c['passed'] for c in assess_delivery(changed,policy,traces,PORTS,refusal_control=False)))
        changed_policy=deepcopy(policy);changed_policy['reset_events'].append([0])
        self.assertFalse(all(c['passed'] for c in assess_delivery(fixture,changed_policy,traces,PORTS,refusal_control=False)))


if __name__=='__main__':unittest.main()

"""Explicit unresolved abstention at released native boundaries; no auto-stop."""
from copy import deepcopy


def can_stop(state):
 return bool(not state.get('done')and ((state.get('ready')and not state.get('running'))
         or (state.get('awaiting_action')and state.get('running'))))


def stop_requested(workflow,world,row):
 workflow.check_world(world);state=workflow.states[world]
 if (type(row.get('code'))is not int or row['code']!=9 or row.get('world')!=world or row.get('epoch')!=state['epoch']
     or row.get('step')!=workflow.report['steps']or row.get('action')!='stop_unresolved'or not can_stop(state)):raise ValueError('Only an explicit unresolved choice at a released boundary can stop')
 state.update(ready=False,done=True,running=False,awaiting_action=False,scientific_valid=False,unresolved=True)
 workflow.event(world,outcome='stopped_unresolved')
 episode=deepcopy(workflow.report['worlds'][world])
 episode.update(operational_success=False,terminal_evaluation=dict(status='unresolved',scientifically_valid=None),completed_step=workflow.report['steps'])
 workflow.report['completed_episodes'].append(episode)
 return workflow.acknowledge(state,row,status='stopped_unresolved')

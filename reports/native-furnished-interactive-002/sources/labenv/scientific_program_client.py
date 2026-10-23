"""Preserve program failure causes while using the native bounded abort protocol.

This adapter never chooses a command, retries an operation or changes a program.
It records the actual abort request/response and terminal acknowledgement beside
the existing native client's reset/action traffic.
"""
from copy import deepcopy
from .scientific_program import validate_observation

REASONS=frozenset(('program_stopped_before_terminal','program_condition_unavailable',
                  'program_command_budget_exhausted','program_step_budget_exhausted'))


class ProgramClient:
    def __init__(self,client):self.client=client;self.world=client.world
    def reset(self):return self.client.reset()
    def step(self,command):return self.client.step(command)

    def abort(self,reason):
        if reason not in REASONS:raise ValueError('Explicit bounded program failure required')
        client=self.client;obs=client.observe();epoch=validate_observation(obs,self.world)
        if obs['status']!='awaiting_action' or obs!=client.observation:
            raise ValueError('Program abort requires its unchanged own-world action boundary')
        request=dict(world=self.world,revision=obs['revision'],reason='policy_error')
        row=dict(kind='program_abort',program_reason=reason,request=request,
                 observation=deepcopy(obs),status='requesting')
        client.trace.append(row);client._save()
        try:
            row['response']=client._fetch('/abort',request)
            if row['response']!=dict(world=self.world,epoch=epoch,accepted_revision=obs['revision']):
                raise ValueError('Cross-world or stale abort response')
            terminal=client._wait(lambda o:o['status']=='aborted')
            validate_observation(terminal,self.world,epoch)
            result=client._evaluation(epoch)
            if (result.get('world')!=self.world or result.get('epoch')!=epoch
                or result.get('status')!='aborted' or result.get('termination_reason')!='policy_error'):
                raise ValueError('Program abort did not produce its own explicit terminal result')
            row['ack_request']=dict(world=self.world,revision=terminal['revision'])
            row['ack_response']=client._fetch('/ack',row['ack_request'])
            client.observation=terminal
            row.update(status='completed',terminal_observation=deepcopy(terminal),terminal_evaluation=deepcopy(result))
            return result
        except BaseException as exc:row.update(status='failed',error=repr(exc));raise
        finally:client._save()

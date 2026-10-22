"""Project audited model choices onto their own recorded device operations.

Explanation text is a model statement, never a scientific verdict. Completion
steps come from native events; no decision wall-clock or matching robot pose is
invented. This exporter does not rerun the historical model or its evaluator.
"""
from copy import deepcopy


def outcome_summary(episodes):
    terminals=[e['terminal_evaluation'] for e in episodes]
    return dict(episodes=len(terminals),
                operational_success=sum(t.get('operational_success') is True for t in terminals),
                scientific_valid=sum(t.get('scientifically_valid') is True for t in terminals),
                scientific_invalid=sum(t.get('scientifically_valid') is False for t in terminals),
                scientific_unscored=sum(t.get('scientifically_valid') is None for t in terminals))


def decision_rows(record,episode):
    world=episode['id'];epoch=episode['epoch'];commands=episode['requested_commands']
    if record.get('world')!=world or len(record.get('decisions',[]))!=len(commands):
        raise ValueError('Model decisions do not match this world and delivered command count')
    rows=[]
    for index,(decision,command) in enumerate(zip(record['decisions'],commands)):
        observation=decision['observation']
        episode_records=[r for r in observation['observations'] if r.get('type')=='episode']
        if observation['id']!=world or len(episode_records)!=1 or episode_records[0]['epoch']!=epoch:
            raise ValueError('Model observation belongs to another world or epoch')
        if observation['commands']!=commands[:index] or decision.get('status')!='selected' or decision.get('command')!=command:
            raise ValueError('Model command or observed command prefix differs from native delivery')
        attempt=f'world-{world}-epoch-{epoch}-command-{index+1}'
        results=[e for e in episode['events'] if e.get('outcome')=='operation_finished' and e.get('attempt_id')==attempt]
        if len(results)!=1 or type(results[0].get('step'))is not int:
            raise ValueError('Exactly one recorded native operation result is required')
        rows.append(dict(world=world,epoch=epoch,decision=index,attempt_id=attempt,
                         observation=deepcopy(observation),explanation=decision.get('explanation'),
                         command=deepcopy(command),operation_result=deepcopy(results[0]),
                         clock_scope='Native operation completion step only. Decision wall-clock and simultaneous pose are not recorded here.'))
    return rows

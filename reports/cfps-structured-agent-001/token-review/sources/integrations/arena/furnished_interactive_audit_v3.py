"""Qualify explicit skills with refined physics and actual reward returns.

The ten-action sequence is an engineering interface test. Independent model
assessments accept arbitrary actual choices and use a separate assessor.
"""
import hashlib
import json
import math
from pathlib import Path
from integrations.arena.furnished_workflow_audit_v3 import audit as workflow_audit
from labenv.native_control_audit import contains_private_fields
from labenv.native_skill_protocol import decode_skill, refusal, public_state


def projection_matches(actions,events,network):
    counts=[r.get('event_count')for r in actions]
    if any(type(v)is not int or not 0<=v<len(events)for v in counts)or any(b<=a for a,b in zip(counts,counts[1:])):return False
    previous=None;last_completion=None
    for row in actions:
        count=row['event_count'];prior=events[:count];marker=events[count]
        expected='workflow_requested'if row['status']=='delivery_started'else'scientific_action_refused'if row['status']=='refused'else'scientific_skill_enqueued'
        if marker.get('outcome')!=expected or any(marker.get(k)!=row[k]for k in('step','world','epoch')):return False
        if expected!='workflow_requested'and marker.get('action')!=row['action']:return False
        mass=None;assay=None;port=None;revision=0
        for event in prior:
            outcome=event.get('outcome')
            if outcome=='bilateral_grasp':port=None
            elif outcome=='verified_deposit':port=event['station']
            elif outcome=='support_withdrawal_started':
                mass=assay=None;revision=event['revision']
            elif outcome=='mass':mass=dict(kg=event['mass_kg'],revision=event['revision'])
            elif outcome=='assay':assay=event['result']
        latest=None
        if previous:
            latest={key:previous[key]for key in('world','epoch','step','code','action','status','reason')if key in previous}
            if previous['status']in('skill_enqueued','delivery_started'):
                boundaries=[e for e in prior if e.get('outcome')=='awaiting_scientific_action']
                if not boundaries:return False
                latest={**latest,'status':'physical_skill_completed','step':boundaries[-1]['step']}
                last_completion=dict(latest)
        state=dict(epoch=row['epoch'],ready=row['code']==1,running=row['code']!=1,done=False,
                   awaiting_action=row['code']!=1,loaded_station=port,support_revision=revision,mass=mass,assay=assay,
                   last_action_result=latest,last_physical_completion=last_completion)
        if public_state(state,prior,network)!=row['observation']:return False
        if row['status']=='refused':
            _,command=decode_skill(row['code'],network)
            if row['reason']!=refusal(command,state,network)or marker.get('reason')!=row['reason']:return False
        previous=row
    return True


def interface_checks(record, network):
    checks=[]
    def check(name, value): checks.append(dict(name=name,passed=bool(value)))
    rows=record.get('scientific_actions',[])
    episodes=record.get('completed_episodes',[])
    check('one_declared_reference_action_sequence_per_completed_epoch',len(rows)==len(episodes)*10)
    for episode in episodes:
        world,epoch=episode['id'],episode['epoch'];name=f'world-{world}-epoch-{epoch}:'
        actions=[r for r in rows if r['world']==world and r['epoch']==epoch]
        check(name+'exact_explicit_reference_requests',[r['code']for r in actions]==[1,8,7,2,3,4,2,6,7,8])
        if len(actions)!=10:continue
        check(name+'bad_accept_and_wrong_port_assay_physically_unexecuted',all(r['status']=='refused'for r in actions[1:3])
              and [r['status']for r in actions[3:]]==['skill_enqueued']*7
              and len([e for e in episode['events']if e.get('outcome')=='assay_submitted'])==1
              and len([e for e in episode['events']if e.get('outcome')=='result_accepted'])==1)
        check(name+'own_world_public_observations_have_no_evaluator_fields',all(
            r['observation']['epoch']==epoch and not contains_private_fields(r['observation'])for r in actions))
        check(name+'measurement_projection_and_refusals_reconstruct_from_native_events',projection_matches(actions,episode['events'],network))
    return checks


def public_reset_checks(record):
    checks=[]
    rows=record.get('reset_public_control_lineage',[])
    checks.append(dict(name='actual_public_control_reset_records_present',passed=bool(rows)))
    fields=('awaiting_action','last_action_result','active_scientific_operation','last_physical_completion','unresolved')
    for i,row in enumerate(rows):
        before,after=row.get('before',[]),row.get('after',[])
        ids,others=row.get('worlds',[]),row.get('other_worlds',[])
        valid=(len(before)==len(after)==record.get('num_envs') and bool(ids)
               and sorted(ids+others)==list(range(record.get('num_envs',0))))
        selected=valid and all(all(after[w].get(key)is None for key in fields)for w in ids)
        neighbors=valid and all(before[w]==after[w]for w in others)
        checks.append(dict(name=f'public_control_reset-{i}:selected_cleared_neighbors_preserved',passed=bool(selected and neighbors)))
    return checks


def audit(folder,root):
    folder=Path(folder).resolve();base=workflow_audit(folder,root)
    raw=(folder/'execution.json').read_bytes();network_raw=(folder/'network.json').read_bytes()
    record=json.loads(raw)
    extra=interface_checks(record,json.loads(network_raw))+public_reset_checks(record)
    passed=base['native_complete_bounded_workflow_qualified']and bool(extra)and all(r['passed']for r in extra)
    base.update(status='passed'if passed else'failed_checks',native_complete_bounded_workflow_qualified=passed,
                native_interactive_skills_qualified=passed,checks=base['checks']+extra,
                scientific_actor='Declared engineering-reference requests; no LLM or learned policy qualification',
                interactive_audit_source_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest())
    return base

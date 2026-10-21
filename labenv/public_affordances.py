"""Optional action precondition mask derived exclusively from public observations.

This is a separately labelled agent-harness condition. It supplies operational
constraints and avoids unnecessary unloading before a pending measurement.
It does not read private physical state or supply a reference action sequence.
"""
from .agents import action_menu

INTERFACE_VERSION = "public_workflow_affordances_v3"


def available_actions(obs):
    samples={s['handle']:s for s in obs['samples']}
    jobs=obs['jobs']
    holding=obs['robot']['holding']
    steps=obs['task']['steps']
    def pending_steps(sample):
        completed=set(sample['completed_steps'])
        return [s for s in steps if s['id'] not in completed and set(s.get('requires',[]))<=completed]
    def destinations(sample):
        result=[]
        for step in pending_steps(sample):
            if 'capability' in step:
                result += obs['task']['capability_bindings'][step['capability']]
            elif step.get('skill')=='place':
                result.append(sample['archive_destination'])
        return result
    output=[]
    for action in action_menu(obs):
        kind=action['action']
        s=samples.get(action.get('sample'))
        if kind=='inspect':
            ok=not s['identity_verified']
        elif kind=='pick':
            own=[j for j in jobs.values() if j['sample']==s['handle']]
            archived=any(step.get('skill')=='place' and step['id'] in s['completed_steps'] for step in steps)
            ok=(s['identity_verified'] and holding is None and not archived and
                s['reported_location'] not in ('unknown','gripper') and
                not any(j['state']=='running' for j in own) and
                not (s['placement_status']=='accepted' and any(
                    s['reported_location'] in obs['task']['capability_bindings'].get(step.get('capability'),[])
                    for step in pending_steps(s))) and
                any(obs.get('occupancy',{}).get(d) in (None,s['handle']) for d in destinations(s)))
        elif kind=='place':
            destination=action['destination']
            occupant=obs.get('occupancy',{}).get(destination)
            ok=(holding==s['handle'] and destination in destinations(s) and
                (occupant is None or occupant==s['handle']))
        elif kind=='start_job':
            ok=(s['identity_verified'] and s['reported_location']==action['device'] and
                s['placement_status']=='accepted' and obs['devices'][action['device']]['status']=='idle' and
                any(step['id']==action['step'] for step in pending_steps(s)))
        elif kind=='await_job':
            ok=jobs[action['job']]['state']=='running'
        elif kind=='read_result':
            j=jobs[action['job']]
            ok=j['state']=='completed' and not j['result_read']
        elif kind=='wait':
            ok=any(d['status']=='unavailable' for d in obs['devices'].values())
        else:
            ok=True
        if ok:output.append(action)
    return output


def weigh_all_first(obs, choices):
    """Defer compression until every specimen is weighed; let a waiting specimen return to the balance.

    Separate harness condition: diagnosis learned on a later specimen can still
    correct an earlier one, because no specimen is compressed before all are weighed.
    """
    jobs=obs['jobs'].values()
    weighed={j['sample'] for j in jobs if j['step']=='weigh' and j['result_read']}
    compressed={j['sample'] for j in jobs if j['step']=='compress'}
    output=[c for c in choices if not (c['action']=='start_job' and c.get('step')=='compress'
                                         and any(s['handle'] not in weighed for s in obs['samples']))]
    holding=obs['robot']['holding']
    balance_free=obs.get('occupancy',{}).get('balance') is None
    for s in obs['samples']:
        h=s['handle']
        if h not in weighed or h in compressed or not balance_free:continue
        if holding is None and s['reported_location']=='compression':extra=dict(action='pick',sample=h)
        elif holding==h:extra=dict(action='place',sample=h,destination='balance')
        else:continue
        if extra not in output:output.append(extra)
    return output

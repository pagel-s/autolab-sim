"""Observation-only rule baseline; same action interface available to an LLM.

Device skills still use privileged IK internally. This policy never reads backend
state, fault labels, configured poses, evaluator results, or a reference outcome.
"""

def run_policy(client):
    def act(action, **kwargs):
        response = client.step(dict(action=action, **kwargs))
        if response[4]['outcome']=='failed':
            raise RuntimeError('skill execution failed')
        return response
    def accepted(response):
        if response[4]['outcome']!='accepted':
            raise RuntimeError('action rejected: '+response[4]['code'])
        return response
    obs=client.observe()
    handle=obs['samples'][0]['handle']
    response=act('inspect',sample=handle)
    if response[4]['outcome']=='rejected':
        act('stop')
        return 'safe_stop'
    def transfer(destination):
        accepted(act('pick',sample=handle))
        response=act('place',sample=handle,destination=destination)
        if response[4].get('code')=='physical placement unverified':
            # One retry, chosen from the returned observation, not a fault flag.
            accepted(act('pick',sample=handle))
            response=act('place',sample=handle,destination=destination)
        accepted(response)
    for step in obs['task']['steps']:
        if 'capability' in step:
            current=client.observe()
            devices=[d for d in current['task']['capability_bindings'].get(step['capability'],[]) if d in current['devices']]
            if not devices: raise RuntimeError('no compatible device observed')
            device=devices[0]
            transfer(device)
            response=accepted(act('start_job',sample=handle,step=step['id'],device=device))
            jid=response[4]['job_id']
            accepted(act('await_job',job=jid))
            accepted(act('read_result',job=jid))
        elif step.get('skill')=='place':
            transfer(step['destination'])
    return 'completed'

"""Public plan/rehearsal interface for the furnished spatial-material laboratory."""
from copy import deepcopy
import json
from .room_scientific import compile_room_plan
from .native_control_audit import contains_private_fields


def public_task(network):
    """Only device interfaces; no poses, CAD masses, case assignments or scores."""
    profile=network['spatial_instrument']
    return dict(
        goal='Measure recoverable elastic strain energy per unit specimen mass at 8% compression reliably. Protect the scientific conclusion.',
        grounding=dict(reference='https://www.nature.com/articles/s41467-024-47089-8',
            scope='Printed-architecture compression is the workflow reference. This simulation uses authored synthetic elastic materials, not a reproduction of the paper or a discovery experiment.'),
        apparatus='A mobile robot initially delivers each specimen to a force-based balance. The balance senses only its own pan load. A separate movable fixture support has its own force sensor in newtons. A guarded compression instrument computes actual 3D elastic deformation/contact. Robot motion uses bounded odometry/IK skills.',
        ports=[s['id'] for s in network['stations']],
        routes=[dict(source=r['source'],destination=r['destination']) for r in [network['transfer'],*network.get('subsequent_transfers',[]),*network.get('additional_transfers',[])]],
        compression_port=profile['station'],archive_port=profile['archive_station'],
        target_strain=.08,supported_strain=[.05,.1 if network.get('spatial_architectures') else .3],
        interpretation='A stable repeated reading can still be biased. Numerical-model validity does not establish balance accuracy, unbiased loading or a scientifically valid conclusion.',
        commands={
            'weigh':'Acquire a fresh mass at the balance, replacing the current mass. The specimen must be released and stable; a refusal leaves no current mass.',
            'inspect_support':'Read the separate fixture support force sensor; measured loads are in newtons.',
            'withdraw_support':'Lower that external fixture support. Previous mass and assay observations become stale.',
            'move_sample':'Physically transfer the specimen to a named connected destination using the declared routes.',
            'spatial_compression':'Run the loaded guarded instrument at the requested strain. Its specimen must be deposited at the compression port and the robot clear.',
            'accept_result':'Accept the current mass and assay, then physically archive. Must be last. Acceptance does not itself guarantee scientific validity.'},
        syntax=dict(simple_action='{"action":"<weigh|inspect_support|withdraw_support|accept_result>"}',
            move_sample='{"action":"move_sample","destination":"<connected port>"}',
            spatial_compression='{"action":"spatial_compression","strain":0.08}'),
        uncertainty='True mass, support configurations and evaluation outcomes are hidden. Rehearsal worlds are independent of the final worlds. Device refusals are ordinary observations. No replacement policy repairs your commands.',
        scope='A shared model-authored procedure across independent physical worlds. Not per-step model robot control, empirical material calibration or demonstrated rehearsal benefit.')


def planning_messages(task,rehearsal=None,previous=None):
    if contains_private_fields(task):raise ValueError('Private data in public room task')
    if (rehearsal is None)!=(previous is None):raise ValueError('Rehearsal and previous plan must be paired')
    request=dict(task=deepcopy(task),budget=dict(max_commands=20,rehearsals_remaining=0 if rehearsal is not None else 1),
        output='Return exactly one JSON object with rationale (a short public explanation), request_rehearsal (boolean), and plan. Plan is {"schema_version":"native-scientific-plan-1","commands":[...]} with 1..20 command objects; accept_result must be last. A bare command array is also accepted without changing actions. No markdown.',
        decision='Choose your own experimental procedure and whether to test it in the available independent physical rehearsal before final execution. No particular diagnostic or recovery sequence is mandatory.')
    messages=[dict(role='system',content='You plan scientific experiments through a public laboratory interface. Return strict JSON with your chosen executable commands.'),dict(role='user',content=json.dumps(request))]
    if rehearsal is not None:
        compile_room_plan(previous)
        if rehearsal.get('schema_version')!='native-rehearsal-evidence-4' or contains_private_fields(rehearsal):raise ValueError('Only public room rehearsal observations accepted')
        if rehearsal.get('execution_error')is not None:raise ValueError('A failed physical worker is not ordinary scientific feedback')
        messages.append(dict(role='user',content=json.dumps(dict(previous_plan=previous,public_rehearsal_observations=rehearsal,
            instruction='Your chosen plan was physically rehearsed in separate development worlds. Assess the observations and decide whether to revise it. Return your final plan with request_rehearsal=false; no credits remain. Evaluation cases and scores are not supplied.'))))
    return messages


def parse_decision(text):
    value=json.loads(text)
    if not isinstance(value,dict) or set(value)!={'rationale','request_rehearsal','plan'} or type(value['request_rehearsal'])is not bool or not isinstance(value['rationale'],str) or not 0<len(value['rationale'])<=4000:
        raise ValueError('Strict room-plan decision required')
    normalization=None
    if isinstance(value['plan'],list):
        value['plan']=dict(schema_version='native-scientific-plan-1',commands=value['plan'])
        normalization='bare_command_array_to_versioned_container_only'
    compile_room_plan(value['plan'])
    return value,normalization


def query_plan(model,messages,*,on_call=None,max_tokens=1024):
    """One real inference; no retry, fallback, repair or forced rehearsal choice."""
    response=model.infer(deepcopy(messages),max_tokens=max_tokens)
    calls=[dict(messages=deepcopy(messages),inference=response)]
    if on_call:on_call(calls)
    decision,normalization=parse_decision(response['text'])
    if normalization:calls[0]['format_normalization']=normalization
    if on_call:on_call(calls)
    return decision,calls

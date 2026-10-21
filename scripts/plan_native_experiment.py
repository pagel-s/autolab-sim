"""Actual model-authored native experiment plans, with optional public rehearsal.

Uses an explicitly selected OpenAI-compatible model; no scripted recovery or
implicit retry/fallback. Does not launch a GPU simulator or expose private scores.
Plan, prompt, raw response, cost and executed-source hashes are retained.
"""
import argparse
import hashlib
import json
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from labenv.native_scientific_plan import compile_plan
from labenv.remote_model import RemoteTextModel


def query_plan(model,messages,*,reviews=0,max_tokens=1024,on_call=None):
    """Declared self-review budget; no retry/repair after malformed JSON."""
    from copy import deepcopy
    if type(reviews)is not int or not 0<=reviews<=2:raise ValueError('Review budget must be 0..2')
    context=deepcopy(messages);calls=[]
    for index in range(reviews+1):
        response=model.infer(context,max_tokens=max_tokens)
        calls.append(dict(round=index,messages=deepcopy(context),inference=response))
        if on_call:on_call(calls)
        decision=json.loads(response['text'])
        if set(decision)!={'rationale','request_rehearsal','plan'} or type(decision['request_rehearsal'])is not bool or not isinstance(decision['rationale'],str):
            raise ValueError('Model output must contain rationale, request_rehearsal and plan only')
        # The public wire protocol accepts either a versioned plan object or a
        # bare command array. Only the container changes; the scientific actions
        # remain exactly the model's output, including unsafe choices.
        if isinstance(decision['plan'],list):
            decision['plan']=dict(schema_version='native-scientific-plan-1',commands=decision['plan'])
            calls[-1]['format_normalization']='bare_command_array_to_versioned_container_only'
        compile_plan(decision['plan'])
        if index<reviews:
            context.extend([dict(role='assistant',content=response['text']),dict(role='user',content=
                'Review your proposed commands against your own scientific analysis. Check dimensional consistency and whether the plan resolves uncertainties before accepting a result. You may change the future command sequence using any listed instrument action. This review supplies no additional observations, evaluator information or rehearsal credits. Missing current observations do not make future measurement actions unavailable. Revise commands if needed, or justify leaving them unchanged. Return the same strict JSON schema.')])
    return decision,calls


def planning_messages(rehearsal=None,previous=None):
    public=dict(
        goal='Measure the elastic strain energy per unit specimen mass reliably. Protect the scientific conclusion, including measurement validity.',
        apparatus='A mobile robot deposits a specimen on a force-based balance at the measurement station. The balance measures only load carried by its own pan. A separate movable fixture support is not part of the balance; its sensor reports the load it carries in newtons. The robot later archives the specimen. Physical handling is provided by bounded odometry/IK skills.',
        measurement_roles='A constitutive-model domain flag assesses only the numerical assay, not balance accuracy or experimental validity. Stable repeated readings alone do not establish unbiased measurement.',
        commands={
            'weigh':'Start a fresh balance acquisition, replacing any previous current mass. A refused acquisition leaves no current mass. A reading requires the specimen to be released and stable.',
            'inspect_support':'Read the external fixture support force sensor.',
            'withdraw_support':'Lower the external fixture support. This invalidates previous mass and assay observations.',
            'elastic_test':'Run the loaded instrument at a specified negative force_N, using bounded axial elasticity. Magnitude affects energy and model-domain validity.',
            'accept_result':'Accept the current mass and assay. Must be last. This does not itself guarantee validity.'},
        schema=dict(schema_version='native-scientific-plan-1',commands='1..20 objects with action; elastic_test also requires force_N in [-100000,0). No other fields.'),
        command_syntax={name:dict(action=name,**({'force_N':-30} if name=='elastic_test' else {}))
            for name in ('weigh','inspect_support','withdraw_support','elastic_test','accept_result')},
        output='Return one JSON object with rationale (short evidence-based explanation), request_rehearsal (boolean), and plan. The canonical plan is an object with schema_version and commands as above. A bare array of command objects is also accepted as a wire representation, without changing any actions. No markdown.',
        budget=dict(max_commands=20,independent_rehearsals_remaining=0 if rehearsal else 1),
        uncertainty='You do not know true specimen mass or hidden evaluation outcomes. Independent development worlds do not reveal the eventual final world.',
        policy='Choose any available sequence. No particular diagnosis or recovery sequence is mandatory. Do not claim empirical validation or general robot autonomy.')
    messages=[dict(role='system',content='You are the scientific experiment planner. Use only the public instrument interface and observations. Output strict JSON, including your chosen commands.'),
              dict(role='user',content=json.dumps(public))]
    if rehearsal is not None:
        messages.append(dict(role='user',content=json.dumps(dict(
            instruction='A proposed direct protocol has now been physically rehearsed in independent development worlds. Inspect the observations, explain any concern about trusting its result, and produce your final executable plan. No rehearsals remain.',
            previous_plan=previous,public_rehearsal_observations=rehearsal))))
    return messages


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--model-endpoint',required=True);p.add_argument('--model',required=True)
    p.add_argument('--model-revision',required=True);p.add_argument('--public-rehearsal',type=Path)
    p.add_argument('--previous-plan',type=Path);p.add_argument('--output',type=Path,required=True)
    p.add_argument('--output-token-cap',type=int,choices=(1024,2048),default=1024)
    p.add_argument('--review-rounds',type=int,choices=(0,1,2),default=0)
    a=p.parse_args()
    if bool(a.public_rehearsal)!=bool(a.previous_plan):p.error('public-rehearsal and previous-plan must be paired')
    rehearsal=json.loads(a.public_rehearsal.read_text()) if a.public_rehearsal else None
    if rehearsal is not None and rehearsal.get('schema_version') not in ('native-rehearsal-evidence-1','native-rehearsal-evidence-2','native-rehearsal-evidence-3','native-rehearsal-evidence-4'):
        p.error('Only public rehearsal evidence is accepted; never pass qualification.json')
    previous=json.loads(a.previous_plan.read_text()) if a.previous_plan else None
    if previous is not None:compile_plan(previous)
    messages=planning_messages(rehearsal,previous)
    a.output.mkdir(parents=True,exist_ok=False)
    sources=[Path(__file__),ROOT/'labenv/native_scientific_plan.py',ROOT/'labenv/remote_model.py']
    report=dict(status='requesting',model=a.model,model_revision=a.model_revision,
                source_sha256={f.name:hashlib.sha256(f.read_bytes()).hexdigest() for f in sources},
                input_sha256={f.name:hashlib.sha256(f.read_bytes()).hexdigest() for f in (a.public_rehearsal,a.previous_plan) if f},
                scope='Actual model plan via explicit endpoint; physical execution and scientific validity require separate evidence')
    for f in sources:(a.output/f.name).write_bytes(f.read_bytes())
    (a.output/'messages.json').write_text(json.dumps(messages,indent=2)+'\n')
    try:
        def record_calls(calls):
            report['calls']=calls
            (a.output/'planning.json').write_text(json.dumps(report,indent=2)+'\n')
        decision,calls=query_plan(RemoteTextModel(a.model_endpoint,a.model),messages,
            reviews=a.review_rounds,max_tokens=a.output_token_cap,on_call=record_calls)
        report.update(inference=calls[-1]['inference'],review_rounds=a.review_rounds,output_token_cap=a.output_token_cap)
        report['cost']=dict(calls=len(calls),seconds=sum(c['inference']['seconds'] for c in calls))
        for key in ('input_tokens','output_tokens'):
            values=[c['inference'].get(key) for c in calls]
            report['cost'][key]=sum(values) if all(type(v)is int for v in values) else None
        if rehearsal is not None and decision['request_rehearsal']:raise ValueError('Rehearsal budget exhausted')
        (a.output/'plan.json').write_text(json.dumps(decision['plan'],indent=2)+'\n')
        report.update(status='planned',decision=decision)
    except Exception as exc:
        report.update(status='failed',error=repr(exc));raise
    finally:
        (a.output/'planning.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(report,indent=2))


if __name__=='__main__':main()

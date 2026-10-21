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


def planning_messages(rehearsal=None,previous=None):
    public=dict(
        goal='Measure the elastic strain energy per unit specimen mass reliably. Protect the scientific conclusion, including measurement validity.',
        apparatus='A mobile robot deposits a specimen on a force-based balance at the measurement station. The balance measures only load carried by its own pan. A separate movable fixture support is not part of the balance; its sensor reports the load it carries in newtons. The robot later archives the specimen. Physical handling is provided by bounded odometry/IK skills.',
        measurement_roles='A constitutive-model domain flag assesses only the numerical assay, not balance accuracy or experimental validity. Stable repeated readings alone do not establish unbiased measurement.',
        commands={
            'weigh':'Acquire a fresh balance reading if the specimen is released and stable.',
            'inspect_support':'Read the external fixture support force sensor.',
            'withdraw_support':'Lower the external fixture support. This invalidates previous mass and assay observations.',
            'elastic_test':'Run the loaded instrument at a specified negative force_N, using bounded axial elasticity. Magnitude affects energy and model-domain validity.',
            'accept_result':'Accept the current mass and assay. Must be last. This does not itself guarantee validity.'},
        schema=dict(schema_version='native-scientific-plan-1',commands='1..20 objects with action; elastic_test also requires force_N in [-100000,0). No other fields.'),
        output='Return one JSON object with rationale (short evidence-based explanation), request_rehearsal (boolean), and plan (the schema above). No markdown.',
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
    a=p.parse_args()
    if bool(a.public_rehearsal)!=bool(a.previous_plan):p.error('public-rehearsal and previous-plan must be paired')
    rehearsal=json.loads(a.public_rehearsal.read_text()) if a.public_rehearsal else None
    if rehearsal is not None and rehearsal.get('schema_version') not in ('native-rehearsal-evidence-1','native-rehearsal-evidence-2','native-rehearsal-evidence-3'):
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
        response=RemoteTextModel(a.model_endpoint,a.model).infer(messages,max_tokens=1024)
        report['inference']=response
        decision=json.loads(response['text'])
        if set(decision)!={'rationale','request_rehearsal','plan'} or type(decision['request_rehearsal'])is not bool or not isinstance(decision['rationale'],str):
            raise ValueError('Model output must contain rationale, request_rehearsal and plan only')
        if rehearsal is not None and decision['request_rehearsal']:raise ValueError('Rehearsal budget exhausted')
        compile_plan(decision['plan'])
        (a.output/'plan.json').write_text(json.dumps(decision['plan'],indent=2)+'\n')
        report.update(status='planned',decision=decision)
    except Exception as exc:
        report.update(status='failed',error=repr(exc));raise
    finally:
        (a.output/'planning.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(report,indent=2))


if __name__=='__main__':main()

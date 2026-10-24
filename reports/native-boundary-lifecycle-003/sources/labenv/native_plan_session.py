"""Execute an unchanged scientific plan through public, refusal-aware sessions.

The command budget equals the submitted plan length. A refused final acceptance
therefore truncates normally; it never triggers a replacement command or repair.
"""
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import signal
import os

from .native_scientific_plan import compile_plan, public_rehearsal_evidence,validate_physical_cases
from .native_session_client import NativeLabSession
from .native_session_audit import write_audit


def deliver_plan(client, plan):
    compile_plan(plan)
    client.reset()
    for command in plan['commands']:
        observation, reward, terminated, truncated, info = client.step(deepcopy(command))
        if terminated or truncated:
            return dict(terminal_evaluation=info['terminal_evaluation'],
                        commands_delivered=len(observation['commands']))
    raise RuntimeError('Plan ended without a terminal boundary; no implicit repair')


def execute_plan(output, plan, cases, *, stage='workflow', cameras=False):
    compile_plan(plan)
    output=Path(output).resolve();cases=Path(cases).resolve()
    data=json.loads(cases.read_text());count=len(data['cases'])
    validate_physical_cases(data,count)
    if not 1<=count<=16:raise ValueError('Provision 1..16 independent native cases')
    output.mkdir(parents=True,exist_ok=False)
    (output/'plan.json').write_text(json.dumps(plan,indent=2)+'\n')
    source=Path(__file__).read_bytes();(output/Path(__file__).name).write_bytes(source)
    report=dict(status='starting',controller='model_plan',profile='plan',stage=stage,
        num_worlds=count,episodes_per_world=1,command_budget=len(plan['commands']),
        source_sha256={Path(__file__).name:hashlib.sha256(source).hexdigest()},
        plan_sha256=hashlib.sha256((output/'plan.json').read_bytes()).hexdigest())
    def save():
        temp=output/'qualification.tmp';temp.write_text(json.dumps(report,indent=2)+'\n');temp.replace(output/'qualification.json')
    save()
    session=NativeLabSession(output/'session',num_worlds=count,episodes_per_world=1,
        command_budget=len(plan['commands']),stage=stage,port=0,cameras=cameras,physical_cases=cases)
    try:
        session.start();report['status']='running';save()
        with ThreadPoolExecutor(max_workers=count) as pool:
            futures=[pool.submit(deliver_plan,session.client(i),plan) for i in range(count)]
            try:report['controllers']=[dict(world=i,**f.result()) for i,f in enumerate(futures)]
            except BaseException:
                # Break waiting transports before joining other world threads.
                if session.process.poll() is None:os.killpg(session.process.pid,signal.SIGINT)
                raise
        session.wait();report['status']='executed'
    except BaseException as exc:
        report.update(status='failed',error=repr(exc));raise
    finally:
        session.close();report['shutdown']=session.report.get('shutdown');save()
    audited=write_audit(output)
    if not audited['execution_integrity_passed']:raise RuntimeError('Independent physical session audit failed')
    physical=json.loads((output/'session/physical/qualification.json').read_text())
    public=public_rehearsal_evidence(physical)
    (output/'public-observations.json').write_text(json.dumps(public,indent=2)+'\n')
    return audited

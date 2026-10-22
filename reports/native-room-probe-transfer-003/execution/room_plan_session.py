"""Execute an unchanged model procedure in independent furnished spatial rooms."""
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
import hashlib
import json
import os
from pathlib import Path
import signal
from .native_session_client import NativeLabSession
from .native_scientific_plan import validate_physical_cases
from .room_scientific import compile_room_plan,public_room_evidence,validate_room_network


def deliver(client,plan):
    compile_room_plan(plan);client.reset()
    for command in plan['commands']:
        observation,_,terminated,truncated,info=client.step(deepcopy(command))
        if terminated or truncated:return dict(terminal_evaluation=info['terminal_evaluation'],commands_delivered=len(observation['commands']))
    raise RuntimeError('Room plan ended without a terminal boundary; no implicit repair')


def execute(output,plan,cases,room,*,cameras=True):
    compile_room_plan(plan);output=Path(output).resolve();cases=Path(cases).resolve();room=Path(room).resolve()
    network=validate_room_network(json.loads((room/'station-network.json').read_text()));data=json.loads(cases.read_text());count=len(data['cases'])
    validate_physical_cases(data,count)
    if not 1<=count<=16 or network.get('spatial_architectures')is not None and len(network['spatial_architectures'])!=count:raise ValueError('One declared specimen per independent room required')
    output.mkdir(parents=True,exist_ok=False);(output/'plan.json').write_text(json.dumps(plan,indent=2)+'\n')
    source=Path(__file__).read_bytes();(output/Path(__file__).name).write_bytes(source)
    report=dict(status='starting',controller='model_room_plan',profile='room_plan',stage='workflow',num_worlds=count,
        command_budget=len(plan['commands']),source_sha256={Path(__file__).name:hashlib.sha256(source).hexdigest()},
        plan_sha256=hashlib.sha256((output/'plan.json').read_bytes()).hexdigest(),scope=__doc__)
    def save():
        temp=output/'qualification.tmp';temp.write_text(json.dumps(report,indent=2)+'\n');temp.replace(output/'qualification.json')
    save();session=NativeLabSession(output/'session',num_worlds=count,command_budget=len(plan['commands']),stage='workflow',port=0,
        cameras=cameras,physical_cases=cases,process_provider='spatial',template=room/'native-room.usdc',network=room/'station-network.json')
    try:
        session.start();report['status']='running';save()
        with ThreadPoolExecutor(max_workers=count) as pool:
            futures=[pool.submit(deliver,session.client(i,timeout=1800.),plan) for i in range(count)]
            try:report['controllers']=[dict(world=i,**future.result()) for i,future in enumerate(futures)]
            except BaseException:
                if session.process.poll()is None:os.killpg(session.process.pid,signal.SIGINT)
                raise
        session.wait();report['status']='executed'
    except BaseException as exc:report.update(status='failed',error=repr(exc));raise
    finally:session.close();report['shutdown']=session.report.get('shutdown');save()
    from .room_plan_audit import write_audit
    result=write_audit(output)
    if not result['execution_integrity_passed']:raise RuntimeError('Room plan execution audit failed; no replacement or repair')
    physical=json.loads((output/'session/physical/qualification.json').read_text());public=public_room_evidence(physical)
    (output/'public-observations.json').write_text(json.dumps(public,indent=2)+'\n')
    return result

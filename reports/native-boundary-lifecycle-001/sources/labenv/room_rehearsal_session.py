"""Execute an unchanged model procedure across frozen heterogeneous rooms."""
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import os
from pathlib import Path
import signal

from .native_session_client import NativeLabSession
from .native_scientific_plan import validate_physical_cases
from .room_plan_session import deliver
from .room_scientific import compile_room_plan,public_room_evidence
from .room_worlds import load_bundle


def execute(output,plan,cases,bundle_path):
    compile_room_plan(plan);bundle=load_bundle(bundle_path);count=len(bundle['networks'])
    cases=Path(cases).resolve();validate_physical_cases(json.loads(cases.read_text()),count)
    output=Path(output).resolve();output.mkdir(parents=True,exist_ok=False)
    (output/'plan.json').write_text(json.dumps(plan,indent=2)+'\n')
    sources=[Path(__file__),Path(__file__).with_name('room_plan_session.py')]
    for source in sources:(output/source.name).write_bytes(source.read_bytes())
    report=dict(status='starting',controller='model_room_plan',profile='room_plan',stage='workflow',num_worlds=count,
        command_budget=len(plan['commands']),plan_sha256=hashlib.sha256((output/'plan.json').read_bytes()).hexdigest(),
        source_sha256={s.name:hashlib.sha256(s.read_bytes()).hexdigest() for s in sources},scope=__doc__)
    def save():
        temp=output/'qualification.tmp';temp.write_text(json.dumps(report,indent=2)+'\n');temp.replace(output/'qualification.json')
    save();session=NativeLabSession(output/'session',num_worlds=count,command_budget=len(plan['commands']),stage='workflow',
        port=0,cameras=True,physical_cases=cases,process_provider='spatial',world_bundle=bundle_path)
    try:
        session.start();report['status']='running';save()
        with ThreadPoolExecutor(max_workers=count) as pool:
            futures=[pool.submit(deliver,session.client(i,timeout=1800.),plan) for i in range(count)]
            try:report['controllers']=[dict(world=i,**f.result()) for i,f in enumerate(futures)]
            except BaseException:
                if session.process.poll()is None:os.killpg(session.process.pid,signal.SIGINT)
                raise
        session.wait();report['status']='executed'
    except BaseException as exc:report.update(status='failed',error=repr(exc));raise
    finally:session.close();report['shutdown']=session.report.get('shutdown');save()
    if any(hashlib.sha256(s.read_bytes()).hexdigest()!=report['source_sha256'][s.name] for s in sources):raise RuntimeError('Room procedure executor sources changed during execution')
    from .room_plan_audit import write_audit
    result=write_audit(output)
    if not result['execution_integrity_passed']:raise RuntimeError('Independent physical room-plan audit failed; no repair inserted')
    public=public_room_evidence(json.loads((output/'session/physical/qualification.json').read_text()))
    (output/'public-observations.json').write_text(json.dumps(public,indent=2)+'\n')
    return result

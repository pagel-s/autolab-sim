"""Complete native furnished-room execution of a frozen scientific program.

A shared program has independent per-world control state. Reference motion skills
execute its explicit device/transfer commands. Reference and model-authored
programs remain distinct; execution does not imply scientific success.
"""
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import os
from pathlib import Path
import signal

from .native_session_client import NativeLabSession
from .native_scientific_plan import validate_physical_cases
from .room_worlds import load_bundle
from .scientific_program import validate_program,run_program
from .scientific_program_client import ProgramClient


def execute(output,program,cases,bundle,*,origin,cameras=True):
    if origin not in('reference','model_authored'):raise ValueError('Explicit program origin required')
    program=validate_program(program);output=Path(output).resolve();cases=Path(cases).resolve();bundle=Path(bundle).resolve()
    data=json.loads(cases.read_text());count=len(data['cases']);validate_physical_cases(data,count);load_bundle(bundle,count)
    output.mkdir(parents=True,exist_ok=False);(output/'program.json').write_text(json.dumps(program,indent=2)+'\n')
    source_files=[Path(__file__),Path(__file__).with_name('scientific_program.py'),Path(__file__).with_name('scientific_program_client.py')];hashes={}
    for source in source_files:(output/source.name).write_bytes(source.read_bytes());hashes[source.name]=hashlib.sha256(source.read_bytes()).hexdigest()
    report=dict(status='starting',controller='model_authored_program'if origin=='model_authored'else'reference_program',program_origin=origin,
        stage='workflow',num_worlds=count,episodes_per_world=1,command_budget=program['max_commands'],source_sha256=hashes,
        program_sha256=hashlib.sha256((output/'program.json').read_bytes()).hexdigest(),physical_qualification=False,
        scientific_validity_claimed=False,comparative_rehearsal_benefit_established=False,scope=__doc__)
    def save():
        temp=output/'qualification.tmp';temp.write_text(json.dumps(report,indent=2,allow_nan=False)+'\n');temp.replace(output/'qualification.json')
    session=NativeLabSession(output/'session',num_worlds=count,command_budget=program['max_commands'],stage='workflow',port=0,cameras=cameras,
        physical_cases=cases,process_provider='spatial',world_bundle=bundle)
    save()
    try:
        session.start();report['status']='running';save()
        def policy(world):
            result=run_program(ProgramClient(session.client(world,timeout=1800)),program,output/f'program-world-{world}.json')
            return dict(world=world,program_status=result['status'],commands_attempted=result['commands_attempted'],episodes=[result.get('terminal_evaluation')])
        with ThreadPoolExecutor(max_workers=count)as pool:
            futures=[pool.submit(policy,i)for i in range(count)]
            try:report['controllers']=[f.result()for f in futures]
            except BaseException:
                if session.process.poll()is None:os.killpg(session.process.pid,signal.SIGINT)
                raise
        session.wait(timeout=3600);report['status']='executed'
        if any(hashlib.sha256(source.read_bytes()).hexdigest()!=hashes[source.name]for source in source_files):raise RuntimeError('Program executor sources changed')
    except BaseException as exc:report.update(status='failed',error=repr(exc));raise
    finally:session.close();report['shutdown']=session.report.get('shutdown');save()
    return report

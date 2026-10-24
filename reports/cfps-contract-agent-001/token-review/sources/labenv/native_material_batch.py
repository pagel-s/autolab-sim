"""Native multi-world handling, weighing and physically gated record retrieval.

Equipment control is a public-sensor reference policy; the separate scientific
agent selects specimens. Only public retrieved measurements reach acquisition.
"""
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import os
from pathlib import Path
import signal

from .native_materials_reference import command
from .native_session_client import NativeLabSession
from .native_session_audit import write_audit
from .native_specimens import validate_specimens


def retrieved_measurement(public):
    if public['status'] not in ('archived','science_completed'):return None
    rows=public['observations'];state=next(r for r in rows if r['type']=='instrument_state')
    if not state['mass_current'] or not state['assay_current']:return None
    mass=next(r['mass_kg'] for r in reversed(rows) if r['type']=='balance')
    assay=next(r for r in reversed(rows) if r['type']=='assay')
    if assay.get('provenance')!='recorded_data' or mass<=0:raise ValueError('Current positive mass and published retrieval required')
    return dict(mass_kg=mass,author_reported_energy_J=assay['energy_J'],score_J_per_kg=assay['energy_J']/mass,
        recorded_measurement=assay['recorded_measurement'])


def execute_batch(output,specimens,*,stage='workflow',cameras=True):
    output=Path(output).resolve();validate_specimens(specimens,len(specimens['specimens']))
    output.mkdir(parents=True,exist_ok=False);count=len(specimens['specimens'])
    file=output/'specimens.json';file.write_text(json.dumps(specimens,indent=2)+'\n')
    sources=[Path(__file__),Path(__file__).with_name('native_materials_reference.py')]
    for source in sources:(output/source.name).write_bytes(source.read_bytes())
    report=dict(status='starting',stage=stage,controller='public_sensor_reference',profile='reference',num_worlds=count,
        episodes_per_world=1,process_provider='recorded_compression',source_sha256={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in sources},scope=__doc__)
    def save():
        temp=output/'qualification.tmp';temp.write_text(json.dumps(report,indent=2)+'\n');temp.replace(output/'qualification.json')
    session=NativeLabSession(output/'session',num_worlds=count,command_budget=12,stage=stage,port=0,cameras=cameras,specimens=file,process_provider='recorded_compression')
    def policy(i):
        client=session.client(i);obs,_=client.reset()
        while True:
            obs,_,terminated,truncated,info=client.step(command(obs))
            if terminated or truncated:return dict(world=i,terminal_evaluation=info['terminal_evaluation'],public_observation=obs)
    try:
        save();session.start();report['status']='running';save()
        with ThreadPoolExecutor(max_workers=count) as pool:
            futures=[pool.submit(policy,i) for i in range(count)]
            try:report['controllers']=[f.result() for f in futures]
            except BaseException:
                if session.process.poll() is None:os.killpg(session.process.pid,signal.SIGINT)
                raise
        session.wait();report['status']='executed'
    except BaseException as exc:report.update(status='failed',error=repr(exc));raise
    finally:session.close();report['shutdown']=session.report.get('shutdown');save()
    audit=write_audit(output)
    if not audit['execution_integrity_passed']:raise RuntimeError('Native material batch integrity failed')
    return [dict(world=r['world'],candidate=specimens['specimens'][r['world']]['id'],measurement=retrieved_measurement(r['public_observation'])) for r in report['controllers']]

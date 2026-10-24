"""Qualify actual variable-mass native bodies and published compression jobs."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import csv
import hashlib
import io
import json
from pathlib import Path
import signal
import os
import sys
import zipfile
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from labenv.native_session_client import NativeLabSession
from labenv.native_materials_reference import command
from labenv.native_session_audit import write_audit
from scripts.recorded_materials import PARAMETERS_SHA256


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',type=Path,required=True)
    p.add_argument('--stage',choices=('balance','workflow'),default='balance');p.add_argument('--cameras',action='store_true')
    a=p.parse_args();out=a.output.resolve();out.mkdir(parents=True,exist_ok=False)
    with zipfile.ZipFile(ROOT/'.cache/datasets/CrossedBarrel.zip') as archive:raw=archive.read('parameterspace.csv')
    if hashlib.sha256(raw).hexdigest()!=PARAMETERS_SHA256:raise ValueError('Published table changed')
    rows=[{k.strip():v for k,v in row.items()} for row in csv.DictReader(io.StringIO(raw.decode('utf-8-sig')))]
    rows=[r for r in rows if int(r['campaignid'])==3 and float(r['mass'])>0 and float(r['toughness'])>=0]
    chosen=[min(rows,key=lambda r:float(r['mass'])),max(rows,key=lambda r:float(r['mass']))]
    specimens=dict(schema_version='native-specimens-1',specimens=[dict(id=f'specimen-{i}',mass_kg=float(r['mass'])/1000,
        compression=dict(campaign=3,**{k:float(r[k]) for k in ('n','theta','r','t')})) for i,r in enumerate(chosen)])
    (out/'specimens.json').write_text(json.dumps(specimens,indent=2)+'\n')
    sources=[Path(__file__),ROOT/'labenv/native_materials_reference.py']
    for f in sources:(out/f.name).write_bytes(f.read_bytes())
    report=dict(status='starting',stage=a.stage,profile='reference',controller='public_sensor_reference',num_worlds=2,episodes_per_world=1,
        process_provider='recorded_compression',source_sha256={f.name:hashlib.sha256(f.read_bytes()).hexdigest() for f in sources},scope=__doc__)
    def save():(out/'qualification.json').write_text(json.dumps(report,indent=2)+'\n')
    def interrupted(signum,frame):raise KeyboardInterrupt('Owned specimen qualification interrupted')
    signal.signal(signal.SIGTERM,interrupted)
    session=NativeLabSession(out/'session',num_worlds=2,command_budget=12,stage=a.stage,port=0,cameras=a.cameras,
        specimens=out/'specimens.json',process_provider='recorded_compression')
    def policy(world):
        client=session.client(world);obs,_=client.reset()
        while True:
            obs,_,terminated,truncated,info=client.step(command(obs))
            if terminated or truncated:return dict(world=world,terminal_evaluation=info['terminal_evaluation'])
    try:
        save();session.start();report['status']='running';save()
        with ThreadPoolExecutor(max_workers=2) as pool:
            futures=[pool.submit(policy,i) for i in range(2)]
            try:report['controllers']=[f.result() for f in futures]
            except BaseException:
                if session.process.poll() is None:os.killpg(session.process.pid,signal.SIGINT)
                raise
        session.wait();report['status']='executed'
    except BaseException as exc:report.update(status='failed',error=repr(exc));raise
    finally:session.close();report['shutdown']=session.report.get('shutdown');save()
    audit=write_audit(out);print(audit['status'],len(audit['checks']),'checks',flush=True)
    if not audit['execution_integrity_passed']:raise RuntimeError('Specimen qualification integrity failed')


if __name__=='__main__':main()

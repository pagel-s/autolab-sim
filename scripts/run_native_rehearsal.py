"""One-command physical rehearsal -> real model revision -> separate mobile labs.

Run under reports/.lab-gpu-owner.lock. A supplied initial proposal is explicitly
scripted; without one the real model chooses both the proposal and whether to
rehearse. Model and simulator GPU ownership is sequential. No video is produced.
"""
import argparse
import hashlib
import json
import os
import signal
import socket
import subprocess
import sys
import time
import urllib.request
from datetime import datetime,timezone
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from labenv.native_scientific_plan import compile_plan
from labenv.native_experiment_audit import audit


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--output',type=Path,required=True);p.add_argument('--initial-proposal',type=Path)
    p.add_argument('--model-path',type=Path,default=ROOT/'.cache/models/models--Qwen--Qwen3-14B/snapshots/40c069824f4251a91eefaf281ebe4c544efd3e18')
    p.add_argument('--model',default='qwen3-14b-nf4');p.add_argument('--model-revision',default='40c069824f4251a91eefaf281ebe4c544efd3e18')
    p.add_argument('--port',type=int,default=8790);p.add_argument('--cameras',action='store_true')
    p.add_argument('--thinking',action='store_true',help='Enable declared bounded reasoning in the local model')
    p.add_argument('--require-physical-gate',type=Path,help='Refuse execution unless this reference archive-approach qualification passed')
    p.add_argument('--rehearsal-stage',choices=('balance','workflow'),default='balance',help='Instrument fixture or complete mobile workflow in development worlds')
    p.add_argument('--final-cases',type=Path,default=ROOT/'configs/experiments/native-heldout-fixtures.json')
    a=p.parse_args();a.output=a.output.resolve();a.output.mkdir(parents=True,exist_ok=False)
    def interrupted(signum,frame):raise KeyboardInterrupt('Owned scientific campaign interrupted')
    signal.signal(signal.SIGTERM,interrupted)
    report=dict(status='running',started_utc=datetime.now(timezone.utc).isoformat(),phases=[],
                proposal_origin='supplied protocol; not model authored' if a.initial_proposal else 'model authored',
                scope='One bounded scientific-plan transfer; no comparative benefit or broad autonomy claim',
                final_cases_sha256=hashlib.sha256(a.final_cases.read_bytes()).hexdigest(),thinking=a.thinking,
                development_stage=a.rehearsal_stage)
    source=Path(__file__).read_bytes()
    auditor_source=(ROOT/'labenv/native_experiment_audit.py').read_bytes()
    (a.output/'frozen-final-cases.json').write_bytes(a.final_cases.read_bytes())
    server=None;server_log=None
    def save():
        temp=a.output/'campaign.tmp';temp.write_text(json.dumps(report,indent=2)+'\n');temp.replace(a.output/'campaign.json')
    def execute(name,cmd):
        phase=dict(name=name,command=[str(v) for v in cmd],started_utc=datetime.now(timezone.utc).isoformat())
        report['phases'].append(phase);save()
        print('NATIVE CAMPAIGN',name,flush=True)
        with (a.output/(name+'.log')).open('w') as log:
            child=subprocess.Popen(cmd,cwd=ROOT,stdout=log,stderr=subprocess.STDOUT,
                                   start_new_session=True,env={**os.environ,'OMNI_KIT_ACCEPT_EULA':'yes'})
            phase['owned_pid']=child.pid;save()
            try:child.wait()
            except BaseException:
                # Stop only our process group. SIGINT lets the native wrapper
                # preserve its failure-path physical evidence and sources.
                if child.poll() is None:
                    os.killpg(child.pid,signal.SIGINT)
                    try:child.wait(timeout=20)
                    except subprocess.TimeoutExpired:
                        os.killpg(child.pid,signal.SIGTERM)
                        try:child.wait(timeout=10)
                        except subprocess.TimeoutExpired:os.killpg(child.pid,signal.SIGKILL);child.wait(timeout=10)
                phase.update(returncode=child.returncode,interrupted=True,finished_utc=datetime.now(timezone.utc).isoformat());save()
                raise
        phase.update(returncode=child.returncode,finished_utc=datetime.now(timezone.utc).isoformat());save()
        if child.returncode:raise RuntimeError(f'{name} failed; inspect its retained log and artifacts')
    def stop_model():
        nonlocal server,server_log
        if server is None:return
        process=server
        if process.poll() is None:
            process.send_signal(signal.SIGINT)
            try:process.wait(timeout=20)
            except subprocess.TimeoutExpired:
                process.terminate()
                try:process.wait(timeout=10)
                except subprocess.TimeoutExpired:process.kill();process.wait(timeout=10)
        report.setdefault('owned_model_shutdowns',[]).append(dict(pid=process.pid,returncode=process.returncode,stopped=process.poll() is not None))
        server=None
        if server_log:server_log.close();server_log=None
        save()
    def plan(name,rehearsal=None,previous=None):
        nonlocal server,server_log
        # Refuse a foreign listener instead of silently using another model.
        with socket.socket() as probe:
            probe.setsockopt(socket.SOL_SOCKET,socket.SO_REUSEADDR,1)
            probe.bind(('127.0.0.1',a.port))
        service=a.output/(name+'-model')
        server_log=(a.output/(name+'-model.log')).open('w')
        model_command=[str(ROOT/'.venv-cosmos3/bin/python'),'-u',str(ROOT/'scripts/serve_local_quantized_agent.py'),
            '--model-path',str(a.model_path),'--model-id',a.model,'--revision',a.model_revision,
            '--port',str(a.port),'--output',str(service)]
        if a.thinking:model_command+=['--thinking','--thought-token-cap','384']
        server=subprocess.Popen(model_command,cwd=ROOT,stdout=server_log,stderr=subprocess.STDOUT)
        report.setdefault('owned_model_pids',[]).append(server.pid);save()
        deadline=time.monotonic()+180
        while True:
            if server.poll() is not None:raise RuntimeError('Owned model service exited before readiness')
            try:
                with urllib.request.urlopen(f'http://127.0.0.1:{a.port}/health',timeout=2) as r:health=json.load(r)
                if health.get('status')=='ready' and health.get('model')==a.model and health.get('revision')==a.model_revision:break
            except (OSError,ValueError):pass
            if time.monotonic()>deadline:raise RuntimeError('Owned model startup timed out')
            time.sleep(1)
        output=a.output/name
        cmd=[sys.executable,str(ROOT/'scripts/plan_native_experiment.py'),'--model-endpoint',f'http://127.0.0.1:{a.port}/v1',
             '--model',a.model,'--model-revision',a.model_revision,'--output',str(output)]
        if rehearsal:cmd+=['--public-rehearsal',str(rehearsal),'--previous-plan',str(previous)]
        try:execute(name,cmd)
        finally:stop_model()
        return output/'plan.json',json.loads((output/'planning.json').read_text())['decision']
    def physical(name,chosen,stage,cases=None):
        output=a.output/name
        cmd=[str(ROOT/'vendor/IsaacLab-Arena/.venv/bin/python'),str(ROOT/'scripts/qualify_native_labs.py'),
             '--num-envs','4','--stage',stage,'--start-docked','--science-plan',str(chosen),'--output',str(output)]
        if a.cameras:cmd+=['--cameras']
        if cases:cmd+=['--physical-cases',str(cases)]
        execute(name,cmd)
        result=json.loads((output/'qualification.json').read_text())
        if result.get('status')!='evaluated' or result.get('operations_completed') is not True:
            raise RuntimeError(f'{name} did not complete physical operations')
        audited=audit(result)
        audited['qualification_sha256']=hashlib.sha256((output/'qualification.json').read_bytes()).hexdigest()
        audited['audit_source_sha256']=hashlib.sha256(auditor_source).hexdigest()
        (output/'experiment-audit.json').write_text(json.dumps(audited,indent=2)+'\n')
        if not audited['operation_integrity_passed']:raise RuntimeError(f'{name} failed independent operation/plan integrity checks')
        return result
    try:
        if a.require_physical_gate:
            gate_raw=a.require_physical_gate.read_bytes();gate=json.loads(gate_raw)
            if (gate.get('status')!='archive_passed' or gate.get('num_envs')!=4
                    or gate.get('source_sha256',{}).get('native_navigation.py')!=hashlib.sha256((ROOT/'labenv/native_navigation.py').read_bytes()).hexdigest()):
                raise RuntimeError('Required physical archive approach is not qualified for the current navigation controller')
            report['physical_approach_gate']=dict(path=str(a.require_physical_gate),sha256=hashlib.sha256(gate_raw).hexdigest());save()
        if a.initial_proposal:
            chosen=a.output/'initial-plan.json';proposal=json.loads(a.initial_proposal.read_text());compile_plan(proposal)
            chosen.write_text(json.dumps(proposal,indent=2)+'\n');rehearse=True
        else:
            chosen,decision=plan('initial-planning');rehearse=decision['request_rehearsal']
        report['rehearsal_requested']=rehearse;save()
        if rehearse:
            development=physical('development-rehearsal',chosen,a.rehearsal_stage)
            report['development_summary']={k:development.get(k) for k in ('operations_completed','scientific_valid_worlds','scientific_invalid_worlds')};save()
            chosen,decision=plan('revised-planning',a.output/'development-rehearsal/public-observations.json',chosen)
            report['model_rationale']=decision['rationale'];save()
        final=physical('final-execution',chosen,'workflow',a.output/'frozen-final-cases.json')
        report.update(status='completed',final_summary={k:final.get(k) for k in ('operations_completed','scientific_valid_worlds','scientific_invalid_worlds','reset_isolation')},
                      final_plan_sha256=final['scientific_plan_sha256'])
    except BaseException as exc:
        report.update(status='failed',error=repr(exc));raise
    finally:
        stop_model()
        (a.output/Path(__file__).name).write_bytes(source)
        (a.output/'native_experiment_audit.py').write_bytes(auditor_source)
        report.update(harness_sha256=hashlib.sha256(source).hexdigest(),finished_utc=datetime.now(timezone.utc).isoformat());save()
    print(json.dumps(report,indent=2))


if __name__=='__main__':main()

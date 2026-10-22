"""Run pinned local scientific agents in separate native-world episode contexts.

No external model endpoint, replacement policy, implicit recovery or inference
retry. The actual local model chooses every instrument command. Device refusal
and budget truncation are normal outcomes; independent audits score them later.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import os
from pathlib import Path
import signal
import socket
import subprocess
import sys
import time
import traceback
from urllib.request import urlopen

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from labenv.native_session_client import NativeLabSession
from labenv.native_agent import NativeScientificAgent
from labenv.remote_model import RemoteTextModel

CHECKPOINTS={
 '14b':('qwen3-14b-nf4','Qwen3-14B','40c069824f4251a91eefaf281ebe4c544efd3e18'),
 '4b':('qwen3-4b-instruct-nf4','Qwen3-4B-Instruct-2507','cdbee75f17c01a7cc42f958dc650907174af0554')}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--output',type=Path,required=True);p.add_argument('--checkpoint',choices=CHECKPOINTS,default='14b')
    p.add_argument('--stage',choices=('balance','workflow'),default='workflow')
    p.add_argument('--num-worlds',type=int,default=2);p.add_argument('--episodes-per-world',type=int,default=1)
    p.add_argument('--command-budget',type=int,default=12);p.add_argument('--thinking',action='store_true')
    p.add_argument('--physical-cases',type=Path);p.add_argument('--cameras',action='store_true');p.add_argument('--model-port',type=int,default=8790)
    a=p.parse_args();model,name,revision=CHECKPOINTS[a.checkpoint]
    if not 1<=a.num_worlds<=16 or not 1<=a.episodes_per_world<=64 or not 1<=a.command_budget<=20:p.error('World/episode/command budget outside supported limits')
    if not 1<=a.model_port<=65535:p.error('Explicit valid local model port required')
    model_path=ROOT/f'.cache/models/models--Qwen--{name}/snapshots/{revision}'
    if not model_path.is_dir():p.error('Pinned local checkpoint is not present; no download or model fallback')
    output=a.output.resolve();output.mkdir(parents=True,exist_ok=False)
    sources=[Path(__file__),*(ROOT/'labenv'/n for n in ('native_agent.py','remote_model.py','model_choice.py','choice_reasoning.py'))]
    for source in sources:(output/source.name).write_bytes(source.read_bytes())
    report=dict(status='starting',controller='local_model',profile='model',stage=a.stage,
        model=model,model_revision=revision,model_origin='Pinned cached local checkpoint only',
        num_worlds=a.num_worlds,episodes_per_world=a.episodes_per_world,command_budget=a.command_budget,
        thinking=a.thinking,source_sha256={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in sources},scope=__doc__)
    def save():
        t=output/'qualification.tmp';t.write_text(json.dumps(report,indent=2)+'\n');t.replace(output/'qualification.json')
    save();session=NativeLabSession(output/'session',num_worlds=a.num_worlds,episodes_per_world=a.episodes_per_world,
        command_budget=a.command_budget,stage=a.stage,port=0,cameras=a.cameras,physical_cases=a.physical_cases)
    process=None;log=None;started=time.monotonic()
    def interrupted(signum,frame):raise KeyboardInterrupt('Owned native local-agent session interrupted')
    signal.signal(signal.SIGTERM,interrupted)
    try:
        session.start()
        with socket.socket() as probe:probe.setsockopt(socket.SOL_SOCKET,socket.SO_REUSEADDR,1);probe.bind(('127.0.0.1',a.model_port))
        command=[str(ROOT/'.venv-cosmos3/bin/python'),str(ROOT/'scripts/serve_local_quantized_agent.py'),
            '--model-path',str(model_path),'--model-id',model,'--revision',revision,
            '--port',str(a.model_port),'--output',str(output/'model')]
        if a.thinking:command+=['--thinking','--thought-token-cap','512','--max-output-tokens','2048']
        log=(output/'model.log').open('w')
        process=subprocess.Popen(command,cwd=ROOT,stdout=log,stderr=subprocess.STDOUT,start_new_session=True,**session.lease.child_options())
        report.update(status='loading_local_model',owned_model_pid=process.pid,model_command=command);save()
        deadline=time.monotonic()+240
        while time.monotonic()<deadline:
            if process.poll() is not None:raise RuntimeError('Owned local model exited during startup')
            if session.process.poll() is not None:raise RuntimeError('Native physical worker exited during local model startup')
            try:
                with urlopen(f'http://127.0.0.1:{a.model_port}/health',timeout=2) as response:health=json.load(response)
                if health.get('model')!=model or health.get('revision')!=revision:raise RuntimeError('Local model endpoint identity mismatch')
                if health.get('status')=='ready':break
            except OSError:pass
            time.sleep(.1)
        else:raise TimeoutError('Owned local model startup deadline expired')
        report.update(status='running',model_health=health);save()
        def policy(world):
            client=session.client(world);terminals=[]
            for epoch in range(a.episodes_per_world):
                agent=NativeScientificAgent(RemoteTextModel(f'http://127.0.0.1:{a.model_port}/v1',model,key_environment='AUTOLAB_LOCAL_NO_KEY'),
                    revision,world,output/f'agent-world-{world}-epoch-{epoch}.json',explain=not a.thinking,
                    max_actions=a.command_budget,choice_token_cap=1536 if a.thinking else 64)
                obs,info=client.reset()
                if info['epoch']!=epoch:raise RuntimeError('Wrong independent episode identity')
                while True:
                    try:command=agent.act(obs)
                    except Exception:
                        # Explicitly end only this world at its released boundary.
                        # Preserve failed inference; never replace its decision.
                        terminals.append(client.abort('policy_error'));break
                    obs,reward,terminated,truncated,info=client.step(command)
                    if terminated or truncated:terminals.append(info['terminal_evaluation']);break
            return dict(world=world,episodes=terminals)
        with ThreadPoolExecutor(max_workers=a.num_worlds) as pool:
            futures=[pool.submit(policy,i) for i in range(a.num_worlds)]
            try:report['controllers']=[f.result() for f in futures]
            except BaseException:
                # Stop the owned transports before joining controller threads.
                # Otherwise a failed sibling could leave a long HTTP wait alive.
                if session.process.poll() is None:os.killpg(session.process.pid,signal.SIGINT)
                if process.poll() is None:os.killpg(process.pid,signal.SIGINT)
                raise
        session.wait(timeout=60);report['status']='executed'
    except BaseException as exc:
        report.update(status='failed',error=repr(exc),traceback=traceback.format_exc());raise
    finally:
        if process is not None:
            if process.poll() is None:
                os.killpg(process.pid,signal.SIGINT)
                try:process.wait(timeout=20)
                except subprocess.TimeoutExpired:os.killpg(process.pid,signal.SIGKILL);process.wait(timeout=5)
            report['owned_model_shutdown']=dict(pid=process.pid,stopped=process.poll() is not None,returncode=process.returncode)
        if log is not None:log.close()
        session.close();report.update(seconds=time.monotonic()-started,shutdown=session.report.get('shutdown'));save()
    from labenv.native_session_audit import write_audit
    audit=write_audit(output)
    print('LOCAL NATIVE SESSION',audit['status'],str(output),flush=True)
    if not audit['execution_integrity_passed']:raise RuntimeError('Native local-agent evidence audit failed')


if __name__=='__main__':main()

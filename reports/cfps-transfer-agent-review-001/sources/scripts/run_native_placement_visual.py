"""Pinned local Cosmos controls actual native loading/regrasp/science episodes.

Initial placement evidence comes from the actual cameras; exact positions and
handoff events are omitted uniformly from model inputs. Every selected command
is executed unchanged. No recovery policy, retry or external endpoint is used.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import os
from pathlib import Path
import signal
import sys
import time

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from labenv.native_placement import validate_placement_cases
from labenv.native_session_client import NativeLabSession
from labenv.native_placement_agent import NativePlacementVisualAgent
from labenv.owned_native_vision import OwnedNativeVision
from labenv.remote_model import RemoteTextModel
from labenv.gpu_lease import GpuLease


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--stage',choices=('balance','workflow'),default='workflow')
    parser.add_argument('--cases',type=Path,default=ROOT/'configs/native-placement-visual-development.json')
    parser.add_argument('--command-budget',type=int,default=12)
    parser.add_argument('--model-port',type=int,default=8790)
    parser.add_argument('--require-qualification',type=Path,default=ROOT/'reports/native-placement-mobile-002',
        help='Completed full-mobile reference placement qualification required before launching physics')
    args=parser.parse_args();cases=json.loads(args.cases.read_text());count=len(cases['cases']);validate_placement_cases(cases,count)
    if not 1<=count<=2 or not 1<=args.command_budget<=20 or not 1<=args.model_port<=65535:parser.error('Bounded worlds, commands and local port required')
    output=args.output.resolve();output.mkdir(parents=True,exist_ok=False)
    sources=[Path(__file__),*(ROOT/'labenv'/name for name in ('native_placement_agent.py','native_agent.py','native_visual_agent.py',
        'remote_model.py','model_choice.py','owned_native_vision.py','gpu_lease.py','cosmos_prompt.py'))]
    for source in sources:(output/source.name).write_bytes(source.read_bytes())
    (output/'frozen-placement-cases.json').write_bytes(args.cases.read_bytes())
    session=NativeLabSession(output/'session',num_worlds=count,command_budget=args.command_budget,stage=args.stage,
        port=0,cameras=True,diagnostic_views=True,placement_cases=output/'frozen-placement-cases.json')
    vision=OwnedNativeVision(output/'model',session.lease,port=args.model_port)
    lease=GpuLease.from_environment(ROOT/'reports/.lab-gpu-owner.lock',legacy_flock=True)
    report=dict(status='waiting_for_gpu_lease',controller='native_placement_visual',profile='visual-placement',stage=args.stage,
        num_worlds=count,episodes_per_world=1,command_budget=args.command_budget,local_models_only=True,
        model=vision.model,model_revision=vision.revision,source_sha256={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in sources},scope=__doc__)
    def save():
        temp=output/'qualification.tmp';temp.write_text(json.dumps(report,indent=2)+'\n');temp.replace(output/'qualification.json')
    def interrupted(signum,frame):raise KeyboardInterrupt('Owned native placement vision interrupted')
    signal.signal(signal.SIGTERM,interrupted)
    def policy(world):
        client=session.client(world);observation,_=client.reset()
        agent=NativePlacementVisualAgent(RemoteTextModel(f'http://127.0.0.1:{args.model_port}/v1',vision.model,
            key_environment='AUTOLAB_LOCAL_NO_KEY',temperature=.6),vision.revision,world,
            output/f'agent-world-{world}-epoch-0.json',camera_endpoint=f'http://127.0.0.1:{session.port}',describe=True,max_actions=args.command_budget)
        while True:
            try:command=agent.act(observation)
            except Exception as exc:
                terminal=client.abort('policy_error')
                return dict(world=world,terminal_evaluation=terminal,policy_error=repr(exc))
            observation,reward,terminated,truncated,info=client.step(command)
            if terminated or truncated:return dict(world=world,terminal_evaluation=info['terminal_evaluation'])
    try:
        save();lease.acquire();report.update(status='checking_physical_qualification',gpu_lease=lease.metadata());save()
        # The preceding owner releases its lease before writing the CPU audit.
        # Wait only for that derived artifact; no worker is restarted here.
        gate=args.require_qualification.resolve();deadline=time.monotonic()+30
        while True:
            try:gate_raw=(gate/'session-audit.json').read_bytes();gate_audit=json.loads(gate_raw);break
            except (OSError,ValueError):
                if time.monotonic()>deadline:raise RuntimeError('Required full-mobile placement qualification unavailable')
                time.sleep(.1)
        inputs=gate_audit.get('input_sha256',{});physical=json.loads((gate/'session/physical/qualification.json').read_text())
        if (not gate_audit.get('execution_integrity_passed') or gate_audit.get('scientific_valid_episodes')!=3
                or gate_audit.get('scientific_unscored_episodes')!=1 or physical.get('requested_stage')!='workflow'
                or not inputs or not all((gate/name).resolve().is_relative_to(gate) and hashlib.sha256((gate/name).read_bytes()).hexdigest()==sha for name,sha in inputs.items())
                or physical.get('source_sha256',{}).get('native_lab_runner.py')!=hashlib.sha256((ROOT/'labenv/native_lab_runner.py').read_bytes()).hexdigest()):
            raise RuntimeError('Required physical placement gate is unqualified, stale or from a different runner')
        (output/'frozen-physical-gate-audit.json').write_bytes(gate_raw)
        report['required_physical_gate']=dict(path=str(gate.relative_to(ROOT)),audit_sha256=hashlib.sha256(gate_raw).hexdigest());save()
        session.lease=GpuLease(ROOT/'reports/.lab-gpu-owner.lock',inherited_fd=lease.fd)
        vision.lease=session.lease
        session.start();report.update(status='loading_local_model');save()
        from scripts.qualify_parallel_facilities import gpu_memory
        memory=gpu_memory();report['pre_model_gpu_memory']=memory;save()
        if memory['free_mib']<7*1024:raise RuntimeError('Native model requires at least 7 GiB free after SDK startup')
        vision.start();report.update(status='running',owned_model_pid=vision.process.pid);save()
        with ThreadPoolExecutor(max_workers=count) as pool:
            futures=[pool.submit(policy,i) for i in range(count)]
            try:report['controllers']=[f.result() for f in futures]
            except BaseException:
                if session.process.poll() is None:os.killpg(session.process.pid,signal.SIGINT)
                if vision.process is not None and vision.process.poll() is None:os.killpg(vision.process.pid,signal.SIGINT)
                raise
        session.wait();report['status']='executed'
    except BaseException as exc:report.update(status='failed',error=repr(exc));raise
    finally:
        vision.close();session.close();lease.close();report.update(owned_model_shutdown=vision.manifest.get('shutdown'),shutdown=session.report.get('shutdown'));save()
    from labenv.native_placement_model_audit import write_audit
    result=write_audit(output)
    print('NATIVE PLACEMENT VISION',result['status'],result.get('useful_recovery_executed'),flush=True)
    if not result['execution_integrity_passed']:raise RuntimeError('Native placement visual evidence audit failed')


if __name__=='__main__':main()

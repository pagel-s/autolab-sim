"""Exercise independent native episodes with explicit, fallible reference policies.

One owning native GPU process, separate public clients and per-world resets.
The reset profile deliberately truncates world 0's first episode. Qualification
of execution integrity must not be presented as success of that bad policy.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import signal
from pathlib import Path
import sys
import time
import traceback

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from labenv.native_session_client import NativeLabSession
from labenv.gpu_lease import watch_owning_parent


def reference_command(obs):
    state=next(o for o in obs['observations'] if o['type']=='instrument_state')
    revision=state['support_revision']
    sensors=[o for o in obs['observations'] if o['type']=='external_support_sensor' and o['revision']==revision]
    if not state['mass_current']:
        # A refused acquisition exposes a device result rather than an old mass.
        outcomes=[o for o in obs['observations'] if o['type']=='command_result']
        if outcomes and outcomes[-1]['status']=='measurement_refused' and not sensors:
            return dict(action='inspect_support')
        if sensors and sensors[-1]['force_N']>.005:return dict(action='withdraw_support')
        return dict(action='weigh')
    if not sensors:return dict(action='inspect_support')
    if sensors[-1]['force_N']>.005:return dict(action='withdraw_support')
    if not state['assay_current']:return dict(action='elastic_test',force_N=-30.)
    return dict(action='accept_result')


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--stage',choices=('balance','workflow'),default='balance')
    parser.add_argument('--profile',choices=('reference','refusal','provider-refusal','budget','reset','support-endpoint'),default='reset')
    parser.add_argument('--num-worlds',type=int,default=2)
    parser.add_argument('--command-budget',type=int,default=12)
    parser.add_argument('--port',type=int,default=0)
    parser.add_argument('--cameras',action='store_true')
    parser.add_argument('--interface',choices=('native','gym','arena-policy'),default='gym')
    parser.add_argument('--process-provider',choices=('linear','hyperelastic'),default='linear')
    args=parser.parse_args()
    if args.profile=='provider-refusal' and args.process_provider!='hyperelastic':parser.error('Provider-refusal qualification requires the bounded hyperelastic provider')
    output=args.output.resolve();output.mkdir(parents=True,exist_ok=False)
    epochs=2 if args.profile in ('reset','support-endpoint') else 1
    source=Path(__file__).read_bytes();(output/'qualify_native_session.py').write_bytes(source)
    report=dict(status='starting',profile=args.profile,stage=args.stage,num_worlds=args.num_worlds,
        episodes_per_world=epochs,controller='public_sensor_reference',interface=args.interface,process_provider=args.process_provider,
        source_sha256={'qualify_native_session.py':hashlib.sha256(source).hexdigest()},
        scope=__doc__)
    if args.interface in ('gym','arena-policy'):
        source=(ROOT/'labenv/native_gym.py').read_bytes();(output/'native_gym.py').write_bytes(source)
        report['source_sha256']['native_gym.py']=hashlib.sha256(source).hexdigest()
    if args.interface=='arena-policy':
        sys.path.insert(0,str(ROOT/'vendor/IsaacLab-Arena'))
        from integrations.arena.native_scientific_policy import NativeScientificPolicy
        from isaaclab_arena.policy.policy_base import PolicyBase
        import inspect
        for name,file in (('native_scientific_policy.py',Path(inspect.getfile(NativeScientificPolicy))),('upstream_policy_base.py',Path(inspect.getfile(PolicyBase)))):
            raw=file.read_bytes();(output/name).write_bytes(raw);report['source_sha256'][name]=hashlib.sha256(raw).hexdigest()
        report['arena_scope']='Actual upstream PolicyBase interface with a high-level Gym client. Not Arena manager registration or the upstream rollout_policy runner.'
    def save():
        temp=output/'qualification.tmp';temp.write_text(json.dumps(report,indent=2)+'\n');temp.replace(output/'qualification.json')
    def interrupted(signum,_frame):
        report['interruption_signal']=signum
        raise KeyboardInterrupt('Owned native session interrupted by signal '+str(signum))
    signal.signal(signal.SIGINT,interrupted);signal.signal(signal.SIGTERM,interrupted);watch_owning_parent()
    save();session=NativeLabSession(output/'session',num_worlds=args.num_worlds,
        episodes_per_world=epochs,command_budget=args.command_budget,stage=args.stage,
        port=args.port,cameras=args.cameras,process_provider=args.process_provider)
    def policy(world):
        client=session.client(world);terminals=[]
        env=None;arena_policy=None
        if args.interface in ('gym','arena-policy'):
            from labenv.native_gym import NativeScientificEnv,ACTIONS
            env=NativeScientificEnv(client)
            if args.interface=='arena-policy':arena_policy=NativeScientificPolicy()
        for epoch in range(epochs):
            obs,info=(env.reset() if env else client.reset())
            encoded=obs
            if env:obs=info['public_observation']
            if arena_policy:arena_policy.reset()
            if info['epoch']!=epoch:raise RuntimeError('Unexpected reset epoch')
            while True:
                attempt=len(obs['commands'])
                deliberately_bad=world==0 and epoch==0 and args.profile in ('budget','reset')
                forced_refusal=world==0 and args.profile=='refusal' and attempt==0
                if args.profile=='support-endpoint':
                    sequence=([dict(action='weigh'),dict(action='withdraw_support'),dict(action='weigh'),
                        dict(action='elastic_test',force_N=-30.),dict(action='withdraw_support'),dict(action='inspect_support'),dict(action='accept_result')]
                        if world%2==0 else [dict(action='withdraw_support'),dict(action='withdraw_support'),dict(action='accept_result'),
                            dict(action='weigh'),dict(action='elastic_test',force_N=-30.),dict(action='accept_result')])
                    command=sequence[attempt]
                elif deliberately_bad or forced_refusal:command=dict(action='accept_result')
                elif world==0 and args.profile=='provider-refusal' and attempt==0:command=dict(action='elastic_test',force_N=-50000.)
                elif arena_policy:command=ACTIONS[int(arena_policy.get_action(env,encoded).item())]
                else:command=reference_command(obs)
                if env:
                    encoded,reward,terminated,truncated,info=env.step(ACTIONS.index(command));obs=info['public_observation']
                else:obs,reward,terminated,truncated,info=client.step(command)
                if terminated or truncated:
                    terminals.append(info['terminal_evaluation']);break
        if env:env.close()
        return dict(world=world,episodes=terminals,gym_observation_spaces_checked=env is not None,
            arena_policy_actions=arena_policy.actions if arena_policy else None,
            arena_policy_resets=arena_policy.reset_events if arena_policy else None)
    start=time.monotonic()
    try:
        session.start();report.update(status='running',endpoint=f'http://127.0.0.1:{session.port}');save()
        with ThreadPoolExecutor(max_workers=args.num_worlds) as pool:
            futures=[pool.submit(policy,i) for i in range(args.num_worlds)]
            report['controllers']=[f.result() for f in futures]
        session.wait(timeout=60.)
        report['status']='executed'
    except BaseException as exc:
        report.update(status='failed',error=repr(exc),traceback=traceback.format_exc())
        raise
    finally:
        session.close()
        report.update(seconds=time.monotonic()-start,shutdown=session.report.get('shutdown'));save()
    from labenv.native_session_audit import write_audit
    audit=write_audit(output)
    if not audit['execution_integrity_passed']:raise RuntimeError('Native episode execution audit failed')
    print('NATIVE SESSION',audit['status'],str(output),flush=True)


if __name__=='__main__':main()

"""Real upstream runner with software clients; no GPU physics or science claim."""
from datetime import datetime,timezone
import hashlib
import inspect
import json
import os
from pathlib import Path
import sys
import traceback

OUT=Path(__file__).resolve().parent;ROOT=OUT.parents[1]
sys.path.insert(0,str(ROOT));sys.path.insert(0,str(ROOT/'vendor/IsaacLab-Arena'));sys.path.insert(0,str(ROOT/'tests'))
report=dict(status='running',scope=__doc__,physical_qualification=False,simulation_app_requested=False,
    cuda_devices_hidden=os.environ.get('CUDA_VISIBLE_DEVICES')=='',started_utc=datetime.now(timezone.utc).isoformat(),
    eula_approval_sha256=hashlib.sha256((ROOT/'reports/arena-runtime-import-002/approval.json').read_bytes()).hexdigest(),source_sha256={})
env=None
try:
    assert os.environ.get('OMNI_KIT_ACCEPT_EULA')=='YES' and report['cuda_devices_hidden']
    from isaaclab_arena.evaluation.policy_runner import rollout_policy
    from isaaclab_arena.metrics.metrics_logger import metrics_to_plain_python_types
    from isaaclab_arena.policy.policy_base import PolicyBase
    from integrations.arena.furnished_room import ArenaRoomBatch,FurnishedRoomReferencePolicy
    from labenv.room_gym import NativeRoomEnv
    from labenv.room_arena_audit import assess_delivery
    from test_room_gym import Client,PORTS
    clients=[Client(0),Client(1)]
    env=ArenaRoomBatch([NativeRoomEnv(c,PORTS)for c in clients],2,output=OUT/'batch.json')
    policy=FurnishedRoomReferencePolicy(refusal_control=False,output=OUT/'policy.json')
    result=rollout_policy(env,policy,num_steps=None,num_episodes=4)
    policy_record=json.loads((OUT/'policy.json').read_text());batch=json.loads((OUT/'batch.json').read_text())
    traces={i:dict(events=c.trace)for i,c in enumerate(clients)}
    checks=assess_delivery(batch,policy_record,traces,PORTS,refusal_control=False)
    checks.extend([dict(name='actual_upstream_policy_subclass',passed=isinstance(policy,PolicyBase)),
        dict(name='selection_is_not_claimed_as_delivery',passed=policy_record['selections_establish_delivery']is False),
        dict(name='complete_software_fixture_episode_count',passed=result.num_episodes==4)])
    for value in(rollout_policy,PolicyBase,FurnishedRoomReferencePolicy,NativeRoomEnv,assess_delivery,Client):
        path=Path(inspect.getfile(value)).resolve();report['source_sha256'][str(path.relative_to(ROOT))]=hashlib.sha256(path.read_bytes()).hexdigest()
    trace_source=ROOT/'labenv/policy_trace.py';report['source_sha256'][str(trace_source.relative_to(ROOT))]=hashlib.sha256(trace_source.read_bytes()).hexdigest()
    report.update(status='passed'if all(c['passed']for c in checks)else'failed',checks=checks,
        metrics=metrics_to_plain_python_types(result),upstream_runner=rollout_policy.__module__+'.'+rollout_policy.__name__)
except BaseException as exc:
    report.update(status='failed',error=repr(exc),traceback=traceback.format_exc());raise
finally:
    if env is not None:env.close()
    report['finished_utc']=datetime.now(timezone.utc).isoformat();(OUT/'qualification.json').write_text(json.dumps(report,indent=2)+'\n')
    print('ARENA POLICY TRACE',report['status'],flush=True)
if report['status']!='passed':raise SystemExit(1)

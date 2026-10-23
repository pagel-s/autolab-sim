"""Execute an audited local-model procedure unchanged in fresh physical rooms.

This is a continuation of recorded developmental authorship/revision, not a new
agent-selected rehearsal campaign or a matched estimate of rehearsal benefit.
No model is called, no command is repaired, and failures remain unscored/invalid.
"""
import argparse
from datetime import datetime,timezone
import hashlib
import json
import os
from pathlib import Path
import signal
import sys
import traceback

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from labenv.gpu_lease import GpuLease,watch_owning_parent
from labenv.native_scientific_plan import validate_physical_cases
from labenv.owned_job_dependency import wait_for_owner
from labenv.owned_command import watch_parent
from labenv.room_probe_transfer import load_probed_plan,assert_bound_inputs
from labenv.room_rehearsal_session import execute
from labenv.room_worlds import freeze_bundle,load_bundle
from scripts.run_room_session_agents import qualified_bundle
from labenv.room_revision_split import validate_transfer


def main():
    watch_parent()
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--probe',type=Path,required=True)
    parser.add_argument('--bundle',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--evaluation-cases',type=Path,default=ROOT/'configs/experiments/room-tools-evaluation.json')
    parser.add_argument('--require-episode-qualification',type=Path,default=ROOT/'reports/native-room-episodes-001')
    parser.add_argument('--after-owner-record',type=Path)
    args=parser.parse_args()
    # Never queue physics for incomplete authorship or blindly trust a saved pass.
    context=load_probed_plan(args.probe,ROOT)
    bundle,gate_digest=qualified_bundle(args.bundle,args.require_episode_qualification)
    cases=json.loads(args.evaluation_cases.read_text());validate_physical_cases(cases,len(bundle['networks']))
    if cases['split']!='evaluation':raise ValueError('Separate frozen evaluation cases required')
    if context['reserved_evaluation']is not None and cases!=context['reserved_evaluation']:
        raise ValueError('Execution cases differ from the cases reserved before model inference')
    lineage=None
    if context['revision_from']:
        if context['revision_from'].get('evidence_role')=='revealed_evaluation'and context['reserved_evaluation']is None:
            raise ValueError('Revealed evaluation requires cases reserved before model inference')
        phase=ROOT/context['revision_from']['source_phase']
        development=json.loads((phase/'session/physical/qualification.json').read_text())['physical_cases']
        lineage=validate_transfer(development,cases,context['revision_from'].get('evidence_role','development'))
    output=args.output.resolve();output.mkdir(parents=True,exist_ok=False)
    freeze_bundle(args.bundle,output/'frozen-worlds')
    (output/'plan.json').write_text(json.dumps(context['plan'],indent=2)+'\n')
    (output/'frozen-evaluation-cases.json').write_text(json.dumps(cases,indent=2)+'\n')
    (output/'authorship-audit.json').write_text(json.dumps(context['assessment'],indent=2)+'\n')
    (output/'frozen-qualification-gate.json').write_bytes((args.require_episode_qualification/'room-episode-audit.json').read_bytes())
    names=('room_probe_transfer.py','room_rehearsal_session.py','room_plan_session.py','room_plan_audit.py',
           'room_scientific.py','room_worlds.py','room_agent_audit.py','native_session_client.py',
           'native_scientific_plan.py','room_revision_split.py','gpu_lease.py','owned_job_dependency.py','owned_command.py')
    sources=[Path(__file__),*(ROOT/'labenv'/name for name in names),
             ROOT/'scripts/audit_room_decision_workspace.py',ROOT/'scripts/run_room_session_agents.py']
    for source in sources:(output/source.name).write_bytes(source.read_bytes())
    frozen=[output/'plan.json',output/'frozen-evaluation-cases.json',output/'authorship-audit.json',
            output/'frozen-qualification-gate.json',output/'frozen-worlds/worlds.json',
            *(output/'frozen-worlds'/name for name in bundle['manifest']['files_sha256'])]
    report=dict(status='waiting_for_dependency'if args.after_owner_record else'waiting_for_gpu',
        scope=__doc__,coordinator_pid=os.getpid(),started_utc=datetime.now(timezone.utc).isoformat(),
        model=context['model'],model_revision=context['model_revision'],source_probe=context['probe'],
        source_revision_context=context['revision_from'],new_inference_calls=0,
        case_lineage=lineage,
        reference_motion=True,rehearsal_benefit_established=False,
        original_inputs_sha256=context['input_sha256'],qualification_gate_sha256=gate_digest,
        bundle_sha256=bundle['sha256'],source_sha256={s.name:hashlib.sha256(s.read_bytes()).hexdigest()for s in sources},
        frozen_inputs_sha256={str(p.relative_to(output)):hashlib.sha256(p.read_bytes()).hexdigest()for p in frozen})
    def save():
        temporary=output/'qualification.tmp';temporary.write_text(json.dumps(report,indent=2,allow_nan=False)+'\n');temporary.replace(output/'qualification.json')
    def guard():
        assert_bound_inputs(ROOT,context['input_sha256'])
        if any(hashlib.sha256(s.read_bytes()).hexdigest()!=report['source_sha256'][s.name]for s in sources):raise RuntimeError('Transfer sources changed while queued or executing')
        if any(hashlib.sha256((output/name).read_bytes()).hexdigest()!=sha for name,sha in report['frozen_inputs_sha256'].items()):raise RuntimeError('Frozen plan, cases, gate or rooms changed')
        _,fresh=qualified_bundle(output/'frozen-worlds/worlds.json',args.require_episode_qualification)
        if fresh!=gate_digest:raise RuntimeError('Physical qualification gate changed')
    def interrupted(signum,_frame):report['interruption_signal']=signum;raise KeyboardInterrupt('Owned physical model-probe transfer interrupted')
    signal.signal(signal.SIGINT,interrupted);signal.signal(signal.SIGTERM,interrupted);watch_owning_parent();save()
    lease=GpuLease.from_environment(ROOT/'reports/.lab-gpu-owner.lock',legacy_flock=True)
    try:
        if args.after_owner_record:
            def observed(value):report['dependency']=value;save()
            wait_for_owner(args.after_owner_record,on_observation=observed)
        guard();report['status']='waiting_for_gpu';save();lease.acquire();guard()
        report.update(status='executing_unchanged_plan',gpu_lease=lease.metadata());save()
        result=execute(output/'execution',context['plan'],output/'frozen-evaluation-cases.json',output/'frozen-worlds/worlds.json')
        guard();executed=json.loads((output/'execution/plan.json').read_text())
        assessment=json.loads((output/'execution/room-plan-audit.json').read_text())
        checks=[dict(name='exact_model_plan_reached_physical_execution',passed=executed==context['plan']),
                dict(name='independent_physical_delivery_integrity',passed=assessment.get('execution_integrity_passed')is True and bool(assessment.get('checks')) and all(c.get('passed')is True for c in assessment['checks']))]
        report.update(status='executed'if all(c['passed']for c in checks)else'failed_transfer_integrity',checks=checks,
            physical_audit_sha256=hashlib.sha256((output/'execution/room-plan-audit.json').read_bytes()).hexdigest(),
            scientific_summary={k:result[k]for k in('scientific_valid_episodes','scientific_invalid_episodes','scientific_unscored_episodes')})
        if not all(c['passed']for c in checks):raise RuntimeError('Exact model-plan transfer integrity failed')
    except BaseException as exc:report.update(status='failed',error=repr(exc),traceback=traceback.format_exc());raise
    finally:report['finished_utc']=datetime.now(timezone.utc).isoformat();save();lease.close()
    print('MODEL PROBE TRANSFER',report['status'],report['scientific_summary'],flush=True)


if __name__=='__main__':main()

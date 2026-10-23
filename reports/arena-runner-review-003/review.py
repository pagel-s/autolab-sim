"""Read-only reassessment of completed external Arena furnished-room run 003."""
from datetime import datetime,timezone
import hashlib
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2]
import sys
sys.path.insert(0,str(ROOT))
from labenv.room_arena_audit import audit_run


def main():
    folder=ROOT/'reports/native-room-arena-runner-003';out=Path(__file__).resolve().parent
    def manifest():return {str(p.relative_to(folder)):hashlib.sha256(p.read_bytes()).hexdigest()for p in folder.rglob('*')if p.is_file()}
    before=manifest();fresh=audit_run(folder)
    (out/'independent-reassessment.json').write_text(json.dumps(fresh,indent=2)+'\n')
    root=json.loads((folder/'qualification.json').read_text());physical=json.loads((folder/'session/physical/qualification.json').read_text())
    launch=json.loads((ROOT/'reports/development-owned-qualification-030/launch.json').read_text())
    owner=json.loads((ROOT/'reports/development-owned-qualification-030/command/owner.json').read_text())
    session=json.loads((folder/'session/session.json').read_text())
    checks=[];source_checks={}
    def check(name,value):checks.append(dict(name=name,passed=bool(value)))
    check('fresh_independent_arena_audit_all_checks',fresh['execution_integrity_passed']is True and len(fresh['checks'])==412 and all(c['passed']is True for c in fresh['checks']))
    check('eight_episodes_seven_valid_one_intentional_unscored',physical['num_envs']==4 and physical['episodes_per_world']==2 and physical['all_episodes_terminal']is True
          and physical['scientific_valid_episodes']==7 and physical['scientific_invalid_episodes']==0 and physical['scientific_unscored_episodes']==1)
    check('upstream_runner_called_and_returned',root['status']=='executed'and root['runner_function']=='isaaclab_arena.evaluation.policy_runner.rollout_policy'and root['runner_profile_events']==['call','return'])
    check('scope_is_external_reference_policy_bridge',root['native_action_manager_registration']is False and root['controller']=='public_sensor_reference'and root['interface']=='arena_external_full_room_runner')
    for label,data in [('coordinator',root),('physical',physical),('session',session)]:
        mismatches=[]
        for name,sha in data['source_sha256'].items():
            current=ROOT/('integrations/arena'if name=='furnished_room.py'else'scripts'if name in ('qualify_room_arena_runner.py','run_room_session_agents.py','qualify_native_labs.py','recorded_materials.py')else'labenv')/name
            if hashlib.sha256(current.read_bytes()).hexdigest()!=sha:mismatches.append(name)
        source_checks[label]=mismatches;check(label+'_current_source_bytes_match_executed_version',not mismatches)
    check('owned_outer_command_exited_cleanly',owner['status']=='exited'and owner['returncode']==0 and owner['stopped']is True and owner['owned_pid']==root['coordinator_pid'])
    check('native_shutdown_zero_exit',root['shutdown']==session['shutdown']and root['shutdown']['pid']==session['owned_pid']and root['shutdown']['stopped']is True and root['shutdown']['returncode']==0)
    processes=[dict(role='supervisor',pid=launch['jobs'][0]['pid']),dict(role='coordinator',pid=owner['owned_pid']),dict(role='native_worker',pid=session['owned_pid'])]
    for row in processes:row['proc_present']=(Path('/proc')/str(row['pid'])).exists()
    check('old_supervisor_coordinator_and_native_worker_absent_now',not any(r['proc_present']for r in processes))
    check('original_run_evidence_unchanged_by_reassessment',before==manifest())
    result=dict(status='passed'if all(c['passed']for c in checks)else'failed',recorded_utc=datetime.now(timezone.utc).isoformat(),
        scope=__doc__,checks=checks,process_observations=processes,source_mismatches=source_checks,
        original_input_sha256=before,review_source_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        reassessment_sha256=hashlib.sha256((out/'independent-reassessment.json').read_bytes()).hexdigest(),
        metrics=root['metrics'],shared_physics_steps=physical['steps'],physical_elapsed_seconds=physical['elapsed_seconds'],
        native_action_manager_registration=False,learned_or_llm_policy=False,empirical_material_validation=False)
    (out/'qualification.json').write_text(json.dumps(result,indent=2)+'\n')
    print(result['status'],len(checks),'review checks',len(fresh['checks']),'independent native/delivery checks',root['metrics'])
    if result['status']!='passed':raise RuntimeError('Arena completion review failed')


if __name__=='__main__':main()

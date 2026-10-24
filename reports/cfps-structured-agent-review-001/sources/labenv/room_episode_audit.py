"""Independent multi-episode furnished-room execution and reset assessment.

The existing room auditor recomputes each experiment's custody, numerical jobs,
measurement lineage and score. This assessment adds exact epoch/reset ownership,
own-layout reset positions, closed journals and concurrent sibling preservation.
It does not turn a reference controller into autonomous scientific success.
"""
from collections import Counter
import hashlib
import json
import math
from pathlib import Path

from .native_control_audit import source_snapshots_intact
from .native_scientific_plan import validate_physical_cases
from .room_plan_audit import audit_episode,finite
from .room_worlds import load_bundle


def assess_boundaries(physical,samples,networks):
    """Check actual post-physics reset/end records independently of controllers."""
    checks=[]
    def check(name,value):checks.append(dict(name=name,passed=bool(value)))
    count=physical['num_envs'];cap=physical['episodes_per_world']
    episodes=physical['completed_episodes'];resets=physical['episode_resets']
    check('exact_independent_episode_set',count>=2 and cap>=2 and len(episodes)==count*cap
        and Counter((e['id'],e['epoch']) for e in episodes)==Counter((i,k) for i in range(count) for k in range(cap)))
    check('exact_per_world_reset_set',Counter((r['world'],r['epoch']) for r in resets)==Counter((i,k) for i in range(count) for k in range(1,cap)))
    check('reset_preserves_active_sibling_state',bool(resets) and all(r.get('terminal_boundary')is True and r.get('immediate_other_state_unchanged')is True
        and set(r.get('other_worlds',[]))==set(range(count))-{r['world']} for r in resets)
        and any(r.get('other_worlds_active') for r in resets))
    for episode in episodes:
        i=episode['id'];epoch=episode['epoch'];step=max(e['step'] for e in episode['events'])
        boundary=dict(kind='episode_end',world=i,epoch=epoch)
        matches=[s for s in samples if s.get('boundary')==boundary and s.get('steps')==step]
        world=next((w for w in matches[0]['worlds'] if w['id']==i),{}) if len(matches)==1 else {}
        check(f'world-{i}-epoch-{epoch}-actual_terminal_pose',world.get('epoch')==epoch and world.get('done')is True
            and world.get('operations_completed')is episode['operations_completed'])
    for reset in resets:
        i=reset['world'];epoch=reset['epoch'];boundary=dict(kind='episode_reset',world=i,epoch=epoch)
        matches=[s for s in samples if s.get('boundary')==boundary and reset['step']<s['steps']<=reset['step']+8]
        world=next((w for w in matches[0]['worlds'] if w['id']==i),{}) if len(matches)==1 else {}
        network=networks[i]
        source=next(s for s in network['stations'] if s['id']==network['transfer']['source'])
        # The balance-only fixture parks the robot at preparation while placing
        # its specimen on the balance. Furnished workflows reset both at source.
        initial=network['transfer']['destination' if physical['requested_stage']=='balance' else 'source']
        sample_port=next(s for s in network['stations'] if s['id']==initial)
        base=world.get('base_m',[]);sample=world.get('sample_m',[])
        check(f'world-{i}-epoch-{epoch}-reset_at_own_layout',world.get('epoch')==epoch and world.get('done')is False
            and len(base)==len(sample)==3 and all(finite(v) for v in base+sample)
            and math.dist(base[:2],source['dock_xy_m'])<=.005
            and math.dist(sample,sample_port['sample_position_m'])<=.005)
    return checks


def audit_run(folder):
    folder=Path(folder).resolve();base=folder/'session/physical';checks=[];inputs={};results=[];error=None;counts={}
    def bind(path):
        path=Path(path).resolve()
        if not path.is_relative_to(folder):raise ValueError('Evidence escaped its owned episode run')
        inputs[str(path.relative_to(folder))]=hashlib.sha256(path.read_bytes()).hexdigest();return inputs[str(path.relative_to(folder))]
    def read(path):bind(path);return json.loads(Path(path).read_text())
    def check(name,value):checks.append(dict(name=name,passed=bool(value)))
    try:
        root=read(folder/'qualification.json');owner=read(folder/'session/session.json');physical=read(base/'qualification.json')
        count=physical['num_envs'];cap=physical['episodes_per_world'];episodes=physical['completed_episodes']
        check('owned_native_gpu_multi_episode_workflow',root['status']=='executed' and root['stage']=='workflow'
            and owner['status']=='completed' and owner['returncode']==0 and owner['shutdown']['stopped']is True
            and physical['status']=='evaluated' and physical['gpu_dynamics_enabled']is True and physical['all_episodes_terminal']is True
            and physical['process_provider']=='spatial' and physical['requested_stage']=='workflow'
            and owner['num_worlds']==root['num_worlds']==count and owner['episodes_per_world']==root.get('episodes_per_world')==cap)
        check('protocol_and_owned_session_identity',physical['control_protocol_version']==2
            and owner['session_id']==owner['health']['session_id']==physical['control_session_id'])
        for label,path,manifest in [('controller',folder,root['source_sha256']),('session',folder/'session',owner['source_sha256']),('native',base,physical['source_sha256'])]:
            check(label+'_executed_sources_preserved',source_snapshots_intact(path,manifest))
            for name in manifest:bind(path/name)
        for name,digest in owner['scene_input_sha256'].items():check('frozen_scene_'+name,bind(folder/'session'/name)==digest)
        bundle_path=folder/'session/frozen-worlds/worlds.json';bundle=load_bundle(bundle_path,count);networks=bundle['networks']
        from scripts.audit_room_world_scene import assess
        assignment=assess(base,bundle_path,scene_only=False)
        checks.extend(dict(name='assignment-'+c['name'],passed=c['passed']) for c in assignment['checks'])
        project=Path(__file__).resolve().parents[1]
        for name,digest in assignment['input_sha256'].items():check('bound_assignment_'+name,bind(project/name)==digest)
        check('actual_network_matches_frozen_first_world',bind(base/'station-network.json')==owner['scene_input_sha256']['frozen-station-network.json'])
        check('complete_contact_monitor_coverage',physical['contact_monitoring']['partners']==networks[0]['contact_partners']
            and len(physical['contact_monitoring']['bodies'])==19)
        peaks=physical['peak_workstation_contact_N']
        check('monitored_contact_bounds',len(peaks)==count and all(finite(v) and 0<=v<=1 for v in peaks))
        if physical.get('physical_cases')is not None:
            validate_physical_cases(physical['physical_cases'],count)
            check('frozen_cases_are_actual_inputs',read(folder/'session/frozen-physical-cases.json')==physical['physical_cases']==read(base/'physical-cases.json'))
        traces={i:read(folder/f'session/client-world-{i}.json') for i in range(count)}
        for episode in episodes:
            i=episode['id'];epoch=episode['epoch']
            check(f'world-{i}-epoch-{epoch}-closed_journal_unchanged',read(base/f'episodes/world-{i}-epoch-{epoch}.json')==episode)
            result=audit_episode(physical,episode,traces[i],networks[i],base,read,bind,cameras_required='--cameras'in owner['command'])
            checks.extend(dict(name=c['name'].replace(f'world-{i}-',f'world-{i}-epoch-{epoch}-',1),passed=c['passed']) for c in result.pop('checks'))
            result['epoch']=epoch;results.append(result)
        trajectory=base/'trajectory.jsonl';bind(trajectory)
        samples=[json.loads(line) for line in trajectory.read_text().splitlines() if line.strip()]
        checks.extend(assess_boundaries(physical,samples,networks))
        terminal=read(base/'terminal-evaluations.json')
        check('separate_terminal_evaluations',sorted(terminal,key=lambda e:(e['world'],e['epoch']))==sorted([e['terminal_evaluation'] for e in episodes],key=lambda e:(e['world'],e['epoch'])))
        controllers=root['controllers'];reported=[e for c in controllers for e in c.get('episodes',[])]
        check('independent_clients_match_terminal_records',Counter(c['world'] for c in controllers)==Counter(range(count))
            and sorted(reported,key=lambda e:(e['world'],e['epoch']))==sorted(terminal,key=lambda e:(e['world'],e['epoch'])))
        counts={key:sum(r['scientifically_valid']is value for r in results) for key,value in [('scientific_valid_episodes',True),('scientific_invalid_episodes',False),('scientific_unscored_episodes',None)]}
        check('reported_scientific_counts',all(physical[k]==v for k,v in counts.items()))
        if root.get('episode_profile')=='reset':
            first=next(e for e in episodes if e['id']==0 and e['epoch']==0)
            check('deliberate_refusal_truncation_remains_unscored',first['terminal_evaluation']['status']=='budget_exhausted'
                and first['terminal_evaluation']['scientifically_valid']is None and all(c==dict(action='accept_result') for c in first['requested_commands']))
    except (OSError,KeyError,ValueError,TypeError,IndexError,StopIteration) as exc:error=repr(exc);check('complete_readable_evidence',False)
    passed=bool(checks) and all(c['passed'] for c in checks)
    status='failed' if not passed else 'qualified_with_truncations' if counts.get('scientific_unscored_episodes') else 'invalid_science' if counts.get('scientific_invalid_episodes') else 'passed'
    return dict(schema_version='native-room-episodes-audit-1',status=status,execution_integrity_passed=passed,checks=checks,
        episodes=results,**counts,error=error,input_sha256=inputs,scope=__doc__)


def write_audit(folder):
    folder=Path(folder).resolve();result=audit_run(folder);dest=folder/'room-episode-auditor';dest.mkdir(exist_ok=True)
    sources=[Path(__file__),*(Path(__file__).with_name(name) for name in ('room_plan_audit.py','room_scientific.py','native_scientific_plan.py','native_support_audit.py','native_control_audit.py','spatial_fem.py','architected_geometry.py','room_worlds.py')),
        Path(__file__).resolve().parents[1]/'scripts/audit_room_world_scene.py']
    for source in sources:
        target=dest/source.name;target.write_bytes(source.read_bytes());result['input_sha256'][str(target.relative_to(folder))]=hashlib.sha256(target.read_bytes()).hexdigest()
    result['audit_sources_sha256']={s.name:hashlib.sha256(s.read_bytes()).hexdigest() for s in sources}
    (folder/'room-episode-audit.json').write_text(json.dumps(result,indent=2)+'\n');return result

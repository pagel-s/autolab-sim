"""Assess an actual range-driven detour followed by an unscored stop.

This negative-case assessment cannot qualify complete obstacle recovery,
scientific success or clean coordinator shutdown.
"""
import argparse
import hashlib
import json
import math
from pathlib import Path
import sys
from pxr import Usd
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.build_room_variant import bounds
from labenv.native_range_audit import ray_distance
from labenv.range_navigation import OnlineMap


def audit(folder):
    folder=Path(folder).resolve();base=folder/'session/physical';inputs={};checks=[]
    def read(path):
        path=Path(path).resolve()
        if not path.is_relative_to(folder):raise ValueError('Evidence outside this trial')
        raw=path.read_bytes();inputs[str(path.relative_to(folder))]=hashlib.sha256(raw).hexdigest();return json.loads(raw)
    def check(name,value):checks.append(dict(name=name,passed=bool(value)))
    q=read(base/'qualification.json');interruption=read(folder/'interruption.json');network=read(base/'station-network.json');builder=read(folder/'builder.json')
    stage=Usd.Stage.Open(str(folder/'session/frozen-template.usdc'));low,high=bounds(stage.GetPrimAtPath(builder['unmapped_obstacle']['path']))
    template=folder/'session/frozen-template.usdc';inputs[str(template.relative_to(folder))]=hashlib.sha256(template.read_bytes()).hexdigest()
    check('frozen_scene',q['template_sha256']==inputs[str(template.relative_to(folder))])
    check('terminal_physics_is_not_a_completed_experiment',q['status']=='evaluated' and q['all_episodes_terminal']is True and q['operations_completed']is False and q['scientific_valid_episodes']==q['scientific_invalid_episodes']==0 and q['scientific_unscored_episodes']==2)
    check('coordinator_interruption_retained_separately',interruption['status']=='coordinator_stopped_after_terminal_native_episodes' and interruption['sdk_absent_before_stop']is True and interruption['owner_absence_confirmed']is True and interruption['workflow_qualified']is False)
    check('zero_declared_robot_workstation_contact_peaks',q['peak_workstation_contact_N']==[0.,0.])
    for episode in q['completed_episodes']:
        i=episode['id'];events=episode['events'];replans=[e for e in events if e.get('outcome')=='range_replanned'];stopped=[e for e in events if e.get('outcome')=='range_navigation_stopped'];terminal=episode['terminal_evaluation']
        scan_file=base/f'range-scans-world-{i}.jsonl';raw=scan_file.read_bytes();inputs[str(scan_file.relative_to(folder))]=hashlib.sha256(raw).hexdigest();scans=[json.loads(line) for line in raw.splitlines() if line];memory=OnlineMap(network['online_navigation']);states={};valid=True;hits=0
        for scan in scans:
            for ray in scan['rays']:
                if ray['hit'] and ray['hit']['collision'].endswith('/UnmappedServiceCart'):
                    hits+=1;angle=math.radians(ray['degrees']);expected=ray_distance(scan['origin_m'],[math.cos(angle),math.sin(angle),0.],low,high)
                    valid=valid and expected is not None and abs(expected-ray['hit']['distance_m'])<1e-4
            if scan['scan_id']>1:memory.update([r['hit']['point_m'] for r in scan['rays'] if r['hit']]);states[scan['scan_id']]=[list(c) for c in sorted(memory.cells)]
        check(f'world-{i}-actual_ray_geometry',valid and hits>5)
        check(f'world-{i}-sensor_selected_route_revision',bool(replans) and all(states[e['scan_id']]==e['occupied_cells'] for e in replans))
        check(f'world-{i}-actual_detour_displacement',math.dist(scans[0]['origin_m'][:2],scans[-1]['origin_m'][:2])>1. and min(s['origin_m'][0] for s in scans)<2.2)
        check(f'world-{i}-occupied_endpoint_caused_stop',len(stopped)==1 and stopped[0]['reason']=='Online route endpoint is occupied' and terminal['status']=='aborted' and terminal['termination_reason']=='navigation_path_unavailable')
        goal=replans[-1]['goal_m'] if replans else [math.inf,math.inf]
        try:memory.plan(scans[-1]['origin_m'][:2],goal);refused=False
        except ValueError:refused=True
        check(f'world-{i}-replayed_observations_also_refuse_goal',refused)
        check(f'world-{i}-no_accepted_scientific_result',episode['requested_commands']==[] and terminal['reward']==0. and terminal['scientifically_valid']is None and not any(e.get('outcome')=='result_accepted' for e in events))
    return dict(status='passed' if all(c['passed'] for c in checks) else 'failed',checks=checks,input_sha256=inputs,scope=__doc__,workflow_qualified=False,scientific_success=False,
        sources_sha256={str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in [Path(__file__),ROOT/'labenv/native_range_audit.py',ROOT/'labenv/range_navigation.py',ROOT/'scripts/build_room_variant.py']})


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--run',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args();a.output.mkdir(parents=True,exist_ok=False);result=audit(a.run)
    (a.output/'qualification.json').write_text(json.dumps(result,indent=2)+'\n');print(result['status'],len(result['checks']),'negative-case checks')
    if result['status']!='passed':raise SystemExit(1)

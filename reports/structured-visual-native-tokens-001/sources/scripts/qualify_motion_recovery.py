"""Replay a retained motion failure to qualify an authored compression approach.

This is a controller regression, not a fresh LLM episode or a repaired scientific
result. Original outcomes are immutable. No pose teleport or fallback grasp.
"""
import argparse, gzip, json, sys
from copy import deepcopy
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from labenv import LabEnvironment,load_scenario
from labenv.balance_diagnostic_backend import BalanceDiagnosticBackend
p=argparse.ArgumentParser(description=__doc__)
p.add_argument('--recorded-run',type=Path,required=True)
p.add_argument('--output',type=Path,required=True)
p.add_argument('--local-approach',action='store_true')
p.add_argument('--current-controller',action='store_true')
p.add_argument('--placement-retries',type=int,choices=[0,1],default=0,help='Explicit reference-policy re-pick/place recovery, never an LLM fallback')
a=p.parse_args();a.output.mkdir(parents=True,exist_ok=False)
original=json.loads((a.recorded_run/'results.json').read_text())
config=deepcopy(original['configuration'])
if a.local_approach:config['motion']['stations']['compression']['pick_transit']=[]
if a.current_controller:
    current=load_scenario(ROOT/'configs/materials.multi.environment.json')
    flag=current['motion']['stations']['compression'].get('direct_pick_from_retreat',False)
    if not flag:raise RuntimeError('Production station is not opted into the qualified approach')
    config['motion']['stations']['compression']['direct_pick_from_retreat']=flag
report=dict(status='running',source_run=str(a.recorded_run),local_approach=a.local_approach,
            current_controller=a.current_controller,placement_retry_budget=a.placement_retries,placement_retries_used=0,configuration=config,trace=[],scope=__doc__)
(a.output/'source.py').write_bytes(Path(__file__).read_bytes())
for path in [ROOT/'labenv/isaac_backend.py',ROOT/'labenv/pick_approach.py']:
    (a.output/path.name).write_bytes(path.read_bytes())
backend=BalanceDiagnosticBackend(shared_support=original['spec']['balance_support']=='shared',render_dir=a.output)
try:
    env=LabEnvironment(config,backend);env.reset(seed=original['spec']['seed'])
    def execute(command):
        action=command['action']
        if action in ('inspect_support','reweigh'):
            sid=config['samples'][int(command['sample'].split('-')[1])]['id']
            feedback=getattr(backend,action)(sid)
        elif action=='withdraw_support':feedback=backend.withdraw_support()
        else:feedback=env.step(command)[-1]
        report['trace'].append(dict(command=command,feedback=feedback))
        if (command['action']=='place' and feedback.get('code')=='physical placement unverified'
                and report['placement_retries_used']<a.placement_retries):
            report['placement_retries_used']+=1
            execute(dict(action='pick',sample=command['sample']))
            return execute(command)
        if feedback.get('outcome') not in ('accepted',None):raise RuntimeError(str(feedback))
    for item in original['episodes'][0]['trace']:
        command=item['request']
        if command['action']=='stop':break
        if command['action'] in ('recommend','compute_metric','read_page'):continue
        execute(command)
    # The recorded failed pickup was followed by stop. The regression checks
    # its newly successful physical grasp by completing the archive transfer.
    obs=env.observe()
    for sample in obs['samples']:
        if 'archive' in sample['completed_steps']:continue
        if 'compress' not in sample['completed_steps']:raise RuntimeError('Trace is not an archival pickup regression')
        if env.observe()['robot']['holding'] is None:execute(dict(action='pick',sample=sample['handle']))
        execute(dict(action='place',sample=sample['handle'],destination=sample['archive_destination']))
    evidence=env.evaluator_report()
    errors=[e['tracking_error_m'] for e in evidence['events'] if 'tracking_error_m' in e]
    report.update(operational_success=evidence['success'],max_tracking_error_m=max(errors),unintended_contacts=len(evidence['backend']['collision_events']))
    report['direct_retreat_pickups']=sum(e.get('direct_from_retreat',False) for e in evidence['events'] if e['event']=='pickup_route')
    if a.current_controller and not report['direct_retreat_pickups']:raise RuntimeError('Guarded controller path was not exercised')
    if not evidence['success'] or max(errors)>.008 or report['unintended_contacts']:raise RuntimeError('Physical regression acceptance failed')
    report['status']='passed'
except Exception as exc:report.update(status='failed',error=repr(exc))
finally:
    evidence=env.evaluator_report();report['physical_error']=evidence.get('error')
    with gzip.open(a.output/'physical-evidence.json.gz','wt') as f:json.dump(evidence,f)
    (a.output/'qualification.json').write_text(json.dumps(report,indent=2)+'\n')
    backend.close()
print(report['status'],report.get('error',''),flush=True)

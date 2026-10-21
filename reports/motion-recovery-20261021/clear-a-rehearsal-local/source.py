"""Replay a retained motion failure to qualify an authored compression approach.

This is a controller regression, not a fresh LLM episode or a repaired scientific
result. Original outcomes are immutable. No pose teleport or fallback grasp.
"""
import argparse, gzip, json, sys
from copy import deepcopy
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from labenv import LabEnvironment
from labenv.balance_diagnostic_backend import BalanceDiagnosticBackend
p=argparse.ArgumentParser(description=__doc__)
p.add_argument('--recorded-run',type=Path,required=True)
p.add_argument('--output',type=Path,required=True)
p.add_argument('--local-approach',action='store_true')
a=p.parse_args();a.output.mkdir(parents=True,exist_ok=False)
original=json.loads((a.recorded_run/'results.json').read_text())
config=deepcopy(original['configuration'])
if a.local_approach:config['motion']['stations']['compression']['pick_transit']=[]
report=dict(status='running',source_run=str(a.recorded_run),local_approach=a.local_approach,
            configuration=config,trace=[],scope=__doc__)
(a.output/'source.py').write_bytes(Path(__file__).read_bytes())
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
    if not evidence['success'] or max(errors)>.008 or report['unintended_contacts']:raise RuntimeError('Physical regression acceptance failed')
    report['status']='passed'
except Exception as exc:report.update(status='failed',error=repr(exc))
finally:
    with gzip.open(a.output/'physical-evidence.json.gz','wt') as f:json.dump(env.evaluator_report(),f)
    (a.output/'qualification.json').write_text(json.dumps(report,indent=2)+'\n')
    backend.close()
print(report['status'],report.get('error',''),flush=True)

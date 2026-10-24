"""Check that a completed campaign's auditor rejects altered evidence copies.

Only temporary copies are changed. Original physics/model records are read-only.
This qualifies these specific integrity checks, not arbitrary tamper resistance.
"""
import argparse
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import shutil
import sys
import tempfile
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from labenv.native_plan_campaign_audit import audit_campaign


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('run',type=Path);parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args();run=args.run.resolve();output=args.output.resolve();output.mkdir(parents=True,exist_ok=False)
    baseline=audit_campaign(run);checks=[dict(name='original_execution_integrity',passed=baseline['execution_integrity_passed'])]
    mutations=[
        ('substituted_model_command','initial-planning/planning.json'),
        ('private_evaluator_in_prompt','initial-planning/messages.json'),
        ('changed_physical_command','final-execution/session/physical/qualification.json'),
        ('changed_evaluation_case','frozen-final-cases.json')]
    outcomes=[]
    for name,file in mutations:
        with tempfile.TemporaryDirectory(prefix='autolab-plan-audit-') as tmp:
            copy=Path(tmp)/'campaign';shutil.copytree(run,copy)
            path=copy/file;value=json.loads(path.read_text());before=deepcopy(value)
            if name=='substituted_model_command':
                commands=value['decision']['plan']['commands'];commands[0]=dict(action='inspect_support' if commands[0]['action']!='inspect_support' else 'weigh')
            elif name=='private_evaluator_in_prompt':
                content=json.loads(value[1]['content']);content['true_mass_kg']=.008;value[1]['content']=json.dumps(content)
            elif name=='changed_physical_command':
                commands=value['completed_episodes'][0]['requested_commands'];commands[0]=dict(action='inspect_support' if commands[0]['action']!='inspect_support' else 'weigh')
            else:
                case=value['cases'][0];case['support_height_delta_m']= -.002 if case['support_height_delta_m']!=-.002 else 0.
            path.write_text(json.dumps(value,indent=2)+'\n');result=audit_campaign(copy)
            rejected=result['execution_integrity_passed'] is False
            checks.append(dict(name=name,passed=value!=before and rejected))
            outcomes.append(dict(name=name,file=file,original_sha256=hashlib.sha256((run/file).read_bytes()).hexdigest(),mutated_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),audit_status=result['status'],failed_checks=[c['name'] for c in result['checks'] if not c['passed']]))
    checks.append(dict(name='original_input_bytes_unchanged',passed=all(hashlib.sha256((run/name).read_bytes()).hexdigest()==sha for name,sha in baseline['input_sha256'].items())))
    sources=[Path(__file__),*(ROOT/'labenv'/name for name in ('native_plan_campaign_audit.py','native_session_audit.py','native_campaign_audit.py','native_control_audit.py','native_scientific_plan.py','native_numeric_audit.py','native_experiment_audit.py')),ROOT/'scripts/plan_native_experiment.py']
    for source in sources:(output/source.name).write_bytes(source.read_bytes())
    report=dict(status='passed' if all(c['passed'] for c in checks) else 'failed',checks=checks,mutations=outcomes,
        baseline_status=baseline['status'],run=str(run.relative_to(ROOT)),
        input_sha256={str((run/name).relative_to(ROOT)):sha for name,sha in baseline['input_sha256'].items()},
        source_sha256={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in sources},scope=__doc__)
    (output/'qualification.json').write_text(json.dumps(report,indent=2)+'\n')
    print(report['status'],len(checks),'checks')
    return 0 if report['status']=='passed' else 1


if __name__=='__main__':raise SystemExit(main())

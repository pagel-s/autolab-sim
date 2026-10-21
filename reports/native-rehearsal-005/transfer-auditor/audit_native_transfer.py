"""Independently audit model-authored rehearsal revision and physical transfer.

Does not overwrite the campaign or original execution auditor. Command selection
is checked against the raw model reply; successful actions do not establish that
the model's accompanying explanation was correct or that rehearsal is beneficial.
"""
from collections import Counter
import argparse
import hashlib
import json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from labenv.native_experiment_audit import audit
from labenv.native_control_audit import contains_private_fields,source_snapshots_intact
from labenv.native_scientific_plan import compile_plan

p=argparse.ArgumentParser(description=__doc__);p.add_argument('run',type=Path);a=p.parse_args();folder=a.run
checks=[]
def check(name,value):checks.append(dict(name=name,passed=bool(value)))
def load(path):return json.loads((folder/path).read_text())
try:
    campaign=load('campaign.json');physical=load('final-execution/qualification.json');planning=load('revised-planning/planning.json')
    result=audit(physical);checks.extend(result['checks'])
    check('normal_campaign_completion',campaign.get('status')=='completed' and all(r.get('returncode')==0 for r in campaign.get('phases',[])))
    phases={r['name']:r for r in campaign.get('phases',[])}
    check('independent_rehearsal_and_final_processes',phases.get('development-rehearsal',{}).get('owned_pid') is not None
        and phases['development-rehearsal']['owned_pid']!=phases.get('final-execution',{}).get('owned_pid'))
    initial=load('initial-plan.json');chosen=planning['decision']['plan'];compile_plan(chosen)
    raw=json.loads(planning['calls'][-1]['inference']['text'])
    wire=raw['plan'];wire=dict(schema_version='native-scientific-plan-1',commands=wire) if isinstance(wire,list) else wire
    check('commands_are_the_actual_model_reply',wire==chosen and chosen==physical.get('scientific_plan'))
    check('procedure_actually_changed',initial!=chosen)
    public=load('development-rehearsal/public-observations.json')
    contexts=[];privacy=True
    for call in planning.get('calls',[]):
        for message in call.get('messages',[]):
            if message.get('role')!='user':continue
            try:content=json.loads(message['content'])
            except ValueError:continue
            privacy=privacy and not contains_private_fields(content)
            if 'public_rehearsal_observations' in content:contexts.append(content['public_rehearsal_observations'])
    check('only_public_rehearsal_evidence_in_model_context',privacy and bool(contexts) and all(c==public for c in contexts))
    cases=load('frozen-final-cases.json')
    check('frozen_final_cases_executed',cases==physical.get('physical_cases') and hashlib.sha256((folder/'frozen-final-cases.json').read_bytes()).hexdigest()==campaign.get('final_cases_sha256'))
    check('physical_execution_sources_intact',source_snapshots_intact(folder/'final-execution',physical.get('source_sha256',{})))
    check('planner_sources_intact',source_snapshots_intact(folder/'revised-planning',planning.get('source_sha256',{})))
    runtime=load('revised-planning-model/runtime.json')
    check('pinned_model_and_owned_shutdown',runtime.get('model')==planning.get('model') and runtime.get('revision')==planning.get('model_revision')
        and runtime.get('status')=='stopped' and bool(campaign.get('owned_model_shutdowns')) and all(r.get('stopped') is True for r in campaign['owned_model_shutdowns']))
    served=[json.loads(line) for line in (folder/'revised-planning-model/calls.jsonl').read_text().splitlines() if line.strip()]
    actual=Counter((r.get('response'),r.get('usage',{}).get('prompt_tokens'),r.get('usage',{}).get('completion_tokens')) for r in served)
    requested=Counter((r['inference']['text'],r['inference'].get('input_tokens'),r['inference'].get('output_tokens')) for r in planning['calls'])
    check('actual_service_calls_match_planner_responses',bool(served) and actual==requested)
    result.update(checks=checks,status='passed' if all(c['passed'] for c in checks) and result['scientific_invalid_worlds']==0 and result['scientific_unscored_worlds']==0 else 'failed',scope=__doc__)
    result['input_sha256']={}
    for file in [folder/'campaign.json',folder/'initial-plan.json',folder/'frozen-final-cases.json',
        folder/'final-execution/qualification.json',folder/'revised-planning/planning.json',folder/'revised-planning-model/runtime.json',folder/'revised-planning-model/calls.jsonl',
        folder/'development-rehearsal/public-observations.json',
        *(folder/'final-execution'/name for name in physical.get('source_sha256',{})),*(folder/'revised-planning'/name for name in planning.get('source_sha256',{}))]:
        result['input_sha256'][str(file.relative_to(folder))]=hashlib.sha256(file.read_bytes()).hexdigest()
except (OSError,ValueError,KeyError,TypeError) as exc:result=dict(status='failed',error=repr(exc),checks=checks+[dict(name='readable_complete_transfer_evidence',passed=False)])
sources=[Path(__file__),*(ROOT/'labenv'/name for name in ('native_experiment_audit.py','native_numeric_audit.py','native_scientific_plan.py','native_control_audit.py'))]
out=folder/'transfer-auditor';out.mkdir(exist_ok=True);result['audit_sources_sha256']={}
for source in sources:
    raw=source.read_bytes();(out/source.name).write_bytes(raw);result['audit_sources_sha256'][source.name]=hashlib.sha256(raw).hexdigest()
(folder/'transfer-audit.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps(dict(status=result['status'],failed=[c['name'] for c in result['checks'] if not c['passed']],scientific_valid_worlds=result.get('scientific_valid_worlds')),indent=2))
sys.exit(0 if result['status']=='passed' else 1)

"""Retained failed authorship and standalone numerical diagnostics, read only."""
from collections import Counter
from datetime import datetime,timezone
import hashlib
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from labenv.room_agent_audit import request_identity
from labenv.mpm_compression_audit import measured_cycle

def data(path):return json.loads(path.read_text())
def digest(path):return hashlib.sha256(path.read_bytes()).hexdigest()
base=ROOT/'reports/room-decision-workspace-005';probe=data(base/'probe.json');author=data(base/'author.json');runtime=data(base/'model/service/runtime.json');owner=data(base/'model/owner.json')
files=[base/'probe.json',base/'author.json',base/'model/service/runtime.json',base/'model/owner.json',base/'model/service/calls.jsonl',ROOT/'reports/room-decision-workspace-audit-006/qualification.json']
calls=[c for row in author['decisions']for c in row['calls']]
for case in probe['replay_cases']:
    path=base/(case['id']+'.json');files.append(path);calls.extend(data(path)['decisions'][0]['calls'])
served=[json.loads(line)for line in(base/'model/service/calls.jsonl').read_text().splitlines()]
actual=[(r['request_sha256'],r['request_messages_sha256'],r['response'],r['usage']['prompt_tokens'],r['usage']['completion_tokens'])for r in served]
expected=[request_identity(c,probe['model'])for c in calls]
source_ok=True
for name,sha in probe['source_sha256'].items():
    path=base/name;files.append(path);source_ok=source_ok and digest(path)==sha
checks=[dict(name='every_actual_call_bound_to_wire_and_usage',passed=Counter(actual)==Counter(expected)and len(actual)==runtime['calls']==probe['cost']['calls']==76),
    dict(name='pinned_checkpoint_stopped',passed=runtime['status']=='stopped'and owner['status']=='stopped'and owner['shutdown']['stopped']is True and runtime['revision']==probe['model_revision']),
    dict(name='executed_source_snapshots_preserved',passed=source_ok),dict(name='failed_authorship_has_no_inserted_plan',passed=probe['authorship_status']=='failed'and author['status']=='failed'and'plan'not in author and'plan'not in probe)]
assert all(c['passed']for c in checks)
result=dict(status='inference_evidence_verified_authorship_failed',recorded_utc=datetime.now(timezone.utc).isoformat(),scope='Actual wire/source/cost correspondence only; no authored plan, physical rollout or useful scientific recovery.',checks=checks,selected_tool_counts=dict(Counter(r['selected']['tool']for r in author['decisions'])),appended_commands=[r['selected']['command']for r in author['decisions']if r['selected']['tool']=='append_command'],cost=probe['cost'],physical_recovery_qualified=False,scientific_success_qualified=False,input_sha256={str(p.relative_to(ROOT)):digest(p)for p in files},review_sha256=digest(Path(__file__)))
(Path(__file__).parent/'qualification.json').write_text(json.dumps(result,indent=2)+'\n')
print(result['status'])

base=ROOT/'reports/mpm-refinement-diagnostic-001';q=data(base/'qualification.json');process=data(base/'process/process.json');original=ROOT/'reports/mpm-cyclic-matrix-004/refined-particles/process.json';old=data(original)
measurements=[measured_cycle(w['frames'],process['dt_s'])for w in process['worlds']]
difference=abs(measurements[0]['maximum_compressive_reaction_N']-measurements[2]['maximum_compressive_reaction_N'])/max(abs(measurements[0]['maximum_compressive_reaction_N']),1e-6)
checks=[dict(name='owned_worker_completed',passed=q['status']=='diagnostic_executed_unqualified'and q['supervision']['returncode']==0 and q['supervision']['stopped']is True),
    dict(name='same_inputs_config_production_and_sdk_as_crashed_case',passed=process['inputs']==old['inputs']and process['config']==old['config']and process['source_sha256']==old['source_sha256']and{k:v['sha256']for k,v in process['sdk_sources'].items()}=={k:v['sha256']for k,v in old['sdk_sources'].items()}),
    dict(name='complete_three_world_cycles',passed=process['steps']==960 and len(measurements)==3),
    dict(name='cycle_summaries_independently_recomputed',passed=all(abs(m['residual_height_strain']-w['residual_height_strain'])<1e-9 and all(abs(m[k]-w['work'][k])<1e-9 for k in('loading_work_J','returned_work_J','net_platen_work_J'))for m,w in zip(measurements,process['worlds'])))]
assert all(c['passed']for c in checks)
out=ROOT/'reports/mpm-refinement-review-001';out.mkdir(exist_ok=False)
files=[base/'qualification.json',base/'worker/owner.json',base/'process/process.json',original]
result=dict(status='standalone_execution_verified_numerically_unqualified',recorded_utc=datetime.now(timezone.utc).isoformat(),scope='Same-source standalone diagnostic completed; neither the earlier crash cause nor the full matrix nor native coupling is qualified.',checks=checks,recomputed_measurements=measurements,duplicate_world_force_relative_difference=difference,original_duplicate_world_acceptance_limit=.02,duplicate_world_acceptance_passed=difference<.02,numerically_qualified=False,integrated_native_instrument=False,empirically_validated=False,input_sha256={str(p.relative_to(ROOT)):digest(p)for p in files},independent_integrator_sha256=digest(ROOT/'labenv/mpm_compression_audit.py'),review_sha256=digest(Path(__file__)))
(out/'qualification.json').write_text(json.dumps(result,indent=2)+'\n')
print(result['status'],'duplicate difference',difference)

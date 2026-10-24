"""Audit completed native evidence after verified coordinator/lease loss.

Preserves the original manifest and never invents an observed parent returncode.
This recovery is distinct from normally completed controlled campaign execution.
"""
import argparse
import hashlib
import json
import sys
from datetime import datetime,timezone
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from labenv.native_experiment_audit import audit
from labenv.native_supervisor import process_identity

p=argparse.ArgumentParser(description=__doc__);p.add_argument('campaign',type=Path);a=p.parse_args()
base=a.campaign.resolve();manifest_path=base/'campaign.json';original=manifest_path.read_bytes();manifest=json.loads(original)
guardian=json.loads((base/'lease-recovery.json').read_text())
if guardian.get('status')!='target_exited_lease_released' or process_identity(guardian['pid']) is not None:
    raise RuntimeError('Native worker exit and recovery-lease release have not been verified')
if manifest.get('coordinator_pid') and process_identity(manifest['coordinator_pid']) is not None:
    raise RuntimeError('Coordinator is still live; do not alter its manifest')
target=base/'final-execution';raw=(target/'qualification.json').read_bytes();r=json.loads(raw)
result=audit(r)
sources=r.get('source_sha256',{})
intact=bool(sources) and all((target/name).is_file() and hashlib.sha256((target/name).read_bytes()).hexdigest()==sha for name,sha in sources.items())
if not intact or not result['operation_integrity_passed']:
    raise RuntimeError('Completed operation/source integrity was not independently established')
audit_sources={f.name:f.read_bytes() for f in (Path(__file__),ROOT/'labenv/native_experiment_audit.py',ROOT/'labenv/native_numeric_audit.py')}
folder=target/'recovery-auditor';folder.mkdir(exist_ok=True)
for name,data in audit_sources.items():(folder/name).write_bytes(data)
result.update(qualification_sha256=hashlib.sha256(raw).hexdigest(),source_snapshots_intact=True,
    audit_sources_sha256={name:hashlib.sha256(data).hexdigest() for name,data in audit_sources.items()})
(target/'recovery-audit.json').write_text(json.dumps(result,indent=2)+'\n')
saved=base/'campaign-before-supervision-recovery.json'
if not saved.exists():saved.write_bytes(original)
recovery=dict(status='audited_after_parent_loss',native_operations_completed=True,
    scientific_valid_worlds=result['scientific_valid_worlds'],scientific_invalid_worlds=result['scientific_invalid_worlds'],
    native_qualification_sha256=result['qualification_sha256'],original_manifest_sha256=hashlib.sha256(saved.read_bytes()).hexdigest(),
    recovered_utc=datetime.now(timezone.utc).isoformat(),worker_pid=guardian['pid'],
    coordinator_completion_observed=False,controlled_throughput_qualified=False,
    incident='Coordinator exited; an overlapping reference GPU startup was observed and stopped; a PID-bound guardian protected the surviving native worker. No clean timing or normal coordinator completion is claimed.')
(base/'supervision-recovery.json').write_text(json.dumps(recovery,indent=2)+'\n')
manifest.update(status='audited_after_supervision_loss',supervision_recovery=recovery,
    final_summary={k:r.get(k) for k in ('operations_completed','scientific_valid_worlds','scientific_invalid_worlds','reset_isolation')})
manifest_path.write_text(json.dumps(manifest,indent=2)+'\n')
print(json.dumps(recovery,indent=2))

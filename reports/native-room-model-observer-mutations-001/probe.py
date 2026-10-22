"""Ensure the independent observer assessment rejects rehashed false evidence."""
import hashlib
import json
from pathlib import Path
import shutil
import sys
import tempfile

OUT=Path(__file__).resolve().parent;ROOT=OUT.parents[1];sys.path.insert(0,str(ROOT))
from scripts.check_room_observer import assess

source=ROOT/'reports/native-room-model-observer-001';checks=[];cases=[]
baseline=assess(source);checks.append(dict(name='original_record_passes',passed=baseline['status']=='passed'))
for kind in ('cross_world_choice','invented_explanation','invented_result_step','unscored_promoted_to_valid'):
    with tempfile.TemporaryDirectory(prefix='.observer-mutation-',dir=ROOT/'reports') as temp:
        bundle=Path(temp)/'bundle';shutil.copytree(source,bundle)
        manifest=json.loads((bundle/'manifest.json').read_text());name=manifest['worlds'][0]['evidence'];path=bundle/name;evidence=json.loads(path.read_text())
        if kind=='cross_world_choice':evidence['agent_decisions'][0]['world']=3
        elif kind=='invented_explanation':evidence['agent_decisions'][0]['explanation']='The measurement has been scientifically validated.'
        elif kind=='invented_result_step':evidence['agent_decisions'][0]['operation_result']['step']+=100
        else:
            manifest['outcome_summary']['scientific_valid']=8;manifest['outcome_summary']['scientific_unscored']=0
            manifest['worlds'][0]['outcome_summary']['scientific_valid']=2;manifest['worlds'][0]['outcome_summary']['scientific_unscored']=0
        path.write_text(json.dumps(evidence,separators=(',',':'))+'\n');manifest['files_sha256'][name]=hashlib.sha256(path.read_bytes()).hexdigest()
        (bundle/'manifest.json').write_text(json.dumps(manifest,separators=(',',':'))+'\n')
        result=assess(bundle);failures=[c['name'] for c in result['checks'] if not c['passed']]
        checks.append(dict(name=kind+'_independently_rejected_after_rehash',passed=result['status']=='failed' and bool(failures)))
        cases.append(dict(mutation=kind,result=result['status'],failed_checks=failures,changed_evidence_sha256=manifest['files_sha256'][name],changed_manifest_sha256=hashlib.sha256((bundle/'manifest.json').read_bytes()).hexdigest()))
paths=[Path(__file__),ROOT/'scripts/check_room_observer.py',ROOT/'labenv/room_agent_observer.py',ROOT/'labenv/room_observer.py']
for p in paths:
    if p!=Path(__file__):(OUT/p.name).write_bytes(p.read_bytes())
result=dict(status='passed' if all(c['passed'] for c in checks) else 'failed',scope=__doc__,checks=checks,cases=cases,
    original_manifest_sha256=hashlib.sha256((source/'manifest.json').read_bytes()).hexdigest(),source_sha256={str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in paths},
    limits='Synthetic evidence mutations and correspondence only. No new model inference, physics, scientific completion or recovery is claimed.')
(OUT/'qualification.json').write_text(json.dumps(result,indent=2)+'\n');print(result['status'],len(checks),'checks')
if result['status']!='passed':raise SystemExit(1)

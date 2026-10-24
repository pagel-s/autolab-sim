"""Root-reviewed once-only authorization builder; refuse every incomplete gate."""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent
TARGET = OUT / 'actual-assessment-approval.json'
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
read = lambda n: json.loads((ROOT / n).read_text())
if TARGET.exists():
    raise SystemExit('Existing authorization is immutable; no repeated admission')
initial = read('reports/postterminal-v5-root-source-review-001/review-and-174-approval.json')
runner = read('reports/postterminal-v5-root-source-review-001/runner-review.json')
assert initial['status'] == 'authorized_174_once_source_contract_clear'
assert runner['status'] == 'runner_contract_clear'
assert sha(ROOT / runner['path']) == runner['sha256']
for field in ('source_sha256', 'input_sha256'):
    for name, digest in initial[field].items():
        assert sha(ROOT / name) == digest, name
qname = 'reports/software-qualification-174/qualification.json'
rname = 'reports/python-runtime-independent-review-011/review.json'
tname = 'reports/python-runtime-independent-review-011/postterminal-review.json'
q, r, t = [read(n) for n in (qname, rname, tname)]
assert q['status'] == r['status'] == t['status'] == 'passed'
assert q['qualification_mode'] == r['qualification_mode'] == t['qualification_mode'] == 'fresh_process_per_test_module_v1'
assert q['production_full_suite_qualified'] is True
assert r['full_module_isolated_software_qualified'] is True
assert all(q[k] == 0 for k in ('failures', 'errors', 'skipped', 'infrastructure_errors', 'unittest_errors'))
assert q['test_count'] == r['test_count'] == 1365
assert len(q['source_sha256']) == r['source_count'] == 930
assert q['completed_module_workers'] == r['module_count'] == 240
assert q['sources_unchanged_during_run'] is True and q['final_source_bytes_match'] is True
assert t['generation_count'] == 242 and t['check_count'] == 2
assert all(c['passed'] is True for c in r['checks'])
assert q['test_id_coverage']['baseline_test_count'] == 1311
assert q['test_id_coverage']['baseline_missing_test_ids'] == []
assert r['launch_metadata_admissible'] is True
assert q['supervision']['returncode'] == 0 and q['supervision']['stopped'] is True
for name, digest in q['source_sha256'].items():
    assert sha(ROOT / name) == digest, name
assert not (ROOT / 'reports/development-owned-qualification-145/admission.json').exists()
output = 'reports/native-contact-short-cycle-cpu-v5-independent-assessment-001'
assert not (ROOT / output).exists()
inputs = [qname, rname, tname,
    'reports/postterminal-v5-root-source-review-001/review-and-174-approval.json',
    'reports/postterminal-v5-root-source-review-001/runner-review.json',
    'reports/native-contact-short-cycle-cpu-v3-independent-assessment-001/qualification.json',
    'reports/native-contact-short-cycle-cpu-v4-independent-assessment-001/qualification.json',
    *initial['input_sha256']]
record = dict(status='authorized_postterminal_V5_assessment_once',
    utc=datetime.now(timezone.utc).isoformat(), output=output,
    source_sha256=initial['source_sha256'],
    input_sha256={n: sha(ROOT / n) for n in inputs},
    qualification_mode='fresh174_for_new_assessor_producer172_unchanged',
    physical_simulator_calls=0, model_calls=0,
    missing_receipt_synthesis_allowed=False, automatic_retries_allowed=False,
    original_V3_status_remains='not_qualified', original_V4_status_remains='not_qualified',
    posthoc_contract_explicit=True, new_service_authorized=False,
    metadata_formatter_failure_retained=True,
    root_scope='Immutable145 raw-data reassessment only; exact JSON representation fix and genuine operational closure. No new numerical tolerance, physical call, runtime repair or retrospective admission.')
with TARGET.open('x') as stream:
    json.dump(record, stream, indent=2)
    stream.write('\n')
print(json.dumps(dict(status=record['status'], path=str(TARGET.relative_to(ROOT)), sha256=sha(TARGET))))

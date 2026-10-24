"""Pure source/route review: no socket, service, model, or SDK execution."""
import ast
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace
import sys

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
from labenv.development_observatory_v2 import ASSETS, handler

FILES = [
    'labenv/development_observatory_v2.py',
    'scripts/serve_development_observatory_v2.py',
    'viewer/observatory-v2.html', 'viewer/observatory-v2.js',
    'viewer/observatory-v2.css', 'tests/test_development_observatory_v2.py',
    'docs/development-observatory-v2.md',
]
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
before = {name: sha(ROOT/name) for name in FILES}
checks = []
def check(name, passed):
    checks.append(dict(name=name, passed=bool(passed)))
    assert passed, name

previous = json.loads((ROOT/'reports/development-observatory-independent-review-003/review.json').read_text())
check('all_seven_reviewed_v1_sources_remain_exact', all(
    sha(ROOT/name) == value for name, value in previous['reviewed_source_final_hashes'].items()))
for name in FILES:
    target = OUT/'sources'/name
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes((ROOT/name).read_bytes())
check('three_python_sources_parse_without_execution', all(
    isinstance(ast.parse((ROOT/name).read_text()), ast.Module)
    for name in FILES if name.endswith('.py')))

def request(path, method='GET', host='127.0.0.1:48888', guard=lambda: None, root=ROOT):
    obj = object.__new__(handler(root, guard))
    obj.path, obj.command = path, method
    obj.headers = {'Host': host}
    obj.server = SimpleNamespace(server_port=48888)
    captured = []
    def reply(code, body, mime='application/json; charset=utf-8'):
        captured.append((code, body, mime))
        return captured[-1]
    obj.reply = reply
    getattr(obj, 'do_'+method)()
    return captured[-1]

check('fixed_v2_assets_and_head_route_exact_bytes', all(
    request(route)[0:2] == (200, (ROOT/name).read_bytes()) and request(route, 'HEAD')[0] == 200
    for route, (name, _) in ASSETS.items()))
check('v1_css_dependency_remains_fixed_and_available',
    request('/observatory-v1.css')[0:2] == (200, (ROOT/'viewer/observatory-v1.css').read_bytes()) and
    (ROOT/'viewer/observatory-v2.css').read_text().startswith("@import url('/observatory-v1.css');"))
check('untrusted_host_refused_for_renderer_and_api',
    all(request(path, host='untrusted.example')[0] == 403 for path in ('/', '/api/evidence')))
check('queries_and_traversal_cannot_select_arbitrary_assets', all(
    request(path)[0] == 404 for path in ('/observatory-v2.js?arbitrary=1', '/../README.md')))
check('mutation_methods_inherit_405', all(
    request('/api/evidence', method)[0] == 405 for method in ('POST', 'PUT', 'PATCH', 'DELETE')))
def refuse():
    raise ValueError('Held source changed')
check('source_guard_refuses_renderer_and_evidence', all(
    request(path, guard=refuse)[0] == 503 for path in ('/', '/observatory-v2.js', '/api/evidence')))
check('private_evaluator_receipt_remains_refused',
    request('/api/receipt?id=biology_review&sha=0')[0] == 403)
fixture = OUT/'fixture'
(fixture/'viewer').mkdir(parents=True, exist_ok=True)
(fixture/'outside.css').write_text('private fixture')
(fixture/'viewer/observatory-v2.css').symlink_to(fixture/'outside.css')
check('resolved_v2_asset_escape_refused', request('/observatory-v2.css', root=fixture)[0] == 503)

html = (ROOT/'viewer/observatory-v2.html').read_text()
v1html = (ROOT/'viewer/observatory-v1.html').read_text()
check('html_changes_only_versioned_assets_and_existing_stage_anchor',
    html.replace('observatory-v2.css', 'observatory-v1.css').replace('observatory-v2.js', 'observatory-v1.js')
        .replace('http://127.0.0.1:8803/#stage', 'http://127.0.0.1:8803/') == v1html and
    'id="stage"' in (ROOT/'viewer/native-manager.html').read_text() and
    "'/'" in (ROOT/'scripts/serve_native_manager_observer.py').read_text() and
    'native-manager.html' in (ROOT/'scripts/serve_native_manager_observer.py').read_text())
js = (ROOT/'viewer/observatory-v2.js').read_text()
check('response_expansion_retained_by_decision_index_without_html_injection',
    "querySelectorAll('details[open]')" in js and 'details.open=expanded.has(String(d.index))' in js and
    'innerHTML' not in js and 'eval(' not in js and 'textContent' in js)
launcher = (ROOT/'scripts/serve_development_observatory_v2.py').read_text()
check('launcher_guards_v2_v1_assets_modules_and_catalog', all(
    token in launcher for token in ('catalog_path, *[ROOT/name', 'in V1_ASSETS.values()',
    "ROOT/'labenv/development_observatory_v1.py'", "ROOT/'labenv/development_observatory_v2.py'",
    'hashlib.sha256((ROOT/name).read_bytes()).hexdigest() != expected', 'source_guard=guard',
    'exist_ok=False', "ROOT/'reports'")))
check('all_seven_candidate_bytes_held_during_review', before == {name: sha(ROOT/name) for name in FILES})
report = dict(
    schema_version='development-observatory-v2-independent-source-review-1',
    reviewed_utc=datetime.now(timezone.utc).isoformat(), status='no_source_review_blocker',
    checks=checks, check_count=len(checks), input_sha256=before,
    v1_dependency_sha256=previous['reviewed_source_final_hashes'],
    prior_boundary_review=dict(path='reports/development-observatory-independent-review-003/review.json',
        sha256=sha(ROOT/'reports/development-observatory-independent-review-003/review.json')),
    findings=[], prior_reviewer_fixture_failure=dict(path='reports/development-observatory-v2-independent-review-001/execution-failure.json', sha256=sha(ROOT/'reports/development-observatory-v2-independent-review-001/execution-failure.json'), source_defect=False), validation='Independent static review plus pure in-process handler calls; no socket or service was created. Author four HTTP tests reported passed, not repeated by reviewer.',
    boundaries=[
        'V2 changes rendering only. V1 bounded public projection, original-input hashes, stale-review handling, private evaluator refusal and separate earlier native-run labels remain inherited.',
        'This source review does not qualify a future service process, visual layout or the whole package. Fresh software gate167 and separately owned service/browser checks remain pending.',
        'The iframe remains the earlier failed-gate native reference, not enactment of the biology decisions. No scientific or physical success follows from the renderer.'
    ], service_started=False, http_requests=False, model_calls=False, sdk_execution=False,
    existing_app_source_or_report_edits=False,
)
(OUT/'review.json').write_text(json.dumps(report, indent=2)+'\n')
print(json.dumps(dict(status=report['status'], checks=len(checks), input_sha256=before), indent=2))

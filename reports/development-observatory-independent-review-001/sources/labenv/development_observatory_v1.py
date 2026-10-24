"""Read-only, source-bound development evidence. Never starts lab/model work."""
import hashlib
import json
from pathlib import Path
from urllib.parse import parse_qs, urlsplit
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

ROOT = Path(__file__).resolve().parents[1]
ASSETS = {'/': ('viewer/observatory-v1.html', 'text/html; charset=utf-8'),
          '/observatory-v1.js': ('viewer/observatory-v1.js', 'text/javascript; charset=utf-8'),
          '/observatory-v1.css': ('viewer/observatory-v1.css', 'text/css; charset=utf-8')}
RECORDS = {
    'software': ('reports/software-qualification-165/qualification.json', False),
    'biology': ('reports/cfps-structured-agent-001/agent.json', True),
    'biology_review': ('reports/cfps-structured-agent-review-001/qualification.json', False),
    'physics': ('reports/native-contact-stationarity-cpu-001/qualification.json', True),
    'physics_case': ('reports/native-contact-stationarity-cpu-001/public_notify/qualification.json', True),
    'physics_review': ('reports/native-contact-stationarity-cpu-independent-review-002/review.json', False),
}


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def load_catalog(path):
    data = json.loads(Path(path).read_bytes())
    if set(data) != {'schema_version', 'records'} or data['schema_version'] != 'development-observatory-catalog-1' or set(data['records']) != set(RECORDS):
        raise ValueError('Exact versioned observatory aliases required')
    result = {}
    for alias, relative in data['records'].items():
        if (type(relative) is not str or not relative.startswith('reports/') or
                Path(relative).is_absolute() or '..' in Path(relative).parts or not relative.endswith('.json')):
            raise ValueError('Canonical report JSON path required')
        result[alias] = (relative, RECORDS[alias][1])
    return result


def raw_record(root, alias, records=None):
    relative, public = (RECORDS if records is None else records)[alias]
    root = Path(root).resolve(); path = root/relative
    if path.is_symlink() or not path.resolve().is_relative_to(root/'reports'):
        raise ValueError('Record escaped its declared report path')
    return path.read_bytes(), relative, public


def snapshot(root=ROOT, catalog=None):
    records, pointers, missing = {}, [], []
    for alias in (RECORDS if catalog is None else catalog):
        try:
            raw, relative, public = raw_record(root, alias, catalog)
            records[alias] = json.loads(raw)
            pointers.append(dict(id=alias, path=relative, sha256=digest(raw), receipt_available=public))
        except FileNotFoundError:
            missing.append(alias)
    software = records.get('software', {})
    agent = records.get('biology', {}); audit = records.get('biology_review', {})
    physical = records.get('physics', {}); case = records.get('physics_case', {})
    decisions = []
    for item in agent.get('decisions', []):
        response = item.get('step', {}).get('info', {}).get('public_response')
        decisions.append(dict(index=item.get('index'), status=item.get('status'),
            explanation=item.get('explanation'), command=item.get('command'), response=response))
    new_acquisitions = sum((item['response'] or {}).get('new_acquisitions', 0) for item in decisions)
    samples = [dict(iteration=item['iteration'], update_um=1e6*item['metrics']['maximum_actual_iteration_update_m'],
                    residual_rms_N=item['metrics']['fixed_state_z_residual_RMS_N'])
               for item in case.get('samples', []) if item.get('step') == 1 and 'metrics' in item]
    final = agent.get('final')
    return dict(schema_version='development-observatory-1', read_only=True,
        software=dict(status=software.get('status', 'pending'), tests=software.get('test_count'),
                      source_stable=software.get('sources_unchanged_during_run')),
        biology=dict(status=agent.get('status', 'pending'), actual_calls=len(agent.get('calls', [])),
            decisions=decisions, new_acquisitions=new_acquisitions,
            final=final, integrity=audit.get('execution_integrity_passed'),
            supported_recommendation=audit.get('recorded_source_recommendation_completed'),
            provider='Historical cell-free expression records; no fresh reaction or physical preparation.'),
        physics=dict(status=physical.get('status', 'pending'), actual_steps=physical.get('actual_solver_step_calls'),
            capture_complete=physical.get('diagnostic_capture_complete'), samples=samples,
            force_qualified=physical.get('force_acquisition_qualified'),
            profile_qualified=physical.get('numerical_profile_qualified'),
            full_lab_qualified=physical.get('full_native_lab_qualified'),
            scope='Separate CPU checkpoint diagnostic: 216 particles / 625 tetrahedra; not the full-room execution.',
            residual_scope='Frozen simultaneous-state residual, not the sequential solver colour-time RHS.'),
        native_room=dict(url='http://127.0.0.1:8803/',
            scope='Separate earlier native reference execution. Its compression numerical gate failed. These are recorded room states, not the biology actor.'),
        sources=pointers, missing=missing)


def handler(root=ROOT, source_guard=lambda: None, catalog=None):
    root = Path(root).resolve()
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *_):
            pass

        def reply(self, code, data, content_type='application/json; charset=utf-8'):
            self.send_response(code); self.send_header('Content-Type', content_type)
            self.send_header('Content-Length', str(len(data)))
            self.send_header('Cache-Control', 'no-store'); self.send_header('X-Content-Type-Options', 'nosniff')
            self.send_header('Content-Security-Policy', "default-src 'self'; script-src 'self'; style-src 'self'; frame-src http://127.0.0.1:8803; object-src 'none'; base-uri 'none'")
            self.end_headers()
            if self.command != 'HEAD': self.wfile.write(data)

        def do_GET(self):
            if self.headers.get('Host') not in {f'127.0.0.1:{self.server.server_port}', f'localhost:{self.server.server_port}'}:
                return self.reply(403, b'{}')
            address = urlsplit(self.path)
            try:
                source_guard()
                if address.path in ASSETS and not address.query:
                    relative, mime = ASSETS[address.path]
                    return self.reply(200, (root/relative).read_bytes(), mime)
                if address.path == '/api/evidence' and not address.query:
                    return self.reply(200, json.dumps(snapshot(root, catalog), allow_nan=False).encode())
                if address.path == '/api/receipt':
                    query = parse_qs(address.query, keep_blank_values=True)
                    if set(query) != {'id', 'sha'} or any(len(v) != 1 for v in query.values()):
                        return self.reply(400, b'{}')
                    raw, _, public = raw_record(root, query['id'][0], catalog)
                    if not public: return self.reply(403, b'{}')
                    if digest(raw) != query['sha'][0]: return self.reply(409, b'{}')
                    return self.reply(200, raw)
                return self.reply(404, b'{}')
            except KeyError:
                return self.reply(404, b'{}')
            except FileNotFoundError:
                return self.reply(404, b'{}')
            except (ValueError, OSError, TypeError):
                return self.reply(503, b'{"status":"evidence_unavailable"}')

        do_HEAD = do_GET

        def do_POST(self): self.reply(405, b'{}')
        do_PUT = do_POST
        do_PATCH = do_POST
        do_DELETE = do_POST
    return Handler


def server(port, root=ROOT, source_guard=lambda: None, catalog=None):
    return ThreadingHTTPServer(('127.0.0.1', port), handler(root, source_guard, catalog))

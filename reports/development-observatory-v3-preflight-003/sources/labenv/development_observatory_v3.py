"""Source-bound public evidence-state view; never infers effects from proposals."""
import json
from pathlib import Path
from urllib.parse import parse_qs, urlsplit
from http.server import ThreadingHTTPServer
from .development_observatory_v1 import build_snapshot as base_snapshot, raw_record, digest
from .development_observatory_v2 import handler as base_handler
from .public_evidence_view_v1 import receipt_effect, cfps_state_view

ASSETS = {
    '/': ('viewer/observatory-v3.html', 'text/html; charset=utf-8'),
    '/observatory-v3.js': ('viewer/observatory-v3.js', 'text/javascript; charset=utf-8'),
    '/observatory-v3.css': ('viewer/observatory-v3.css', 'text/css; charset=utf-8'),
}


def build_snapshot(root, catalog=None):
    data, _ = base_snapshot(root, catalog)
    biology = data['biology']
    biology['evidence_state'] = None
    for decision in biology['decisions']:
        decision['effect'] = receipt_effect(decision['response'])
    if any(p['id'] == 'biology' for p in data['sources']):
        raw, _, _ = raw_record(root, 'biology', catalog)
        pointer = next(p for p in data['sources'] if p['id'] == 'biology')
        if digest(raw) != pointer['sha256']:
            raise ValueError('Actor changed during the observation; no mixed snapshot served')
        actor = json.loads(raw)
        for decision in reversed(actor['decisions']):
            observed = decision.get('step', {}).get('observation')
            side = 'after_step'
            if observed is None:
                observed, side = decision.get('observation'), 'before_decision'
            if observed is not None:
                if type(observed) is not dict:
                    raise ValueError('Actual public observation must be a mapping')
                if observed.get('schema_version') == 'cfps-lysate-transfer-1':
                    public = observed
                elif type(observed.get('public_json')) is str:
                    public = json.loads(observed['public_json'])
                else:
                    raise ValueError('Unknown actual public-observation encoding')
                try:
                    state = cfps_state_view(public)
                except KeyError as exc:
                    raise ValueError('Incomplete actual public-evidence state') from exc
                state['observation_basis'] = dict(decision_index=decision.get('index'), side=side)
                biology['evidence_state'] = state
                break
    data['schema_version'] = 'development-observatory-3'
    receipts = {}
    for pointer in data['sources']:
        pointer.pop('receipt_sha256', None)
        if not pointer['receipt_available']:
            continue
        domain = 'biology' if pointer['id'] == 'biology' else 'physics'
        roles = {'biology', 'biology_review'} if domain == 'biology' else {'physics', 'physics_case', 'physics_review'}
        body = dict(schema_version='observatory-public-projection-receipt-2',
            selected_alias=pointer['id'], source_inputs=[dict(id=p['id'], path=p['path'], sha256=p['sha256'])
                for p in data['sources'] if p['id'] in roles], display=data[domain])
        raw = json.dumps(body, sort_keys=True, separators=(',', ':'), allow_nan=False).encode()
        pointer['receipt_sha256'] = digest(raw); receipts[pointer['id']] = raw
    return data, receipts


def handler(root, source_guard=lambda: None, catalog=None):
    root = Path(root).resolve()
    parent = base_handler(root, source_guard, catalog)
    class Handler(parent):
        def do_GET(self):
            address = urlsplit(self.path)
            special = address.path in ASSETS or address.path in {'/api/evidence', '/api/receipt'}
            if not special:
                return super().do_GET()
            if self.headers.get('Host') not in {f'127.0.0.1:{self.server.server_port}', f'localhost:{self.server.server_port}'}:
                return self.reply(403, b'{}')
            try:
                source_guard()
                if address.path in ASSETS and not address.query:
                    relative, mime = ASSETS[address.path]; path = root/relative
                    if not path.resolve().is_relative_to(root/'viewer'):
                        raise ValueError('Renderer asset escaped its fixed directory')
                    return self.reply(200, path.read_bytes(), mime)
                if address.path == '/api/evidence' and not address.query:
                    data, _ = build_snapshot(root, catalog)
                    return self.reply(200, json.dumps(data, allow_nan=False).encode())
                if address.path == '/api/receipt':
                    query = parse_qs(address.query, keep_blank_values=True)
                    if set(query) != {'id', 'sha'} or any(len(v) != 1 for v in query.values()):
                        return self.reply(400, b'{}')
                    alias = query['id'][0]; _, _, public = raw_record(root, alias, catalog)
                    if not public:
                        return self.reply(403, b'{}')
                    _, receipts = build_snapshot(root, catalog); raw = receipts[alias]
                    if digest(raw) != query['sha'][0]:
                        return self.reply(409, b'{}')
                    return self.reply(200, raw)
                return self.reply(404, b'{}')
            except (KeyError, FileNotFoundError):
                return self.reply(404, b'{}')
            except (ValueError, OSError, TypeError):
                return self.reply(503, b'{"status":"evidence_unavailable"}')
        do_HEAD = do_GET
    return Handler


def server(port, root, source_guard=lambda: None, catalog=None):
    return ThreadingHTTPServer(('127.0.0.1', port), handler(root, source_guard, catalog))

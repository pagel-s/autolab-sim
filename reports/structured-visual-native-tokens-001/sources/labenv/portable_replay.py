"""Export and serve a recorded scientific replay without a simulator dependency.

Serving uses only Python's standard library and content-addressed bundle files.
Export lazily imports the existing CPU/USD observer. No model or simulator runs.
Recorded qualification is retained; live ownership is always explicitly false.
"""
from __future__ import annotations

import argparse
from copy import deepcopy
from datetime import datetime, timezone
import hashlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path, PurePosixPath
import re
import select
import signal
import threading
from urllib.parse import parse_qs, unquote, urlencode, urlparse

SCHEMA = 'autolab-portable-recorded-replay-1'
DEFAULT_CASES = ('native-room-reference-program-002', 'native-room-model-program-001')
RECORDED_SCOPE = ('Recorded evidence only. No live model, native worker, GPU or robot control. '
                  'Separate reference and model cases are not a controlled causal comparison. '
                  'Exact discrete recorded poses and material states; no interpolated motion. '
                  'Synthetic elasticity is not empirical material validation.')


def encoded(value):
    return (json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False) + '\n').encode()


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def safe_path(root, name):
    if not isinstance(name, str) or '\\' in name or '\x00' in name:
        raise ValueError('Bounded relative bundle path required')
    p = PurePosixPath(name)
    if p.is_absolute() or not p.parts or any(part in ('', '.', '..') for part in p.parts) or str(p) != name:
        raise ValueError('Canonical relative bundle path required')
    root = Path(root).resolve()
    path = root.joinpath(*p.parts)
    if any(item.is_symlink() for item in [path, *path.parents] if item != root and item.is_relative_to(root)):
        raise ValueError('Bundle symlinks are forbidden')
    if not path.resolve().is_relative_to(root):
        raise ValueError('Bundle path leaves its directory')
    return path


def route_key(path, query=None):
    return path + ('?' + urlencode(sorted(query.items())) if query else '')


def recorded_state(value, captured_utc):
    """Only liveness/presentation metadata changes; scientific evidence stays exact."""
    value = deepcopy(value)
    value.update(recorded_only=True, live_ownership_verified=False, native_worker_verified=False,
                 model_service_verified=False, owner_verified=False, replay_captured_utc=captured_utc)
    value['native_runtime'] = dict(verified=False, worker=None, scope='Portable recorded replay; no native runtime exists.')
    # A dependency queue describes an earlier machine, not a facility provided
    # by this standalone package. The original evidence aliases remain intact.
    value['queue'] = []
    if value.get('native_wire'):
        value['native_wire']['current_service_identity_verified'] = False
    value['scope'] = RECORDED_SCOPE
    return value


def evidence_names(value):
    """UI-visible aliases only; never recursively follow untrusted evidence JSON."""
    names = set()
    if isinstance(value, dict):
        for key, child in value.items():
            if key in ('source', 'program_source', 'journal_source', 'events_source', 'artifact', 'trace', 'state_source', 'image', 'path') and isinstance(child, str) and child.startswith('reports/') and PurePosixPath(child).suffix in ('.json', '.jsonl', '.png'):
                names.add(child)
            names.update(evidence_names(child))
    elif isinstance(value, list):
        for child in value:
            names.update(evidence_names(child))
    return names


def scientific_payloads(root, report, cases):
    """Bind a human-only arithmetic projection to its receipts and exact inputs."""
    root = Path(root).resolve()
    report = Path(report).resolve()
    relative = str(report.relative_to(root))
    safe_path(root, relative)
    raw = report.read_bytes()
    value = json.loads(raw)
    qualification_path = report.with_name('qualification.json')
    qualification = json.loads(qualification_path.read_text())
    if (qualification.get('status') != 'passed' or qualification.get('projection_integrity_passed') is not True
            or qualification.get('projection_sha256') != digest(raw)):
        raise ValueError('Scientific explanation needs its bound successful projection receipt')
    if value.get('schema_version') != 'scientific-consequences-1' or value.get('evaluator_only') is not True or value.get('never_agent_input') is not True:
        raise ValueError('Only an explicitly evaluator-only scientific explanation is admitted')
    if set(value.get('runs', {})) != set(cases):
        raise ValueError('Scientific explanation cases differ from the replay')
    guards = {}
    for name, sha in qualification['source_sha256'].items():
        path = safe_path(root, name)
        if digest(path.read_bytes()) != sha:
            raise ValueError('Scientific explanation source changed: ' + name)
        guards[name] = sha
    for run, payload in value['runs'].items():
        if (payload.get('run') != run or payload.get('evaluator_only') is not True
                or payload.get('never_agent_input') is not True
                or [w['world'] for w in payload.get('worlds', [])] != list(range(4))):
            raise ValueError('Scientific explanation run or world boundary is invalid')
        for name, sha in payload['input_sha256'].items():
            if digest(safe_path(root, name).read_bytes()) != sha:
                raise ValueError('Scientific explanation input changed: ' + name)
            guards[name] = sha
    return value, qualification, guards


def export_bundle(root, destination, *, cases=DEFAULT_CASES, scientific_report=None):
    from . import program_observer as observer
    root, destination = Path(root).resolve(), Path(destination).resolve()
    if not cases or len(set(cases)) != len(cases) or any(not observer.RUN.fullmatch(case) for case in cases):
        raise ValueError('Distinct known scientific program cases required')
    destination.mkdir(parents=True, exist_ok=False)
    created = datetime.now(timezone.utc).isoformat()
    manifest = dict(schema_version=SCHEMA, created_utc=created, scope=RECORDED_SCOPE,
                    recorded_only=True, live_ownership_verified=False, native_worker_verified=False,
                    model_service_verified=False, gpu_physics_started=False, cases=[], files={}, routes={}, aliases={})
    source_hashes = {}
    def add(raw, mime, suffix):
        sha = digest(raw)
        name = 'blobs/' + sha + suffix
        path = destination / name
        path.parent.mkdir(exist_ok=True)
        if path.exists() and path.read_bytes() != raw:
            raise ValueError('Content-address collision')
        if not path.exists():
            path.write_bytes(raw)
        manifest['files'][name] = dict(sha256=sha, bytes=len(raw), mime=mime)
        return name
    def endpoint(path, value, query=None):
        manifest['routes'][route_key(path, query)] = add(encoded(value), 'application/json', '.json')
    aliases = set()
    scientific_guards = {}
    if scientific_report is not None:
        scientific_report = Path(scientific_report).resolve()
        scientific, qualification, scientific_guards = scientific_payloads(root, scientific_report, cases)
        aliases.update((str(scientific_report.relative_to(root)), str(scientific_report.with_name('qualification.json').relative_to(root))))
        for run, payload in scientific['runs'].items():
            endpoint('/api/scientific-consequence', payload, dict(run=run))
            aliases.update(evidence_names(payload))
        manifest['scientific_consequence'] = dict(
            evaluator_only=True, never_agent_input=True, recorded_final_outcomes=True,
            scope=scientific['scope'], projection_source=str(scientific_report.relative_to(root)),
            qualification_source=str(scientific_report.with_name('qualification.json').relative_to(root)),
            projection_sha256=qualification['projection_sha256'], source_sha256=qualification['source_sha256'])
    for case in cases:
        summary = None
        for world in range(4):
            state = observer.state(root, case, 'execution', world)
            proof = state.get('assessment') or {}
            if not state.get('replay_available') or proof.get('bound_to_inputs') is not True or proof.get('execution_integrity_passed') is not True:
                raise ValueError('Only completed independently bound physical evidence can be exported: ' + case)
            if summary is None:
                summary = dict(id=case, phase='execution', worlds=4, kind=state['controller'],
                               recorded_only=True, valid=proof['valid'], invalid=proof['invalid'], unscored=proof['unscored'],
                               assessment_artifact=proof['artifact'], comparison_scope='Separate recorded case; no causal improvement claim.')
            payloads = dict(state=recorded_state(state, created), scene=observer.scene(root, case, world),
                            robot=observer.robot_geometry(root, case, 'execution', world),
                            trajectory=observer.trajectory(root, case, 'execution', world))
            if state.get('native_image'):
                aliases.add(str(PurePosixPath(state['native_image']['path']).with_name('frame.json')))
            for name, payload in payloads.items():
                aliases.update(evidence_names(payload))
                for phase in (None, 'execution'):
                    query = dict(run=case, world=str(world))
                    if phase is not None:
                        query['phase'] = phase
                    endpoint('/api/' + name, payload, query)
            for job in state['jobs']:
                payload = observer.instrument(root, case, 'execution', world, job['id'])
                aliases.update(evidence_names(payload))
                for phase in (None, 'execution'):
                    query = dict(run=case, world=str(world), job=job['id'])
                    if phase is not None:
                        query['phase'] = phase
                    endpoint('/api/instrument', payload, query)
        manifest['cases'].append(summary)
    for name in sorted(aliases):
        path = safe_path(root, name)
        if not path.is_relative_to(root / 'reports') or path.suffix not in ('.json', '.jsonl', '.png'):
            raise ValueError('Only report JSON/JSONL/PNG aliases may be exported')
        before = path.stat()
        raw = path.read_bytes()
        after = path.stat()
        if (before.st_ino, before.st_size, before.st_mtime_ns) != (after.st_ino, after.st_size, after.st_mtime_ns):
            raise ValueError('Source evidence advanced during export')
        if path.suffix == '.png' and not raw.startswith(b'\x89PNG\r\n\x1a\n'):
            raise ValueError('Invalid PNG evidence')
        if path.suffix == '.json':
            json.loads(raw)
        if path.suffix == '.jsonl':
            for line in raw.splitlines():
                if line:
                    json.loads(line)
        mime = 'image/png' if path.suffix == '.png' else 'application/x-ndjson' if path.suffix == '.jsonl' else 'application/json'
        manifest['aliases'][name] = add(raw, mime, path.suffix)
        source_hashes[name] = digest(raw)
    endpoint('/api/catalog', dict(runs=[dict(id=case['id'], status='recorded', kind=case['kind']) for case in manifest['cases']],
                                  recorded_only=True, scope=RECORDED_SCOPE))
    # Adapt copies only. The original viewer and original source evidence are not changed.
    html = (root / 'viewer/programs.html').read_text()
    html = html.replace('SCIENTIFIC CONTROL ROOM', 'RECORDED SCIENTIFIC REPLAY')
    html = html.replace('Follow the program, the physical execution and the evidence behind a conclusion.',
                        'Portable recorded evidence: exact robot poses, programs, instrument states and scientific outcomes. No live simulator or model runs here.')
    html = html.replace('/?run=native-room-probe-transfer-003', '/?run=' + cases[-1])
    html = html.replace('http://127.0.0.1:8788/room.html?bundle=native-room-arena-observer-001', '/manifest.json')
    html = html.replace('Separate recorded Arena reference ↗', 'Replay manifest and checksums ↗')
    html = html.replace('<main>', '<div class="notice" role="note">RECORDED-ONLY REPLAY · No live model, GPU, native worker or robot control. Reference and model cases are separate records, not a controlled improvement comparison. Synthetic material model; no empirical validation.</div><main>')
    js = (root / 'viewer/programs.js').read_text()
    replacements = {
        "||'program-rehearsal-campaign-001'": "||'" + cases[0] + "'",
        "text('connection','Observer online')": "text('connection','Recorded offline replay')",
        "'Latest recorded sample · age '+view.pose.age_s.toFixed(1)+' s. Device and camera clocks are separate.'": "'Frozen recorded native sample. Device, pose and camera clocks remain separate.'",
        "+view.native_image.age_s.toFixed(1)+' s old'": "+'recorded capture'",
        "el('job').value||view.jobs[0]?.id": "view.jobs.some(j=>j.id===el('job').value)?el('job').value:view.jobs[0]?.id",
        "await refresh(true);setInterval(()=>{if(!document.hidden)refresh();},4000);": "await refresh(true);",
    }
    for old, new in replacements.items():
        if old not in js:
            raise ValueError('Portable frontend adaptation no longer matches its source: ' + old)
        js = js.replace(old, new)
    if scientific_report is not None:
        marker = 'function share(){historyReplace();}'
        if marker not in js or '<main>' not in html or '</head>' not in html:
            raise ValueError('Scientific explanation integration no longer matches its source')
        js = js.replace(marker, "function share(){historyReplace();globalThis.dispatchEvent(new CustomEvent('autolab-replay-selection',{detail:{run,world,phase}}));}")
        html = html.replace('</head>', '<link rel="stylesheet" href="/scientific-consequences.css"></head>')
        html = html.replace('<main>', '<section id="scientificConsequences" class="science-consequence" aria-live="polite"><p>Loading recorded final scientific consequences…</p></section><main>')
        html = html.replace('<script type="module" src="/programs.js"></script>', '<script type="module" src="/portable-scientific-consequences.js"></script><script type="module" src="/programs.js"></script>')
    static = {
        '/': (html.encode(), 'text/html; charset=utf-8', '.html'),
        '/programs.html': (html.encode(), 'text/html; charset=utf-8', '.html'),
        '/programs.js': (js.encode(), 'text/javascript; charset=utf-8', '.js'),
    }
    for route, file, mime, suffix in (
        ('/programs.css', 'programs.css', 'text/css; charset=utf-8', '.css'),
        ('/program-evidence.js', 'program-evidence.js', 'text/javascript; charset=utf-8', '.js'),
        ('/program-scene.js', 'program-scene.js', 'text/javascript; charset=utf-8', '.js'),
        ('/three.js', 'vendor/three-r128.min.js', 'text/javascript; charset=utf-8', '.js'),
        ('/three.LICENSE', 'vendor/three.LICENSE', 'text/plain; charset=utf-8', '.txt'),
    ):
        static[route] = ((root / 'viewer' / file).read_bytes(), mime, suffix)
    if scientific_report is not None:
        for name, mime, suffix in (('scientific-consequences.js', 'text/javascript; charset=utf-8', '.js'),
                                   ('scientific-consequences.css', 'text/css; charset=utf-8', '.css'),
                                   ('portable-scientific-consequences.js', 'text/javascript; charset=utf-8', '.js')):
            static['/' + name] = ((root / 'viewer' / name).read_bytes(), mime, suffix)
    for route, (raw, mime, suffix) in static.items():
        manifest['routes'][route] = add(raw, mime, suffix)
    runtime = Path(__file__).read_bytes()
    launcher = b"from portable_replay import serve_main\nif __name__ == '__main__':\n    raise SystemExit(serve_main())\n"
    readme = ('# AutoLab portable scientific replay\n\n' + RECORDED_SCOPE + '\n\n'
              'Requires Python 3.10+ and a browser with WebGL. No extra Python packages, GPU, model, Isaac, USD or online service.\n\n'
              'Run `python3 serve.py --bundle . --port 8802` and open http://127.0.0.1:8802/.\n'
              'The server verifies every bundle file before starting and verifies served bytes again on each request.\n'
              'Choose either recorded case, change laboratory, scrub exact robot poses, inspect program nodes, and select Inside material for native snapshots.\n'
              'Original JSON/JSONL/PNG evidence is retained byte-for-byte behind manifest-bounded aliases.\n'
              'The manifest hash is a checksum, not an independently authenticated signature; compare it to the separately supplied export report.\n').encode()
    for name, raw, mime in (('portable_replay.py', runtime, 'text/x-python'), ('serve.py', launcher, 'text/x-python'), ('README.md', readme, 'text/markdown')):
        (destination / name).write_bytes(raw)
        manifest['files'][name] = dict(sha256=digest(raw), bytes=len(raw), mime=mime)
    manifest['original_evidence_sha256'] = source_hashes
    export_sources = [
        'labenv/portable_replay.py', 'labenv/program_observer.py', 'labenv/room_observer.py',
        'viewer/programs.html', 'viewer/programs.js', 'viewer/program-evidence.js', 'viewer/program-scene.js', 'viewer/programs.css']
    if scientific_report is not None:
        export_sources += ['viewer/scientific-consequences.js', 'viewer/scientific-consequences.css', 'viewer/portable-scientific-consequences.js']
    manifest['export_source_sha256'] = {name: digest((root / name).read_bytes()) for name in export_sources}
    raw_manifest = encoded(manifest)
    (destination / 'manifest.json').write_bytes(raw_manifest)
    (destination / 'MANIFEST.sha256').write_text(digest(raw_manifest) + '\n')
    verify_bundle(destination)
    # Ensure export did not modify or race its original evidence.
    if any(digest((root / name).read_bytes()) != sha for name, sha in source_hashes.items()):
        raise ValueError('Original evidence changed during export')
    if any(digest(safe_path(root, name).read_bytes()) != sha for name, sha in scientific_guards.items()):
        raise ValueError('Scientific explanation evidence or source changed during export')
    return dict(status='exported_and_verified', manifest_sha256=digest(raw_manifest), cases=manifest['cases'],
                unique_files=len(manifest['files']), evidence_aliases=len(manifest['aliases']), routes=len(manifest['routes']),
                bytes=sum(meta['bytes'] for meta in manifest['files'].values()), recorded_only=True,
                live_ownership_verified=False, native_worker_verified=False, model_service_verified=False, scope=RECORDED_SCOPE)


def verify_bundle(root, expected_manifest_sha256=None):
    root = Path(root).resolve()
    raw = safe_path(root, 'manifest.json').read_bytes()
    pin = safe_path(root, 'MANIFEST.sha256').read_text().strip()
    if not re.fullmatch('[0-9a-f]{64}', pin) or digest(raw) != pin or (expected_manifest_sha256 is not None and pin != expected_manifest_sha256):
        raise ValueError('Replay manifest checksum does not match')
    manifest = json.loads(raw)
    if manifest.get('schema_version') != SCHEMA or manifest.get('recorded_only') is not True:
        raise ValueError('Known recorded-only replay schema required')
    if any(manifest.get(key) is not False for key in ('live_ownership_verified', 'native_worker_verified', 'model_service_verified', 'gpu_physics_started')):
        raise ValueError('Portable replay cannot claim live runtime ownership')
    for name, meta in manifest['files'].items():
        data = safe_path(root, name).read_bytes()
        if len(data) != meta['bytes'] or digest(data) != meta['sha256']:
            raise ValueError('Replay file checksum does not match: ' + name)
    for category in ('routes', 'aliases'):
        if any(name not in manifest['files'] for name in manifest[category].values()):
            raise ValueError('Replay mapping references an unlisted file')
    for name, blob in manifest['aliases'].items():
        if not name.startswith('reports/') or PurePosixPath(name).suffix not in ('.json', '.jsonl', '.png'):
            raise ValueError('Known report evidence alias required')
        safe_path(root, name)
        if manifest['files'][blob]['sha256'] != manifest['original_evidence_sha256'][name]:
            raise ValueError('Original evidence alias digest differs')
    return manifest


def handler_for(root, expected_manifest_sha256=None):
    root = Path(root).resolve()
    manifest = verify_bundle(root, expected_manifest_sha256)
    manifest_bytes = (root / 'manifest.json').read_bytes()
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *_args):
            pass
        def reply(self, raw, status=200, mime='application/json'):
            if not isinstance(raw, bytes):
                raw = encoded(raw)
            self.send_response(status)
            self.send_header('Content-Type', mime)
            self.send_header('Content-Length', str(len(raw)))
            self.send_header('Cache-Control', 'no-store')
            self.send_header('X-Content-Type-Options', 'nosniff')
            self.end_headers()
            try:
                self.wfile.write(raw)
            except (BrokenPipeError, ConnectionResetError):
                pass
        def do_GET(self):
            if self.headers.get('Host') not in (f'127.0.0.1:{self.server.server_port}', f'localhost:{self.server.server_port}'):
                return self.reply(dict(error='Local replay host required'), 403)
            try:
                if (root / 'manifest.json').read_bytes() != manifest_bytes:
                    raise ValueError('Replay manifest changed after startup')
                parsed = urlparse(self.path)
                path = unquote(parsed.path)
                query = parse_qs(parsed.query, keep_blank_values=True, strict_parsing=True)
                if any(len(values) != 1 for values in query.values()):
                    raise ValueError('Duplicate replay query parameters are forbidden')
                query = {key: values[0] for key, values in query.items()}
                if path == '/health' and not query:
                    return self.reply(dict(status='ready', recorded_only=True, live_ownership_verified=False,
                                           native_worker_verified=False, model_service_verified=False, gpu_physics_started=False))
                if path == '/manifest.json' and not query:
                    return self.reply(manifest_bytes)
                if path == '/evidence':
                    if set(query) - {'path', 'sha256'} or 'path' not in query:
                        raise ValueError('Known report alias and optional digest required')
                    name = manifest['aliases'].get(query['path'])
                    if name is None:
                        return self.reply(dict(error='Unknown replay evidence alias'), 404)
                else:
                    name = manifest['routes'].get(route_key(path, query))
                    if name is None:
                        return self.reply(dict(error='Unknown recorded replay route'), 404)
                meta = manifest['files'][name]
                raw = safe_path(root, name).read_bytes()
                if digest(raw) != meta['sha256'] or len(raw) != meta['bytes']:
                    raise ValueError('Replay file bytes no longer match the manifest')
                if 'sha256' in query and query['sha256'] != meta['sha256']:
                    raise ValueError('Requested evidence checksum differs from the captured record')
                return self.reply(raw, mime=meta['mime'])
            except (OSError, ValueError, KeyError, TypeError) as exc:
                return self.reply(dict(error=str(exc)), 409)
        def do_POST(self):
            self.reply(dict(error='Recorded replay is read-only; no model, robot, launch, reset or device actions.'), 405)
        do_PUT = do_DELETE = do_PATCH = do_POST
    return Handler


def serve_main(argv=None):
    # Keep the copied standalone server parent-bound when an owned launcher is
    # used. An ordinary collaborator console needs no project helper package.
    parent = os.environ.pop('AUTOLAB_OWNED_COMMAND_PARENT_PID', None)
    if parent is not None:
        if not parent.isdecimal() or int(parent) <= 1 or os.getppid() != int(parent):
            raise RuntimeError('Portable replay owner identity is missing or changed')
        descriptor = os.pidfd_open(int(parent))
        def parent_watch():
            try:
                poll = select.poll()
                poll.register(descriptor, select.POLLIN)
                poll.poll()
                os.kill(os.getpid(), signal.SIGINT)
            finally:
                os.close(descriptor)
        threading.Thread(target=parent_watch, daemon=True, name='portable-replay-parent-watch').start()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--bundle', type=Path, default=Path(__file__).resolve().parent)
    parser.add_argument('--port', type=int, default=8802)
    parser.add_argument('--expected-manifest-sha256')
    args = parser.parse_args(argv)
    server = ThreadingHTTPServer(('127.0.0.1', args.port), handler_for(args.bundle, args.expected_manifest_sha256))
    print('Recorded-only replay: http://127.0.0.1:' + str(server.server_port) + '/', flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
    return 0

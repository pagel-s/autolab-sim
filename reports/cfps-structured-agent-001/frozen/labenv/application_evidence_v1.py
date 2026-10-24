"""Read-only human application view; never an agent observation or a launcher.

Reported state, acquired evidence and separately assessed outcomes stay distinct.
Every displayed decision and measurement retains its exact source-file digest.
This view does not qualify a workflow, safety, empirical fidelity or agent benefit.
"""
from copy import deepcopy
import hashlib
from http.server import BaseHTTPRequestHandler
import json
from pathlib import Path, PurePosixPath
import re
import time
from urllib.parse import parse_qs, urlparse

CONFIG = 'configs/frontier-applications-v1.json'
KINDS = {'materials', 'cfps', 'planned'}
MAX_JSON = 32 * 1024 * 1024
MAX_BOUND_BYTES = 512 * 1024 * 1024


def confined(root, name):
    p = PurePosixPath(name)
    if not isinstance(name, str) or p.is_absolute() or '..' in p.parts or str(p) != name:
        raise ValueError('Canonical relative evidence path required')
    root = Path(root).resolve()
    path = root / name
    if not path.resolve().is_relative_to(root):
        raise ValueError('Evidence path escaped its root')
    return path


def snapshot(root, name, optional=True):
    path = confined(root, name)
    try:
        a = path.stat()
        if a.st_size > MAX_JSON:
            raise ValueError('Evidence exceeds inline size bound')
        raw = path.read_bytes()
        b = path.stat()
    except FileNotFoundError:
        if optional:
            return None
        raise
    key = lambda s: (s.st_dev, s.st_ino, s.st_size, s.st_mtime_ns, s.st_ctime_ns)
    if key(a) != key(b):
        raise ValueError('Evidence changed during its read; refresh')
    return dict(path=name, sha256=hashlib.sha256(raw).hexdigest(), mtime_s=b.st_mtime, raw=raw,
                data=json.loads(raw, parse_constant=lambda x: (_ for _ in ()).throw(ValueError('Nonfinite JSON: '+x))))


def load_catalog(root):
    config = snapshot(root, CONFIG, False)
    value = config['data']
    if value['schema_version'] != 'frontier-applications-1' or not value['applications']:
        raise ValueError('Versioned application catalog required')
    seen = set()
    for spec in value['applications']:
        if not re.fullmatch('[a-z][a-z0-9-]{1,50}', spec['id']) or spec['id'] in seen or spec['kind'] not in KINDS:
            raise ValueError('Unique known application kind required')
        seen.add(spec['id'])
        for name in spec['reports'].values():
            confined(root, name)
            if not name.startswith('reports/') or not name.endswith('.json'):
                raise ValueError('Application reports must be explicit report JSON')
        for key,basis in spec.get('assessment_bases',{}).items():
            if key not in spec['reports'] or basis not in ('root','folder'):
                raise ValueError('Explicit assessment input-map basis required')
        for view in spec['views']:
            parsed = urlparse(view['url'])
            if parsed.scheme != 'http' or parsed.hostname != '127.0.0.1' or parsed.username or parsed.password:
                raise ValueError('Explicit loopback operator view required')
    return config


def pointer(record, **extra):
    return dict(path=record['path'], sha256=record['sha256'], **extra)


def bind_assessment(root, record, basis=None):
    """Recheck declared raw inputs; report flags never become generic success."""
    if record is None:
        return dict(status='not_recorded', checks_passed=None, raw_inputs_match=None, flags={})
    data = record['data']
    checks = data.get('checks', [])
    if isinstance(checks,list):
        checks_passed=bool(checks) and all(isinstance(c,dict)and c.get('passed')is True for c in checks)
    elif isinstance(checks,dict):
        checks_passed=bool(checks)and all(c is True or isinstance(c,dict)and c.get('passed')is True for c in checks.values())
    else:
        checks_passed=False
        checks=[]
    matched = None
    error = None
    inputs = data.get('input_sha256')
    if inputs:
        try:
            if not isinstance(inputs, dict) or len(inputs) > 2048:
                raise ValueError('Bounded assessment input map required')
            if basis not in ('root','folder'):
                raise ValueError('Receipt requires an explicit root/folder input-map basis')
            base = Path(root).resolve() if basis=='root' else confined(root,record['path']).parent
            total = 0
            matched = True
            for name, digest in inputs.items():
                if not isinstance(digest, str) or not re.fullmatch('[0-9a-f]{64}', digest):
                    raise ValueError('Exact SHA256 input binding required')
                path = confined(base, name)
                a = path.stat()
                total += a.st_size
                if total > MAX_BOUND_BYTES:
                    raise ValueError('Assessment byte bound exceeded')
                h = hashlib.sha256()
                with path.open('rb') as stream:
                    for chunk in iter(lambda: stream.read(1024*1024), b''):
                        h.update(chunk)
                b = path.stat()
                matched &= h.hexdigest() == digest and (a.st_ino,a.st_size,a.st_mtime_ns,a.st_ctime_ns) == (b.st_ino,b.st_size,b.st_mtime_ns,b.st_ctime_ns)
        except (OSError, ValueError, TypeError) as exc:
            matched = False
            error = str(exc)
    # These are attributed report claims. Even a bound passing execution review
    # does not imply scientific recommendation, physical execution or safety.
    flags = {k: v for k, v in data.items() if type(v) is bool and
             (k.endswith('_qualified') or k.endswith('_passed') or k.endswith('_completed') or k.endswith('_established'))}
    return dict(status=data.get('status', 'unreported'), checks_passed=checks_passed, input_map_basis=basis,
                check_count=len(checks), raw_inputs_match=matched, flags=flags,
                binding_error=error, reported_error=data.get('error'), source=pointer(record),
                scope='Attributed assessment flags. Input matching is checked here when declared; no generic scientific-success or safety inference.')


def decisions(record, kind):
    if record is None:
        return []
    rows = []
    for item in record['data'].get('decisions', []):
        index = item['index']
        if kind == 'cfps':
            action, rationale = item.get('action'), item.get('rationale')
            response = item.get('response')
        else:
            action, rationale = item.get('selected'), item.get('explanation')
            response = item.get('public_result')
        rows.append(dict(index=index, status=item.get('status'), action=deepcopy(action),
                         released_explanation=rationale, response=deepcopy(response),
                         source=pointer(record, json_pointer=f'/decisions/{index}'),
                         explanation_scope='Actual released model output, not private internal reasoning. Missing output remains missing.'))
    return rows


def cfps_evidence(agent):
    if agent is None:
        return dict(acquired=[], budget=None, final=None, source=None)
    data = agent['data']
    # During an in-flight decision its exact released input remains available;
    # after a completed choice the response can carry newly released observations.
    items = data.get('decisions', [])
    public = data.get('final_observation') or (items[-1].get('observation') if items else None)
    acquired = []
    if public:
        for context, group in public['acquired_target_observations'].items():
            for recipe, row in group['recipes'].items():
                acquired.append(dict(context=context, recipe_id=recipe,
                    reported_wells=sum(r.get('quality')=='reported'for r in row['readings']),
                    rejected_or_unreported_wells=sum(r.get('quality')!='reported'for r in row['readings']),
                    controls_acquired=group['controls'] is not None, source_csv_line=row['source_csv_line'],
                    source_sha256=row['source_sha256']))
    # Count only completed acquisition responses, including the just-completed
    # choice before the next public-observation projection has been written.
    spent = sum(d.get('response', {}).get('new_acquisitions', 0) for d in items)
    return dict(acquired=acquired, budget=None if public is None else dict(public['budget'], spent_from_completed_responses=spent),
                final=data.get('final'), source=pointer(agent),
                observation_scope='The latest saved released observation; its table may lag the just-completed response until the next decision. Responses remain in the decision ledger.',
                new_empirical_experiments=0, fresh_simulated_preparations=0)


def materials_evidence(agent):
    if agent is None:
        return dict(trials=[], budget=None, final=None, source=None)
    data = agent['data']
    trials = []
    for trial in data.get('trials', []):
        public = trial.get('public') or {}
        trials.append(dict(index=trial['index'], candidate=trial['candidate'], status=trial['status'],
                           measurement=deepcopy(public.get('measurement')), public_status=public.get('public_status')))
    return dict(trials=trials, budget=dict(total=data['experiment_budget'], committed=len(trials), remaining=data['experiment_budget']-len(trials)),
                final=data.get('final'), source=pointer(agent),
                controller=data.get('physical_controller'),
                scope='The model selects scientific trials. This provider uses a reference physical controller; its diagnostics are not credited as model-selected recovery.')


def native_measurements(record):
    if record is None:
        return []
    rows=[]
    for world_index,world in enumerate(record['data'].get('worlds',[])):
        for index,event in enumerate(world.get('events',[])):
            if event.get('outcome') in ('mass','support_observation','support_withdrawal_completed','spatial_result_refused'):
                rows.append(dict(world=world['id'],event=deepcopy(event),
                    source=pointer(record,json_pointer=f'/worlds/{world_index}/events/{index}')))
    return rows


def state(root, application, catalog=None):
    catalog = catalog or load_catalog(root)
    spec = next((s for s in catalog['data']['applications'] if s['id'] == application), None)
    if spec is None:
        raise ValueError('Known application required')
    records = {k: snapshot(root, name) for k, name in spec['reports'].items()}
    agent = records.get('agent')
    primary = records.get('campaign')
    observed = [r for r in records.values() if r is not None]
    return dict(schema_version='application-evidence-1', application=deepcopy(spec),
        catalog_source=pointer(catalog), sampled_at_s=time.time(),
        reported_status=primary['data'].get('status') if primary else 'not_implemented',
        agent_reported_status=agent['data'].get('status') if agent else None,
        process_liveness_inferred=False, reported_status_scope='Recorded status only. File polling is not an OS process heartbeat.',
        reports=[dict(**pointer(r),age_s=max(0,time.time()-r['mtime_s'])) for r in observed],
        unavailable_reports=[name for key,name in spec['reports'].items() if records[key] is None],
        decisions=decisions(agent,spec['kind']),
        evidence=cfps_evidence(agent) if spec['kind']=='cfps' else materials_evidence(agent) if spec['kind']=='materials' else None,
        assessment=bind_assessment(root,records.get('review'),spec.get('assessment_bases',{}).get('review')),
        native_assessment=bind_assessment(root,records.get('native_review'),spec.get('assessment_bases',{}).get('native_review')) if 'native_review' in records else None,
        native_reference_observations=native_measurements(records.get('native_execution')),
        independent_assessment=bind_assessment(root,records.get('independent_review'),spec.get('assessment_bases',{}).get('independent_review')) if 'independent_review' in records else None,
        monitored_safety=dict(status='not_scored_by_this_view',scope='No general laboratory safety claim. Open the task-specific contact/custody evidence.'),
        scope=__doc__)


def handler_for(root, catalog, assets):
    allowed = {name for s in catalog['data']['applications'] for name in s['reports'].values()} | {CONFIG}
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *_):
            pass

        def send(self, code, body, mime='application/json; charset=utf-8'):
            raw = body if isinstance(body,bytes) else json.dumps(body,allow_nan=False).encode()
            self.send_response(code)
            for key,val in [('Content-Type',mime),('Content-Length',str(len(raw))),('Cache-Control','no-store'),
                            ('X-Content-Type-Options','nosniff'),('Referrer-Policy','no-referrer')]:
                self.send_header(key,val)
            self.end_headers()
            self.wfile.write(raw)

        def do_GET(self):
            if self.headers.get('Host') != f'127.0.0.1:{self.server.server_port}':
                return self.send(403,dict(error='Loopback Host required'))
            try:
                url=urlparse(self.path)
                query=parse_qs(url.query,keep_blank_values=True)
                if any(len(v)!=1 for v in query.values()):
                    raise ValueError('Single query values required')
                if url.path in assets and not query:
                    raw,mime=assets[url.path]
                    return self.send(200,raw,mime)
                if url.path=='/health' and not query:
                    return self.send(200,dict(read_only=True,physics_started=False,inference_started=False,
                        catalog_sha256=catalog['sha256'],scope=__doc__))
                if url.path=='/api/catalog' and not query:
                    return self.send(200,dict(applications=catalog['data']['applications'],source=pointer(catalog)))
                if url.path=='/api/state' and set(query)=={'application'}:
                    return self.send(200,state(root,query['application'][0],catalog))
                if url.path=='/evidence' and set(query)=={'path','sha256'}:
                    name=query['path'][0]
                    if name not in allowed:
                        raise ValueError('Only catalog-bound report artifacts may be read')
                    record=snapshot(root,name,False)
                    if record['sha256']!=query['sha256'][0]:
                        raise ValueError('Evidence changed since displayed snapshot; refresh')
                    return self.send(200,record['raw'])
                raise ValueError('Known read-only route required')
            except (OSError,ValueError,KeyError,TypeError) as exc:
                return self.send(409,dict(error=str(exc)))

        def write_rejected(self):
            self.send(405,dict(error='Read-only operator evidence view; no commands or jobs are launched'))
        do_POST=do_PUT=do_PATCH=do_DELETE=write_rejected
    return Handler

"""Human-only recorded replay with explicit postterminal audit and comparison-refusal provenance."""
from io import BytesIO
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit
import hashlib
import json
import numpy as np

ASSETS = {'/': ('viewer/contact-cycle-v3.html', 'text/html; charset=utf-8'),
    '/contact-cycle-v2.js': ('viewer/contact-cycle-v2.js', 'text/javascript'),
    '/contact-cycle-v1.css': ('viewer/spatial.css', 'text/css'),
    '/spatial-three.js': ('viewer/vendor/three-r128.min.js', 'text/javascript')}
PROFILES = ((64, 96), (64, 192), (128, 96), (128, 192))


def encoded(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False).encode()


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


class RecordedCycles:
    def __init__(self, root, catalog):
        self.root = Path(root).resolve()
        self.inputs = {}
        self.payloads = {}
        catalog = self.json(catalog)
        if catalog.get('schema_version') != 'contact-cycle-observer-catalog-1':
            raise ValueError('Explicit recorded-cycle catalog required')
        campaign = self.path(catalog['campaign'])
        qualification = self.json(catalog['assessment'], catalog['assessment_sha256'])
        if type(qualification.get('status')) is not str:
            raise ValueError('Actual independent assessment status required')
        aggregate = self.json(campaign / 'qualification.json', catalog['campaign_sha256'])
        qualified = qualification.get('bounded_cpu_short_cycle_numerical_qualified')
        if (qualification.get('schema_version') not in {
                    'native-contact-short-cycle-independent-audit-2',
                    'native-contact-short-cycle-independent-audit-3',
                    'native-contact-short-cycle-independent-audit-4',
                    'native-contact-short-cycle-independent-audit-5'}
                or qualification.get('input_sha256', {}).get(str((campaign/'qualification.json').relative_to(self.root))) != catalog['campaign_sha256']
                or type(qualified) is not bool
                or qualification['status'] != ('qualified_bounded_cpu_short_cycle' if qualified else 'not_qualified')
                or qualification.get('force_acquisition_qualified') is not qualified):
            raise ValueError('Independent assessment must bind this exact aggregate and its explicit qualification flags')
        if (aggregate.get('status') != 'completed_diagnostic_unqualified'
                or aggregate.get('diagnostic_capture_complete') is not True
                or aggregate.get('actual_solver_step_calls') != 2160
                or aggregate.get('solver_step_invocations_issued') != 2160):
            raise ValueError('Complete exact2160-step capture required, without inherited qualification')
        provenance = self.audit_provenance(qualification, campaign, catalog['campaign_sha256'])
        self.catalog = dict(schema_version='recorded-contact-cycles-1',
            title='Inside the recorded material', campaign=str(campaign.relative_to(self.root)),
            assessment=dict(path=catalog['assessment'], sha256=catalog['assessment_sha256'],
                status=qualification['status'], bounded_cpu_numerical_qualified=qualified,
                error=qualification.get('error'), **provenance),
            scope='Human inspection of actual CPU arrays and producer-attributed scalar summaries. Synthetic accelerated zero-gravity cycle; no GPU, empirical, full-room or agent-success claim.', cases=[])
        for substeps, iterations in PROFILES:
            label = f'substeps-{substeps}-iterations-{iterations}'
            body = self.case(campaign / label, aggregate['case_qualification_sha256'][label])
            raw = encoded(body)
            self.payloads[label] = raw
            self.catalog['cases'].append(dict(id=label, label=f'{substeps} substeps · {iterations} iterations',
                sha256=digest(raw), actual_mass_g=body['actual_mass_g'], declared_mass_g=8.0,
                recorded_steps=body['recorded_steps'], displayed_snapshots=len(body['frames'])))
        self.catalog['input_sha256'] = dict(self.inputs)
        self.catalog_bytes = encoded(self.catalog)

    def audit_provenance(self, qualification, campaign, campaign_sha256):
        if qualification['schema_version'] not in {
                'native-contact-short-cycle-independent-audit-4',
                'native-contact-short-cycle-independent-audit-5'}:
            return dict(posthoc_operational_audit=False,
                operational_audit_scope='Original retained assessment; no postterminal operational closure is asserted.')
        required = ('posthoc_operational_audit', 'original_refusal_preserved',
            'numerical_method_and_limits_unchanged')
        if (not all(qualification.get(name) is True for name in required)
                or qualification.get('original_assessment_status') != 'not_qualified'
                or not isinstance(qualification.get('operational_audit_scope'), str)
                or not qualification['operational_audit_scope'].strip()):
            raise ValueError('Explicit postterminal audit scope and preserved original refusal required')
        original = self.json(qualification['original_assessment_path'],
            qualification['original_assessment_sha256'])
        if (original.get('schema_version') != 'native-contact-short-cycle-independent-audit-3'
                or original.get('status') != 'not_qualified'
                or original.get('force_acquisition_qualified') is not False
                or original.get('bounded_cpu_short_cycle_numerical_qualified') is not False
                or original.get('input_sha256', {}).get(str((campaign/'qualification.json').relative_to(self.root))) != campaign_sha256):
            raise ValueError('The original failed assessment must bind the same exact campaign')
        provenance = {name: qualification[name] for name in (*required, 'original_assessment_path',
            'original_assessment_sha256', 'original_assessment_status', 'operational_audit_scope')}
        if qualification['schema_version'] == 'native-contact-short-cycle-independent-audit-5':
            if (qualification.get('prior_operational_refusal_preserved') is not True
                    or qualification.get('prior_operational_assessment_status') != 'not_qualified'):
                raise ValueError('The prior operational comparison refusal must remain explicit')
            prior = self.json(qualification['prior_operational_assessment_path'],
                qualification['prior_operational_assessment_sha256'])
            if (prior.get('schema_version') != 'native-contact-short-cycle-independent-audit-4'
                    or prior.get('status') != 'not_qualified'
                    or prior.get('force_acquisition_qualified') is not False
                    or prior.get('bounded_cpu_short_cycle_numerical_qualified') is not False
                    or prior.get('original_assessment_path') != qualification['original_assessment_path']
                    or prior.get('original_assessment_sha256') != qualification['original_assessment_sha256']
                    or prior.get('input_sha256', {}).get(str((campaign/'qualification.json').relative_to(self.root))) != campaign_sha256):
                raise ValueError('Prior operational refusal must bind this exact original assessment and campaign')
            for name in ('prior_operational_assessment_path', 'prior_operational_assessment_sha256',
                         'prior_operational_assessment_status', 'prior_operational_refusal_preserved'):
                provenance[name] = qualification[name]
            provenance['operational_audit_scope'] += (' Prior operational assessment remains not_qualified: '
                +qualification['prior_operational_assessment_path']+' · SHA256 '
                +qualification['prior_operational_assessment_sha256'])
        return provenance

    def path(self, name):
        candidate = Path(name)
        if not candidate.is_absolute():
            candidate = self.root / candidate
        candidate = candidate.resolve()
        if not candidate.is_relative_to(self.root / 'reports'):
            raise ValueError('Evidence must stay in this checkout reports directory')
        return candidate

    def raw(self, name, expected=None):
        path = self.path(name)
        data = path.read_bytes()
        if len(data) > 50_000_000:
            raise ValueError('Oversize recorded input')
        actual = digest(data)
        if expected is not None and actual != expected:
            raise ValueError('Recorded input digest mismatch')
        key = str(path.relative_to(self.root))
        if key in self.inputs and self.inputs[key] != actual:
            raise ValueError('Input changed during projection')
        self.inputs[key] = actual
        return data

    def json(self, name, expected=None):
        return json.loads(self.raw(name, expected))

    def arrays(self, name, expected):
        with np.load(BytesIO(self.raw(name, expected)), allow_pickle=False) as values:
            return {key: values[key] for key in values.files}

    def guard(self):
        for name, expected in self.inputs.items():
            if digest(self.path(name).read_bytes()) != expected:
                raise ValueError('Admitted recorded evidence changed')

    def case(self, folder, expected):
        q = self.json(folder / 'qualification.json', expected)
        cfg = q['profile']; count = cfg['steps']
        if (q['status'] != 'completed_diagnostic_unqualified'
                or cfg['label'] != folder.name or (cfg['substeps'], cfg['solver_iterations']) not in PROFILES
                or cfg['label'] != f"substeps-{cfg['substeps']}-iterations-{cfg['solver_iterations']}"
                or count != 90 * cfg['substeps'] // 16
                or abs(cfg['dt_s'] - 1 / (60 * cfg['substeps'])) > 1e-15
                or q['actual_Warp_device'] != 'cpu' or q['visible_CUDA_devices'] != []
                or q['actual_solver_step_calls'] != count or q['solver_step_invocations_issued'] != count
                or len(q['steps']) != count or count not in (360, 720)):
            raise ValueError('Only completed actual CPU captures supported')
        model = self.arrays(folder / q['actual_model_artifact']['path'], q['actual_model_artifact']['sha256'])
        rest = model['rest_positions_m']; tets = model['tetrahedra']
        if (rest.shape != (216, 3) or tets.shape != (625, 4)
                or not np.isfinite(rest).all() or tets.dtype.kind not in 'iu'
                or np.any(tets < 0) or np.any(tets >= len(rest))):
            raise ValueError('Exact recorded216-node625-tet geometry required')
        faces = {}
        for a, b, c, d in tets.tolist():
            for f in ((a,b,c),(a,d,b),(a,c,d),(b,d,c)):
                key = tuple(sorted(f)); faces[key] = faces.get(key, 0) + 1
        if any(n not in (1,2) for n in faces.values()):
            raise ValueError('Nonmanifold recorded mesh')
        surface = [list(f) for f, n in faces.items() if n == 1]
        if len(surface) != 300:
            raise ValueError('Exact recorded300-face boundary required')
        selected = set(np.linspace(0, count - 1, 97, dtype=int).tolist())
        frames, curve = [], []
        for index, row in enumerate(q['steps']):
            if (row['step'] != index or row['issued_calls'] != index + 1 or row['returned_calls'] != index + 1
                    or abs(row['drive_time_s'] - index * cfg['dt_s']) > 1e-12
                    or abs(row['acquisition_time_s'] - (index + 1) * cfg['dt_s']) > 1e-12):
                raise ValueError('Raw step clock or call count differs')
            raw = self.raw(folder / row['path'], row['sha256'])
            force = row['public_wrench'][1][2]
            curve.append(dict(step=index, time_s=row['acquisition_time_s'], phase=row['phase'],
                force_N=force, energy_J=row['elastic_J'], work_J=row['work_trapezoid_J']))
            if index not in selected:
                continue
            with np.load(BytesIO(raw), allow_pickle=False) as values:
                points = values['output_q_m']; body = values['output_body_q']
                if points.shape != (216,3) or body.shape != (2,7) or not np.isfinite(points).all() or not np.isfinite(body).all():
                    raise ValueError('Invalid recorded pose arrays')
                if not np.allclose(body[:,3:], [[0,0,0,1],[0,0,0,1]], rtol=0, atol=1e-7):
                    raise ValueError('Replay only supports actual identity-rotation platens')
                if not np.array_equal(values['public_wrench'], np.asarray(row['public_wrench'], dtype=values['public_wrench'].dtype)):
                    raise ValueError('Captured scalar wrench differs from actual raw wrench')
                frames.append(dict(**curve[-1], positions_m=points.tolist(), body_positions_m=body[:,:3].tolist(),
                    upper_position_m=float(body[1,2]), raw_path=str((folder/row['path']).relative_to(self.root)),
                    raw_sha256=row['sha256'], minimum_J=row['minimum_J']))
        return dict(schema_version='recorded-contact-cycle-1', frames=frames, curve=curve,
            surface_triangles=surface, rest_positions_m=rest.tolist(),
            platen_size_m=(2*model['shape_scale'][0,:3]).tolist(),
            actual_mass_g=float(model['particle_mass'].astype(float).sum()*1000), declared_mass_g=8.0,
            recorded_steps=count, dt_s=cfg['dt_s'], scalar_attribution='Captured producer summaries; no independent numerical qualification inferred.',
            original_case_sha256=expected, original_case_path=str((folder/'qualification.json').relative_to(self.root)))


def server(root, port, cycles, source_guard=lambda:None):
    root = Path(root).resolve()
    class Handler(BaseHTTPRequestHandler):
        def reply(self, code, data=b'{}', mime='application/json'):
            self.send_response(code); self.send_header('Content-Type', mime)
            self.send_header('Content-Length', str(len(data))); self.send_header('Cache-Control','no-store')
            self.send_header('X-Content-Type-Options','nosniff'); self.end_headers(); self.wfile.write(data)
        def do_GET(self):
            if self.headers.get('Host') not in {f'127.0.0.1:{self.server.server_port}',f'localhost:{self.server.server_port}'}:
                return self.reply(403)
            u = urlsplit(self.path)
            try:
                source_guard(); cycles.guard()
                if u.path in ASSETS and not u.query:
                    name,mime=ASSETS[u.path]; p=(root/name).resolve()
                    if not p.is_relative_to(root/'viewer'):raise ValueError('Asset escape')
                    return self.reply(200,p.read_bytes(),mime)
                if u.path=='/api/cycles' and not u.query:
                    return self.reply(200,cycles.catalog_bytes)
                if u.path=='/api/case':
                    q=parse_qs(u.query,keep_blank_values=True)
                    if set(q)!={'id'} or len(q['id'])!=1:return self.reply(400)
                    if q['id'][0] not in cycles.payloads:return self.reply(404)
                    return self.reply(200,cycles.payloads[q['id'][0]])
                return self.reply(404)
            except (OSError,ValueError,KeyError,TypeError):
                return self.reply(503,b'{"status":"recorded_evidence_unavailable"}')
        def do_POST(self):self.reply(405)
        def log_message(self,*args):pass
    return ThreadingHTTPServer(('127.0.0.1',port),Handler)

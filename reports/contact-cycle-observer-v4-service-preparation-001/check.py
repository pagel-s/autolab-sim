"""Actual148 HTTP/raw-array/host proof; do not execute before separate root GO."""
from datetime import datetime, timezone
from io import BytesIO
import json
from pathlib import Path
import urllib.error
import urllib.parse
import urllib.request
from common import ROOT, PLAN, PATHS, path, read, sha, require, validate_gates, observe, service_commands


def main():
    validate_gates()  # Refuse before HTTP/output creation if any actual gate absent.
    import numpy as np  # Existing CPU bootstrap, not new diffraction/SDK runtime.
    output = path(PATHS['http_output'])
    output.mkdir(parents=True, exist_ok=False)
    checks, inputs = [], {}

    def check(name, value):
        checks.append(dict(name=name, passed=bool(value)))
        require(value, name)

    def pin(name, expected=None):
        raw = path(name).read_bytes()
        digest = sha(raw)
        require(expected is None or expected == digest, 'Raw input digest changed: ' + name)
        require(name not in inputs or inputs[name] == digest, 'Input epoch changed: ' + name)
        inputs[name] = digest
        return raw

    def get(route, host=None, method='GET'):
        request = urllib.request.Request('http://127.0.0.1:' + str(PLAN['port']) + route,
            headers={} if host is None else {'Host': host}, method=method)
        try:
            with urllib.request.urlopen(request, timeout=20) as response:
                return response.status, response.read()
        except urllib.error.HTTPError as response:
            return response.code, response.read()

    error = None
    try:
        owner = path(PATHS['owner'])
        launch = read(str((owner / 'launch.json').relative_to(ROOT)))
        prior = read(str((owner / 'preterminal-live-generations.json').relative_to(ROOT)))
        life = read(str((owner / 'command/owner.json').relative_to(ROOT)))
        child, outer = service_commands()
        require(len(launch['jobs']) == 1, 'Exactly one actual service supervisor required')
        job = launch['jobs'][0]
        supervisor = observe(job['pid'], outer)
        actual = observe(life['owned_pid'], child, parent=job['pid'])
        check('genuine_exact148_generations_argv_cwd_parent',
              supervisor['start_ticks'] == job['start_ticks'] == prior['supervisor']['start_ticks']
              and actual['start_ticks'] == life['owned_start_ticks'] == prior['child']['start_ticks']
              and life['command'] == child and life['coordinator_pid'] == job['pid']
              and life['status'] == 'running')
        (output / 'actual-live-generations.json').write_text(json.dumps(dict(
            supervisor=supervisor, child=actual, owner=life), indent=2) + '\n')
        maps = (Path('/proc') / str(actual['pid']) / 'maps').read_text()
        (output / 'service-maps.txt').write_text(maps)
        check('actual_GCC_and_CPU_numpy_mappings', str(path(PLAN['runtime'])) in maps
              and str(path(PLAN['package_root']) / 'numpy') + '/' in maps)
        service_name = PATHS['service'] + '/service.json'
        service = json.loads(pin(service_name))
        check('bound_readonly_exactrenderer_service003', service['status'] == 'bound'
              and service['port'] == PLAN['port'] and service['read_only'] is True
              and service['model_calls'] == service['SDK_steps'] == 0
              and service['renderer'] == 'preserved-refusal-provenance-recorded-contact-cycles-4')
        for name, expected in service['source_sha256'].items():
            check('current_and_frozen_source_' + name,
                  sha(pin(name, expected)) == sha(pin(PATHS['service'] + '/sources/' + name)) == expected)
        code, raw = get('/api/cycles')
        (output / 'actual-catalog.json').write_bytes(raw)
        check('actual_catalog_HTTP200_and_exact_projection',
              code == 200 and sha(raw) == service['catalog_projection_sha256'])
        catalog = json.loads(raw)
        v5 = read(PATHS['assessment'])
        disclosure = catalog['assessment']
        check('actual_V5_success_with_posthoc_Q3_Q4_disclosures',
              catalog['campaign'] == PATHS['campaign']
              and disclosure['path'] == PATHS['assessment']
              and disclosure['sha256'] == sha(pin(PATHS['assessment']))
              and disclosure['status'] == 'qualified_bounded_cpu_short_cycle'
              and disclosure['bounded_cpu_numerical_qualified'] is True
              and all(disclosure[k] is True for k in
                      ('posthoc_operational_audit', 'original_refusal_preserved',
                       'prior_operational_refusal_preserved', 'numerical_method_and_limits_unchanged'))
              and disclosure['original_assessment_path'] == PATHS['original_assessment']
              and disclosure['original_assessment_status'] == 'not_qualified'
              and disclosure['prior_operational_assessment_path'] == PATHS['prior_operational_assessment']
              and disclosure['prior_operational_assessment_status'] == 'not_qualified'
              and disclosure['prior_operational_assessment_sha256']
              in disclosure['operational_audit_scope'])
        expected_ids = [f'substeps-{s}-iterations-{i}' for s, i in
                        ((64, 96), (64, 192), (128, 96), (128, 192))]
        check('all4profiles_and2160steps', [c['id'] for c in catalog['cases']] == expected_ids
              and sum(c['recorded_steps'] for c in catalog['cases']) == 2160)
        check('explicit_CPU_synthetic_not_empirical_or_agent_scope',
              'CPU' in catalog['scope'] and 'Synthetic' in catalog['scope']
              and 'no GPU, empirical, full-room or agent-success claim' in catalog['scope'])
        for name, expected in catalog['input_sha256'].items():
            pin(name, expected)
        check('actual_service_and_public_input_epoch_identical',
              service['evidence_input_sha256'] == catalog['input_sha256'])
        total_curves = total_frames = 0
        for item in catalog['cases']:
            label = item['id']
            code, raw = get('/api/case?id=' + urllib.parse.quote(label, safe=''))
            (output / (label + '.json')).write_bytes(raw)
            check(label + '_HTTP200_exact_projection', code == 200 and sha(raw) == item['sha256'])
            case = json.loads(raw)
            q = json.loads(pin(case['original_case_path'], case['original_case_sha256']))
            cfg = q['profile']
            with np.load(BytesIO(pin(PATHS['campaign'] + '/' + label + '/'
                                     + q['actual_model_artifact']['path'],
                                     q['actual_model_artifact']['sha256'])), allow_pickle=False) as arrays:
                rest = arrays['rest_positions_m'].copy()
                mass = float(arrays['particle_mass'].astype(float).sum() * 1000)
            check(label + '_actual8g_float64_mass_from_raw_model',
                  abs(mass - 8.) / 8. < 1e-5 and case['actual_mass_g'] == mass
                  and item['actual_mass_g'] == mass and case['declared_mass_g'] == 8.)
            check(label + '_97exact_frames_and_all_steps', len(case['frames']) == 97
                  and len(case['curve']) == cfg['steps'] == item['recorded_steps']
                  and item['displayed_snapshots'] == 97
                  and case['rest_positions_m'] == rest.tolist()
                  and 'Captured producer summaries' in case['scalar_attribution'])
            selected = np.linspace(0, cfg['steps'] - 1, 97, dtype=int).tolist()
            check(label + '_exact_recorded_snapshot_selection_no_interpolation',
                  [f['step'] for f in case['frames']] == selected)
            for index, (curve, row) in enumerate(zip(case['curve'], q['steps'], strict=True)):
                check(label + '_clock_and_attributed_scalar_' + str(index),
                      curve['step'] == row['step'] == index
                      and curve['time_s'] == row['acquisition_time_s']
                      and abs(curve['time_s'] - (index + 1) * cfg['dt_s']) < 1e-12
                      and curve['phase'] == row['phase']
                      and curve['force_N'] == row['public_wrench'][1][2]
                      and curve['energy_J'] == row['elastic_J']
                      and curve['work_J'] == row['work_trapezoid_J'])
            for frame in case['frames']:
                with np.load(BytesIO(pin(frame['raw_path'], frame['raw_sha256'])), allow_pickle=False) as arrays:
                    check(label + '_actual_raw_node_platen_force_' + str(frame['step']),
                          frame['positions_m'] == arrays['output_q_m'].tolist()
                          and frame['body_positions_m'] == arrays['output_body_q'][:, :3].tolist()
                          and frame['force_N'] == float(arrays['public_wrench'][1][2])
                          and frame['time_s'] == case['curve'][frame['step']]['time_s'])
            total_curves += len(case['curve'])
            total_frames += len(case['frames'])
        check('all2160rows_and388meshframes_compared', total_curves == 2160 and total_frames == 388)
        assets = {'/': 'viewer/contact-cycle-v3.html', '/contact-cycle-v2.js': 'viewer/contact-cycle-v2.js',
                  '/contact-cycle-v1.css': 'viewer/spatial.css',
                  '/spatial-three.js': 'viewer/vendor/three-r128.min.js'}
        for route, source in assets.items():
            code, raw = get(route)
            check('exact_static_asset_' + route, code == 200 and sha(raw) == sha(pin(source)))
            if route == '/':
                check('prominent_runtime_and_posthoc_scope', b'Long-lived whole-suite stability remains unresolved' in raw
                      and b'postterminal' in raw.lower())
        for route, expected in (('/api/case?id=unknown', 404), ('/api/case?id=x&id=y', 400),
                                ('/api/cycles?x=y', 404), ('/reports/private.json', 404),
                                ('/api/case?id=../../private', 404)):
            check('denied_route_' + route, get(route)[0] == expected)
        check('nonlocalHost_refused', get('/api/cycles', host='external.invalid')[0] == 403)
        check('POST_control_refused', get('/api/cycles', method='POST')[0] == 405)
        validate_gates()
        for name, digest in inputs.items():
            require(sha(path(name).read_bytes()) == digest, 'HTTP evaluation input changed: ' + name)
        observe(actual['pid'], child, parent=supervisor['pid'])
        observe(supervisor['pid'], outer)
        check('all_inputs_sources_gates_generations_still_current', True)
    except BaseException as exc:
        error = repr(exc)
    result = dict(status='passed_actual_recorded_CPU_HTTP' if error is None else 'failed',
                  checked_utc=datetime.now(timezone.utc).isoformat(), checks=checks,
                  check_count=len(checks), error=error, input_sha256=inputs,
                  numerical_gate_inherited_only_from_exact_V5=error is None,
                  empirical_qualification=False, GPU_qualification=False,
                  full_room_qualification=False, agent_success_qualification=False,
                  independent_numerical_recalculation_by_checker=False,
                  SDK_steps=0, model_calls=0,
                  scope='Actual HTTP and exact retained snapshot/clock/producer-scalar/raw-mass/source/lifetime validation. '
                        'Not a new force solver or scientific/empirical qualification.')
    (output / 'assessment.json').write_text(json.dumps(result, indent=2, allow_nan=False) + '\n')
    print(json.dumps(dict(status=result['status'], checks=len(checks), error=error)))
    return 0 if error is None else 1


if __name__ == '__main__':
    raise SystemExit(main())

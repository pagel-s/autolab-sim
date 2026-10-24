"""Independently inspect an actual stdlib-only portable replay service and sources."""
import argparse
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import sys
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from labenv.owned_command import watch_parent
from labenv.portable_replay import digest, encoded, recorded_state, verify_bundle
from labenv import program_observer as observer


def main():
    watch_parent()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--bundle', required=True, type=Path)
    parser.add_argument('--owner', required=True, type=Path)
    parser.add_argument('--output', required=True, type=Path)
    parser.add_argument('--url', default='http://127.0.0.1:8802')
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=False)
    checks = []
    result = dict(status='failed', recorded_only=True, scope=__doc__, checks=checks,
                  physical_qualification=False, empirical_validation=False, causal_improvement_claim=False)
    def check(name, passed, **detail):
        checks.append(dict(name=name, passed=bool(passed), **detail))
        if not passed:
            raise ValueError('Portable replay check failed: ' + name)
    def request(path, method='GET'):
        try:
            with urlopen(Request(args.url + path, method=method), timeout=30) as response:
                return response.status, response.read(), response.headers.get('Content-Type')
        except HTTPError as exc:
            return exc.code, exc.read(), exc.headers.get('Content-Type')
    try:
        manifest = verify_bundle(args.bundle)
        pin = (args.bundle / 'MANIFEST.sha256').read_text().strip()
        check('manifest_and_every_bundle_file_verified', True, manifest_sha256=pin, files=len(manifest['files']))
        owner = json.loads((args.owner / 'command/owner.json').read_text())
        launch = json.loads((args.owner / 'launch.json').read_text())['jobs'][0]
        supervisor = observer.process(launch['pid'], launch['start_ticks'], launch['command'])
        native = observer.process(owner['owned_pid'], owner['owned_start_ticks'], owner['command'])
        check('actual_replay_owner_and_child_verified', supervisor['verified'] and native['verified'] and native['parent_pid'] == supervisor['pid'])
        check('actual_system_python_without_site_packages', owner['command'][0] == '/usr/bin/python3' and '-S' in owner['command'])
        maps = Path(f"/proc/{owner['owned_pid']}/maps").read_text()
        forbidden = ('libcuda', 'libtorch', 'libcarb', '/omni/', 'libusd', '/warp/')
        check('no_native_simulator_or_gpu_libraries_mapped', not any(word in maps.lower() for word in forbidden))
        (args.output / 'runtime-maps.txt').write_text(maps)
        for route, name in manifest['routes'].items():
            status, raw, mime = request(route)
            meta = manifest['files'][name]
            check('route:' + route, status == 200 and digest(raw) == meta['sha256'] and len(raw) == meta['bytes'] and mime == meta['mime'])
        for alias, name in manifest['aliases'].items():
            meta = manifest['files'][name]
            status, raw, _ = request('/evidence?' + urlencode(dict(path=alias, sha256=meta['sha256'])))
            check('source_alias:' + alias, status == 200 and digest(raw) == meta['sha256'] and digest((ROOT / alias).read_bytes()) == meta['sha256'])
        health = json.loads(request('/health')[1])
        check('explicit_recorded_only_service_state', health['recorded_only'] is True and all(health[key] is False for key in ('live_ownership_verified', 'native_worker_verified', 'model_service_verified', 'gpu_physics_started')))
        check('exact_manifest_http_bytes', request('/manifest.json')[1] == (args.bundle / 'manifest.json').read_bytes())
        for method in ('POST', 'PUT', 'PATCH', 'DELETE'):
            check('readonly_method:' + method, request('/api/action', method)[0] == 405)
        for route in ('/evidence?path=../../etc/passwd', '/%2e%2e/manifest.json', '/api/state?run=unknown&world=0', '/api/catalog?run=a&run=b'):
            check('reject_unknown_or_traversal:' + route, request(route)[0] in (404, 409))
        alias = next(iter(manifest['aliases']))
        check('reject_wrong_evidence_digest', request('/evidence?' + urlencode(dict(path=alias, sha256='0' * 64)))[0] == 409)
        # Recompute the source views independently, rather than accepting only
        # the exporter's claimed route checksums. Only presentation/liveness
        # metadata is transformed; exact scientific and physical values match.
        def unclocks(value):
            value = deepcopy(value)
            value.pop('observed_unix_s', None)
            for key in ('pose', 'native_image'):
                if value.get(key):
                    value[key].pop('age_s', None)
            return value
        for case in manifest['cases']:
            run = case['id']
            for world in range(4):
                source = observer.state(ROOT, run, 'execution', world)
                query = dict(run=run, phase='execution', world=str(world))
                state = json.loads(request('/api/state?' + urlencode(query))[1])
                expected = recorded_state(source, manifest['created_utc'])
                check(f'source_state:{run}:{world}', unclocks(state) == unclocks(expected))
                for route, getter in (('scene', lambda: observer.scene(ROOT, run, world)),
                                      ('robot', lambda: observer.robot_geometry(ROOT, run, 'execution', world)),
                                      ('trajectory', lambda: observer.trajectory(ROOT, run, 'execution', world))):
                    actual = request('/api/' + route + '?' + urlencode(query))[1]
                    check(f'exact_source_{route}:{run}:{world}', actual == encoded(getter()))
                for job in source['jobs']:
                    job_query = {**query, 'job': job['id']}
                    actual = request('/api/instrument?' + urlencode(job_query))[1]
                    expected = observer.instrument(ROOT, run, 'execution', world, job['id'])
                    check(f'exact_native_material_snapshots:{run}:{world}:{job["id"]}', actual == encoded(expected), frames=len(expected['frames']))
        check('separate_reference_valid4_and_model_valid2_invalid2_preserved',
              [(case['valid'], case['invalid'], case['unscored']) for case in manifest['cases']] == [(4, 0, 0), (2, 2, 0)])
        if supplement := manifest.get('scientific_consequence'):
            from labenv.scientific_consequences import project_run
            projection = json.loads((ROOT / supplement['projection_source']).read_text())
            check('scientific_explanation_is_evaluator_only', supplement['evaluator_only'] is True and supplement['never_agent_input'] is True)
            for case in manifest['cases']:
                run = case['id']
                raw = request('/api/scientific-consequence?' + urlencode(dict(run=run)))[1]
                check('exact_projection:' + run, raw == encoded(projection['runs'][run]))
                check('independently_reconstructed_scientific_arithmetic:' + run, raw == encoded(project_run(ROOT, run)))
            html = request('/')[1].decode()
            js = request('/programs.js')[1].decode()
            check('portable_scientific_panel_is_connected', 'id="scientificConsequences"' in html
                  and '/portable-scientific-consequences.js' in html and "new CustomEvent('autolab-replay-selection'" in js)
        check('final_manifest_and_all_files_unchanged', verify_bundle(args.bundle) == manifest)
        result.update(status='passed', manifest_sha256=pin, checked_routes=len(manifest['routes']),
                      checked_source_aliases=len(manifest['aliases']), cases=manifest['cases'],
                      no_live_model_or_gpu_required=True, source_evidence_unchanged=True)
        (args.output / 'manifest.json').write_bytes((args.bundle / 'manifest.json').read_bytes())
        (args.output / 'service-owner-snapshot.json').write_text(json.dumps(owner, indent=2) + '\n')
        (args.output / 'service-launch-snapshot.json').write_text(json.dumps(launch, indent=2) + '\n')
    except BaseException as exc:
        result['error'] = repr(exc)
        raise
    finally:
        result['source_sha256'] = {name: digest((ROOT / name).read_bytes()) for name in ('scripts/qualify_portable_replay.py', 'labenv/portable_replay.py')}
        for name in result['source_sha256']:
            path = args.output / 'sources' / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes((ROOT / name).read_bytes())
        (args.output / 'qualification.json').write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps(dict(status=result['status'], checks=len(checks), manifest_sha256=result['manifest_sha256']), indent=2))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())

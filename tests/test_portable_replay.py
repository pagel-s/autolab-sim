"""Portable replay fails closed on tampering, traversal and live-status leakage."""
from copy import deepcopy
from http.server import ThreadingHTTPServer
import json
from pathlib import Path
import tempfile
import threading
import unittest
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from labenv.portable_replay import SCHEMA, digest, encoded, handler_for, recorded_state, safe_path, scientific_payloads, verify_bundle


def tiny_bundle(root):
    raw = b'{"recorded_only":true}\n'
    name = 'blobs/' + digest(raw) + '.json'
    (root / 'blobs').mkdir()
    (root / name).write_bytes(raw)
    m = dict(schema_version=SCHEMA, recorded_only=True, live_ownership_verified=False,
             native_worker_verified=False, model_service_verified=False, gpu_physics_started=False,
             files={name: dict(sha256=digest(raw), bytes=len(raw), mime='application/json')},
             routes={'/api/catalog': name}, aliases={'reports/example/record.json': name},
             original_evidence_sha256={'reports/example/record.json': digest(raw)})
    manifest = encoded(m)
    (root / 'manifest.json').write_bytes(manifest)
    (root / 'MANIFEST.sha256').write_text(digest(manifest) + '\n')
    return name


class PortableReplayTests(unittest.TestCase):
    def test_scientific_projection_refuses_changed_inputs_or_agent_visible_values(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            report = root / 'reports/science/projection.json'
            report.parent.mkdir(parents=True)
            source = root / 'source.py'
            source.write_text('source')
            original = root / 'reports/science/original.json'
            original.write_bytes(encoded(dict(mass=0.008)))
            payload = dict(run='case', evaluator_only=True, never_agent_input=True,
                           worlds=[dict(world=i) for i in range(4)],
                           input_sha256={'reports/science/original.json': digest(original.read_bytes())})
            projection = dict(schema_version='scientific-consequences-1', evaluator_only=True,
                              never_agent_input=True, runs={'case': payload})
            def save():
                report.write_bytes(encoded(projection))
                report.with_name('qualification.json').write_bytes(encoded(dict(status='passed', projection_integrity_passed=True,
                    projection_sha256=digest(report.read_bytes()), source_sha256={'source.py': digest(source.read_bytes())})))
            save()
            self.assertEqual(scientific_payloads(root, report, ['case'])[0], projection)
            original.write_bytes(encoded(dict(mass=0.009)))
            with self.assertRaisesRegex(ValueError, 'input changed'):
                scientific_payloads(root, report, ['case'])
            original.write_bytes(encoded(dict(mass=0.008)))
            projection['runs']['case']['never_agent_input'] = False
            save()
            with self.assertRaisesRegex(ValueError, 'boundary is invalid'):
                scientific_payloads(root, report, ['case'])
            projection['runs']['case']['never_agent_input'] = True
            save()
            with self.assertRaisesRegex(ValueError, 'cases differ'):
                scientific_payloads(root, report, ['another'])

    def test_recording_projection_clears_liveness_without_mutating_science(self):
        original = dict(owner_verified=True, native_runtime=dict(verified=True, worker=dict(pid=123)),
                        native_wire=dict(current_service_identity_verified=True),
                        queue=[dict(owned_processes_verified=True, active_worker=dict(verified=True))],
                        worlds=[dict(terminal_evaluation=dict(scientifically_valid=False))],
                        journal=dict(nodes=[dict(status='delivered')]))
        before = deepcopy(original)
        frozen = recorded_state(original, 'capture')
        self.assertEqual(original, before)
        self.assertEqual(frozen['worlds'], before['worlds'])
        self.assertEqual(frozen['journal'], before['journal'])
        self.assertIs(frozen['owner_verified'], False)
        self.assertIs(frozen['native_runtime']['verified'], False)
        self.assertIs(frozen['native_wire']['current_service_identity_verified'], False)
        self.assertEqual(frozen['queue'], [])

    def test_safe_path_rejects_absolute_traversal_backslash_and_symlink(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for name in ('../x', '/tmp/x', 'a/../x', 'a\\x', 'a//x'):
                with self.assertRaises(ValueError):
                    safe_path(root, name)
            (root / 'escape').symlink_to('/tmp')
            with self.assertRaises(ValueError):
                safe_path(root, 'escape/anything')

    def test_startup_rejects_changed_blob_and_wrong_external_manifest_pin(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            name = tiny_bundle(root)
            verify_bundle(root)
            with self.assertRaises(ValueError):
                verify_bundle(root, '0' * 64)
            (root / name).write_bytes(b'changed')
            with self.assertRaises(ValueError):
                verify_bundle(root)

    def test_runtime_rejects_writes_traversal_bad_digest_and_post_start_tamper(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            name = tiny_bundle(root)
            server = ThreadingHTTPServer(('127.0.0.1', 0), handler_for(root))
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()
            url = f'http://127.0.0.1:{server.server_port}'
            def status(path, method='GET'):
                try:
                    with urlopen(Request(url + path, method=method), timeout=3) as response:
                        return response.status, response.read()
                except HTTPError as exc:
                    return exc.code, exc.read()
            try:
                self.assertEqual(status('/api/catalog')[0], 200)
                self.assertIs(json.loads(status('/health')[1])['native_worker_verified'], False)
                for method in ('POST', 'PUT', 'DELETE', 'PATCH'):
                    self.assertEqual(status('/api/action', method)[0], 405)
                self.assertEqual(status('/evidence?path=../../etc/passwd')[0], 404)
                self.assertEqual(status('/%2e%2e/manifest.json')[0], 404)
                self.assertEqual(status('/evidence?path=reports/example/record.json&sha256=' + '0' * 64)[0], 409)
                self.assertEqual(status('/api/catalog?run=a&run=b')[0], 409)
                (root / name).write_bytes(b'changed')
                self.assertEqual(status('/api/catalog')[0], 409)
            finally:
                server.shutdown()
                server.server_close()
                thread.join(3)


if __name__ == '__main__':
    unittest.main()

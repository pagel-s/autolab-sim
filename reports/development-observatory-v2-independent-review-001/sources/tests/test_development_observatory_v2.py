"""Check renderer routing without changing the reviewed public evidence API."""
import tempfile
import threading
import unittest
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen
from labenv.development_observatory_v2 import ASSETS, server


class CompactRendererTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        root = Path(self.temp.name)
        (root/'viewer').mkdir()
        for relative, _ in ASSETS.values():
            (root/relative).write_text(relative)
        self.root = root
        self.broken = False
        def guard():
            if self.broken: raise ValueError('Captured source changed')
        self.web = server(0, root, guard)
        self.thread = threading.Thread(target=self.web.serve_forever, daemon=True)
        self.thread.start()
    def tearDown(self):
        self.web.shutdown(); self.web.server_close(); self.thread.join(); self.temp.cleanup()
    def get(self, path, method='GET', headers=None):
        request = Request(f'http://127.0.0.1:{self.web.server_port}'+path, method=method, headers=headers or {})
        try:
            with urlopen(request, timeout=5) as response: return response.status, response.read(), response.headers
        except HTTPError as error: return error.code, error.read(), error.headers
    def test_fixed_assets_and_head(self):
        for path, (relative, mime) in ASSETS.items():
            with self.subTest(path=path):
                code, body, headers = self.get(path)
                self.assertEqual((code, body), (200, relative.encode()))
                self.assertEqual(headers['Content-Type'], mime)
                self.assertEqual(headers['Cache-Control'], 'no-store')
                self.assertEqual(self.get(path, 'HEAD')[1], b'')
    def test_original_security_boundary_and_methods(self):
        self.assertEqual(self.get('/', headers={'Host':'untrusted.example'})[0],403)
        self.assertEqual(self.get('/api/evidence',headers={'Host':'untrusted.example'})[0],403)
        self.assertEqual(self.get('/api/evidence', 'POST')[0],405)
        self.assertEqual(self.get('/../README.md')[0],404)
        self.assertEqual(self.get('/observatory-v2.js?arbitrary=1')[0],404)
        self.assertEqual(self.get('/api/receipt?id=unknown&sha=0')[0],404)
    def test_changed_sources_refuse_both_renderer_and_evidence(self):
        self.broken = True
        self.assertEqual(self.get('/')[0],503)
        self.assertEqual(self.get('/api/evidence')[0],503)
    def test_no_asset_escape_and_original_api_contract(self):
        self.assertEqual(self.get('/api/evidence')[0],200)
        target = self.root/'viewer/observatory-v2.css'
        target.unlink(); target.symlink_to(self.root/'outside.css')
        (self.root/'outside.css').write_text('private')
        self.assertEqual(self.get('/observatory-v2.css')[0],503)


if __name__ == '__main__': unittest.main()

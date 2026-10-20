import json
import threading
import unittest
from http.server import HTTPServer
from urllib.request import Request, urlopen
from urllib.error import HTTPError
from labenv.research_viewer import Console
# Exercise the same compatibility handler used by scripts/serve_research.py.
from labenv.research_catalog import handler_for


class ResearchViewerTests(unittest.TestCase):
    def setUp(self):
        self.console = Console()
        self.server = HTTPServer(("127.0.0.1", 0), handler_for(self.console))
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.base = f"http://127.0.0.1:{self.server.server_port}"

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join()

    def get(self, path, data=None, headers=None):
        req = Request(self.base+path, data=json.dumps(data).encode() if data is not None else None,
                      headers=headers or {})
        with urlopen(req, timeout=5) as r:
            return r.read()

    def test_catalog_and_raw_report(self):
        runs = json.loads(self.get("/api/catalog"))["runs"]
        self.assertTrue(runs)
        report = json.loads(self.get("/"+runs[0]["id"]))
        self.assertIn("episodes", report)

    def test_diagnostic_actions_and_terminal_score(self):
        self.get("/api/action", {"action": "withdraw_support"})
        state = json.loads(self.get("/api/state"))
        self.assertFalse(state["observation"]["measurement_current"])
        self.assertIsNone(state["result"])
        self.get("/api/action", {"action": "reweigh"})
        state = json.loads(self.get("/api/action", {"action": "accept"}))
        self.assertTrue(state["result"]["scientifically_valid"])

    def test_rehearsal_does_not_modify_final_state(self):
        before = self.console.state()
        result = json.loads(self.get("/api/rehearse", {"plan": ["withdraw_support", "reweigh"]}))
        self.assertIn("trials", result)
        self.assertEqual(self.console.state(), before)

    def test_cross_origin_and_private_path_rejected(self):
        for path, body, headers in (
            ("/api/reset", {}, {"Origin": "https://example.org"}),
            ("/reports/../.git/config", None, {}),
            ("/api/action", {"action": "shell"}, {}),
        ):
            with self.assertRaises(HTTPError):
                self.get(path, body, headers)

class VideoRangeTests(unittest.TestCase):
    def test_ranges_for_video_seeking(self):
        from labenv.research_viewer import video_range
        self.assertEqual(video_range(None, 100), (0,99))
        self.assertEqual(video_range('bytes=10-19',100),(10,19))
        self.assertEqual(video_range('bytes=95-',100),(95,99))
        self.assertEqual(video_range('bytes=-10',100),(90,99))
        self.assertEqual(video_range('bytes=90-1000',100),(90,99))
        for header in ('bytes=100-', 'bytes=20-10', 'bytes=-0', 'bytes=-', 'bytes=0-1,5-6'):
            with self.assertRaises(ValueError): video_range(header,100)

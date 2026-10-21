from http.server import HTTPServer,BaseHTTPRequestHandler
import threading
import unittest
import subprocess
import sys
import tempfile
from pathlib import Path
from urllib.request import urlopen
from scripts.run_native_controlled import assert_unused_port


class ServicePortTests(unittest.TestCase):
    def test_missing_case_file_rejected_before_output_or_gpu_job_exists(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder=Path(tmp)/'must-not-look-like-a-job'
            script=Path(__file__).resolve().parents[1]/'scripts/run_native_controlled.py'
            result=subprocess.run([sys.executable,str(script),'--output',str(folder),'--physical-cases',str(Path(tmp)/'missing.json')],capture_output=True,text=True,timeout=10)
            self.assertEqual(result.returncode,2)
            self.assertIn('Invalid physical cases',result.stderr)
            self.assertFalse(folder.exists())

    def test_recent_http_close_can_restart_but_a_live_listener_is_never_replaced(self):
        class Handler(BaseHTTPRequestHandler):
            def log_message(self,*args):pass
            def do_GET(self):self.send_response(200);self.end_headers();self.wfile.write(b'ready')
        server=HTTPServer(('127.0.0.1',0),Handler);port=server.server_port
        thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
        try:
            with self.assertRaises(OSError):assert_unused_port(port)
            with urlopen(f'http://127.0.0.1:{port}') as response:self.assertEqual(response.read(),b'ready')
        finally:server.shutdown();server.server_close();thread.join()
        assert_unused_port(port)

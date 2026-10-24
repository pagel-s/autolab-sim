"""Compact observer renderer; reuses the unchanged V1 public evidence boundary."""
from pathlib import Path
from urllib.parse import urlsplit
from http.server import ThreadingHTTPServer
from .development_observatory_v1 import handler as evidence_handler

ASSETS = {
    '/': ('viewer/observatory-v2.html', 'text/html; charset=utf-8'),
    '/observatory-v2.js': ('viewer/observatory-v2.js', 'text/javascript; charset=utf-8'),
    '/observatory-v2.css': ('viewer/observatory-v2.css', 'text/css; charset=utf-8'),
}


def handler(root, source_guard=lambda: None, catalog=None):
    root = Path(root).resolve()
    parent = evidence_handler(root, source_guard, catalog)
    class Handler(parent):
        def do_GET(self):
            address = urlsplit(self.path)
            if address.path not in ASSETS or address.query:
                return super().do_GET()
            if self.headers.get('Host') not in {
                    f'127.0.0.1:{self.server.server_port}',
                    f'localhost:{self.server.server_port}'}:
                return self.reply(403, b'{}')
            try:
                source_guard()
                relative, mime = ASSETS[address.path]
                path = root/relative
                if not path.resolve().is_relative_to(root/'viewer'):
                    raise ValueError('Renderer asset escaped its fixed directory')
                return self.reply(200, path.read_bytes(), mime)
            except FileNotFoundError:
                return self.reply(404, b'{}')
            except (ValueError, OSError):
                return self.reply(503, b'{"status":"evidence_unavailable"}')

        do_HEAD = do_GET
    return Handler


def server(port, root, source_guard=lambda: None, catalog=None):
    return ThreadingHTTPServer(('127.0.0.1', port), handler(root, source_guard, catalog))

"""Future read-only service for an already exported manifest; no repository API.

Not run in candidate preflight. Requests can access exact published aliases
only; every body is rehashed. No private/raw repository paths, writes or proxy.
"""
import argparse
import hashlib
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
import json
import mimetypes
from pathlib import Path
from urllib.parse import unquote,urlsplit


def bundle_reader(folder):
    root=Path(folder).resolve();manifest_raw=(root/'manifest.json').read_bytes();manifest=json.loads(manifest_raw)
    if manifest['schema_version']!='synthetic-xrd-operator-bundle-candidate-2' or manifest['private_source_files_published'] is not False:
        raise ValueError('Exact public-only bundle required')
    allowed=dict(manifest['files']);allowed['manifest.json']=hashlib.sha256(manifest_raw).hexdigest()
    def read(alias):
        if type(alias) is not str or alias not in allowed or '\\' in alias or any(p in ('','.','..') for p in alias.split('/')):
            raise ValueError('Unknown published alias')
        path=root/alias
        if path.is_symlink() or not path.resolve().is_relative_to(root):raise ValueError('Published alias escaped bundle')
        raw=path.read_bytes()
        if hashlib.sha256(raw).hexdigest()!=allowed[alias]:raise ValueError('Published bytes changed')
        return raw
    for alias in allowed:read(alias)
    return read


def read_request(reader, path, headers, actual_port):
    # Validate Host BEFORE invoking the manifest reader or reading any file.
    if type(actual_port) is not int or not 1<=actual_port<=65535:
        raise ValueError('Actual bound TCP port required')
    hosts=headers.get_all('Host',[])
    if len(hosts)!=1 or hosts[0] not in (f'127.0.0.1:{actual_port}',f'localhost:{actual_port}'):
        raise ValueError('Exact loopback Host and actual bound port required')
    url=urlsplit(path)
    if url.scheme or url.netloc or url.query or url.fragment or not url.path.startswith('/'):
        raise ValueError('Only local absolute-path GET routes without queries')
    alias='index.html' if url.path=='/' else unquote(url.path[1:])
    return alias,reader(alias)


def handler(reader):
    class ReadOnly(BaseHTTPRequestHandler):
        def do_GET(self):
            try:
                alias,raw=read_request(reader,self.path,self.headers,self.server.server_address[1])
            except (OSError,ValueError,KeyError):self.send_error(404);return
            self.send_response(200);self.send_header('Content-Type',mimetypes.guess_type(alias)[0] or 'application/octet-stream')
            self.send_header('Content-Length',str(len(raw)));self.send_header('X-Content-Type-Options','nosniff')
            self.send_header('Cache-Control','no-store');self.send_header('Content-Security-Policy',"default-src 'none'; script-src 'self'; style-src 'self'; connect-src 'self'; base-uri 'none'; frame-ancestors 'none'")
            self.end_headers();self.wfile.write(raw)
        def do_POST(self):self.send_error(405)
        def do_PUT(self):self.send_error(405)
        def do_DELETE(self):self.send_error(405)
        def log_message(self,*args):pass
    return ReadOnly


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--bundle',type=Path,required=True);p.add_argument('--port',type=int,required=True);a=p.parse_args()
    ThreadingHTTPServer(('127.0.0.1',a.port),handler(bundle_reader(a.bundle))).serve_forever()

"""Narrow localhost read-only transport for the program/room operator observer."""
import json
from http.server import BaseHTTPRequestHandler
from pathlib import Path
from urllib.parse import parse_qs,unquote,urlparse
from . import program_observer as observer


def handler_for(root):
    root=Path(root).resolve()
    assets={'/':('programs.html','text/html'),'/programs.html':('programs.html','text/html'),
        '/programs.js':('programs.js','text/javascript'),'/program-evidence.js':('program-evidence.js','text/javascript'),
        '/program-scene.js':('program-scene.js','text/javascript'),'/programs.css':('programs.css','text/css'),
        '/three.js':('vendor/three-r128.min.js','text/javascript')}
    class Handler(BaseHTTPRequestHandler):
        def log_message(self,*args):pass
        def reply(self,value,status=200,mime='application/json',headers=None):
            raw=json.dumps(value,allow_nan=False).encode()if mime=='application/json'and not isinstance(value,bytes)else value
            self.send_response(status);self.send_header('Content-Type',mime);self.send_header('Content-Length',str(len(raw)))
            self.send_header('Cache-Control','no-store');self.send_header('X-Content-Type-Options','nosniff')
            for name,value in(headers or{}).items():self.send_header(name,value)
            self.end_headers()
            try:self.wfile.write(raw)
            except(BrokenPipeError,ConnectionResetError):pass
        def local(self):return self.headers.get('Host')in(f'127.0.0.1:{self.server.server_port}',f'localhost:{self.server.server_port}')
        def do_GET(self):
            if not self.local():return self.reply(dict(error='Local observer host required'),403)
            parsed=urlparse(self.path);path=unquote(parsed.path);query=parse_qs(parsed.query)
            try:
                if path in assets:
                    file,mime=assets[path];return self.reply((root/'viewer'/file).read_bytes(),mime=mime+'; charset=utf-8')
                if path=='/health':return self.reply(dict(status='ready',read_only=True,gpu_physics_started=False))
                if path=='/api/catalog':return self.reply(observer.catalog(root))
                if path=='/evidence':
                    name=query.get('path',[''])[0];source=observer.owned(root/name,root/'reports')
                    if source.suffix not in('.json','.png')or not source.is_file():raise ValueError('Known JSON/PNG evidence required')
                    raw=source.read_bytes();sha=query.get('sha256',[None])[0]
                    if sha is not None and observer.hashlib.sha256(raw).hexdigest()!=sha:return self.reply(dict(error='Evidence bytes advanced; request the current state'),409)
                    return self.reply(raw,mime='image/png'if source.suffix=='.png'else'application/json')
                run=query.get('run',[''])[0];phase=query.get('phase',[None])[0];world=int(query.get('world',['0'])[0])
                if path=='/api/state':return self.reply(observer.state(root,run,phase,world))
                if path=='/api/scene':return self.reply(observer.scene(root,run,world))
                if path=='/api/robot':return self.reply(observer.robot_geometry(root,run,phase,world))
                if path=='/api/trajectory':return self.reply(observer.trajectory(root,run,phase,world))
                if path=='/api/instrument':return self.reply(observer.instrument(root,run,phase,world,query.get('job',[''])[0]))
                return self.reply(dict(error='Unknown observer route'),404)
            except(OSError,ValueError,KeyError,TypeError,IndexError)as exc:return self.reply(dict(error=str(exc)),400)
        def do_POST(self):self.reply(dict(error='Read-only observer; no robot, model, reset or launch actions'),405)
        def do_PUT(self):self.do_POST()
        def do_DELETE(self):self.do_POST()
    return Handler

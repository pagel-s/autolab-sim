"""Public asynchronous scientific control at real native instrument boundaries.

One outstanding command per world. Observations contain released sensor events,
never evaluator scores, true mass, physical-case parameters or other worlds.
The simulator thread alone changes physics and queues. No reset or teleport API.
"""
from copy import deepcopy
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
import json
import hashlib
import threading
from urllib.parse import urlparse,parse_qs
from .native_scientific_plan import compile_plan,public_rehearsal_evidence


class NativeScientificControl:
    def __init__(self,count,max_commands=20):
        self.lock=threading.Lock();self.max_commands=max_commands
        self.worlds=[dict(id=i,revision=0,status='transporting',observations=[],commands=[],pending=None) for i in range(count)]
        self.server=None;self.thread=None

    def _world(self,world):
        if type(world)is not int or not 0<=world<len(self.worlds):raise ValueError('Unknown world')
        return self.worlds[world]

    def observe(self,world):
        with self.lock:
            w=self._world(world)
            return deepcopy({k:w[k] for k in ('id','revision','status','observations','commands')})

    def ready(self,world,events,cameras=None):
        public=public_rehearsal_evidence(dict(worlds=[dict(id=world,events=events)]))['worlds'][0]['observations']
        with self.lock:
            w=self._world(world)
            if w['status'] in ('transporting','executing'):
                w.update(status='awaiting_action',revision=w['revision']+1,observations=public,cameras=deepcopy(cameras or {}))

    def camera(self,world,name,revision):
        with self.lock:
            w=self._world(world)
            if w['status']!='awaiting_action' or type(revision)is not int or revision!=w['revision']:
                raise ValueError('Camera requires the current awaiting-action observation revision')
            if name not in w.get('cameras',{}):raise ValueError('No captured public view with that name')
            return deepcopy(w['cameras'][name])

    def submit(self,world,revision,command):
        if command.get('action')=='recenter_on_balance':raise ValueError('Physical regrasp requires protocol 2')
        # Validate syntax only. An unsafe but syntactically valid plan remains
        # executable and receives an independent scientific verdict later.
        compiled=compile_plan(dict(schema_version='native-scientific-plan-1',commands=
            [command] if command.get('action')=='accept_result' else [command,dict(action='accept_result')]))[0]
        with self.lock:
            w=self._world(world)
            if type(revision)is not int or revision!=w['revision']:raise ValueError('Stale observation revision')
            if w['status']!='awaiting_action' or w['pending'] is not None:raise ValueError('World is not ready for an action')
            if len(w['commands'])>=self.max_commands:raise ValueError('Scientific command budget exhausted')
            if len(w['commands'])==self.max_commands-1 and command['action']!='accept_result':raise ValueError('Last available command must terminate the scientific plan')
            w['commands'].append(deepcopy(command));w.update(pending=compiled,status='executing')
            return dict(world=world,accepted_revision=revision,command_number=len(w['commands']))

    def take(self,world):
        with self.lock:
            w=self._world(world);command=w['pending'];w['pending']=None
            return deepcopy(command)

    def archived(self,world,events,stage='workflow'):
        public=public_rehearsal_evidence(dict(worlds=[dict(id=world,events=events)]))['worlds'][0]['observations']
        with self.lock:
            w=self._world(world);w.update(status='archived' if stage=='workflow' else 'science_completed',revision=w['revision']+1,observations=public)

    def close(self,error=None):
        with self.lock:
            for w in self.worlds:
                if w['status'] not in ('archived','science_completed'):w.update(status='closed',revision=w['revision']+1)
        if self.server:self.server.shutdown();self.server.server_close();self.thread.join(timeout=5)

    def serve(self,port):
        control=self
        class Handler(BaseHTTPRequestHandler):
            def log_message(self,*args):pass
            def reply(self,data,status=200):
                raw=json.dumps(data).encode();self.send_response(status);self.send_header('Content-Type','application/json')
                self.send_header('Content-Length',str(len(raw)));self.end_headers();self.wfile.write(raw)
            def do_GET(self):
                path=urlparse(self.path).path
                try:
                    if path=='/health':return self.reply(dict(status='ready',worlds=len(control.worlds),scope=getattr(control,'scope',__doc__),
                        protocol_version=getattr(control,'protocol_version',1),max_commands=control.max_commands,
                        max_episodes=getattr(control,'max_episodes',1),session_id=getattr(control,'session_id',None)))
                    parts=path.strip('/').split('/')
                    if len(parts)==3 and parts[0]=='world' and parts[1].isdigit() and parts[2]=='evaluation' and hasattr(control,'evaluation'):
                        epoch=int(parse_qs(urlparse(self.path).query).get('epoch',[''])[0])
                        return self.reply(control.evaluation(int(parts[1]),epoch))
                    if len(parts)==4 and parts[0]=='world' and parts[1].isdigit() and parts[2]=='camera':
                        revision=int(parse_qs(urlparse(self.path).query).get('revision',[''])[0])
                        captured=control.camera(int(parts[1]),parts[3],revision);raw=captured['png']
                        self.send_response(200);self.send_header('Content-Type','image/png');self.send_header('Content-Length',str(len(raw)))
                        for key,value in {'X-Observation-Revision':revision,'X-Physics-Step':captured['step'],'X-Image-SHA256':hashlib.sha256(raw).hexdigest()}.items():self.send_header(key,str(value))
                        self.end_headers();self.wfile.write(raw);return
                    if path.startswith('/world/') and path[7:].isdigit():return self.reply(control.observe(int(path[7:])))
                    self.reply(dict(error='Unknown endpoint'),404)
                except ValueError as exc:self.reply(dict(error=str(exc)),400)
            def do_POST(self):
                try:
                    if self.path not in ('/action','/reset','/ack','/abort'):return self.reply(dict(error='Unknown endpoint'),404)
                    if self.headers.get('Origin'):raise ValueError('Browser requests are not an agent control channel')
                    length=int(self.headers.get('Content-Length','0'))
                    if not 0<length<=4096:raise ValueError('Bounded JSON request required')
                    data=json.loads(self.rfile.read(length))
                    if self.path in ('/reset','/ack'):
                        method=getattr(control,'request_reset' if self.path=='/reset' else 'acknowledge',None)
                        if method is None:return self.reply(dict(error='Unknown endpoint'),404)
                        if not isinstance(data,dict) or set(data)!={'world','revision'}:raise ValueError('world and revision required')
                        return self.reply(method(data['world'],data['revision']),202)
                    if self.path=='/abort':
                        method=getattr(control,'abort',None)
                        if method is None:return self.reply(dict(error='Unknown endpoint'),404)
                        if not isinstance(data,dict) or set(data)!={'world','revision','reason'}:raise ValueError('world, revision and bounded reason required')
                        return self.reply(method(data['world'],data['revision'],data['reason']),202)
                    if not isinstance(data,dict) or set(data)!={'world','revision','command'} or not isinstance(data['command'],dict):raise ValueError('world, revision and command required')
                    self.reply(control.submit(data['world'],data['revision'],data['command']),202)
                except (ValueError,TypeError,KeyError) as exc:self.reply(dict(error=str(exc)),400)
        self.server=ThreadingHTTPServer(('127.0.0.1',port),Handler)
        self.thread=threading.Thread(target=self.server.serve_forever,daemon=True);self.thread.start()
        return self.server.server_port

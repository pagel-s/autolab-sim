"""Loopback JSON API. No evaluator route, file serving, or remote bind option."""
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
from .environment import ACTION_FIELDS


def handler_for(env, reset, on_transition=None, schema_factory=None):
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *_): pass
        def send_json(self,status,payload):
            body=json.dumps(payload,allow_nan=False).encode()
            self.send_response(status)
            self.send_header('Content-Type','application/json')
            self.send_header('Content-Length',str(len(body)))
            self.end_headers();self.wfile.write(body)
        def do_GET(self):
            if self.path=='/observe':self.send_json(200,env.observe())
            elif self.path=='/actions':self.send_json(200,(schema_factory or action_schema)())
            elif self.path=='/health':self.send_json(200,{'status':'ready','api_version':'1.0'})
            else:self.send_json(404,{'error':'not_found'})
        def do_POST(self):
            if self.path not in ('/step','/reset'):
                self.send_json(404,{'error':'not_found'});return
            # No CORS. Reject browser-origin requests to this local control API.
            if self.headers.get('Origin'):
                self.send_json(403,{'error':'browser_origin_not_allowed'});return
            if self.headers.get_content_type()!='application/json':
                self.send_json(415,{'error':'application_json_required'});return
            try:
                length=int(self.headers.get('Content-Length','0'))
                if not 0<length<=16384:raise ValueError()
                body=json.loads(self.rfile.read(length),parse_constant=lambda _: (_ for _ in ()).throw(ValueError()))
            except (ValueError,UnicodeDecodeError):
                self.send_json(400,{'error':'invalid_json_request'});return
            try:
                if self.path=='/reset':
                    if body!={}:self.send_json(400,{'error':'reset_options_are_harness_controlled'});return
                    observation,info=reset()
                    self.send_json(200,{'observation':observation,'info':info})
                else:
                    obs,reward,terminated,truncated,info=env.step(body)
                    if on_transition is not None:on_transition()
                    self.send_json(200,dict(observation=obs,reward=reward,terminated=terminated,truncated=truncated,info=info))
            except RuntimeError:
                self.send_json(409,{'error':'episode_not_active'})
            except Exception:
                self.send_json(500,{'error':'environment_unavailable'})
    return Handler


def action_schema():
    return {'$schema':'https://json-schema.org/draft/2020-12/schema',
            'oneOf':[{'type':'object','properties':{'action':{'const':name},**{k:({'type':'number','exclusiveMinimum':0,'maximum':3600} if name=='wait' and k=='seconds' else {'type':'string'}) for k in sorted(fields)}},
                      'required':['action',*sorted(fields)],'additionalProperties':False}
                     for name,fields in ACTION_FIELDS.items()]}


def serve(env, reset, port=8782, on_transition=None, schema_factory=None):
    # Single-threaded: all Isaac calls remain on its owning thread.
    with HTTPServer(('127.0.0.1',port),handler_for(env,reset,on_transition,schema_factory)) as server:
        print(f'Agent API ready: http://127.0.0.1:{server.server_port}',flush=True)
        server.serve_forever()

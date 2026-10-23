"""Single-threaded agent control of the live physical Facility.

No evaluator/file routes. Reset is deliberately unavailable: resetting logical
custody without resetting physics would corrupt the experiment.
"""
import json,time
from http.server import HTTPServer
from .facility_api import FacilityAPI,action_schema
from .http_api import handler_for


def serve_physical_facility(facility,port,status_path,idle_timeout_s=900):
    if not 1<=port<=65535 or idle_timeout_s<=0:raise ValueError('Invalid service port/timeout')
    if facility.backend.evidence_mode!='live_isaac_physical_dispatch':raise ValueError('Physical backend required')
    api=FacilityAPI(facility)
    last_action=time.monotonic()
    def no_reset():raise RuntimeError('A fresh physical episode requires a fresh process')
    def transition():
        nonlocal last_action
        last_action=time.monotonic()
    state=dict(status='starting',url=f'http://127.0.0.1:{port}',reset_supported=False,initialization='Physical origin-to-preparation navigation already executed',observation='/observe',schema='/actions',action='/step')
    try:
        with HTTPServer(('127.0.0.1',port),handler_for(api,no_reset,transition,action_schema)) as server:
            server.timeout=1.;state['status']='ready'
            status_path.write_text(json.dumps(state,indent=2)+'\n')
            print('PHYSICAL_FACILITY_API',port,flush=True)
            while not facility.success:
                observation=facility.observe()
                if observation['terminated'] or observation['truncated']:raise RuntimeError('Physical facility terminated')
                if time.monotonic()-last_action>idle_timeout_s:raise RuntimeError('Physical control idle timeout')
                server.handle_request()
        state['status']='completed'
    except BaseException as exc:
        state.update(status='failed',error=repr(exc));raise
    finally:status_path.write_text(json.dumps(state,indent=2)+'\n')



class RemoteFacility:
    """Reference client for exactly the same tools available to an external agent."""
    def __init__(self,url):
        from urllib.parse import urlparse
        parsed=urlparse(url)
        if parsed.scheme!='http' or parsed.hostname!='127.0.0.1' or parsed.path not in ('','/') or parsed.username or parsed.password or parsed.query or parsed.fragment:raise ValueError('Explicit loopback URL required')
        self.url=url.rstrip('/');self.observation=None;self.trace=[]
    def request(self,path,body=None):
        from urllib.request import Request,build_opener,ProxyHandler
        request=Request(self.url+path,data=json.dumps(body).encode() if body is not None else None,headers={'Content-Type':'application/json'})
        with build_opener(ProxyHandler({})).open(request,timeout=900) as response:return json.load(response)
    def observe(self):
        if self.observation is None:self.observation=self.request('/observe')
        return self.observation
    def step(self,action):
        result=self.request('/step',action)
        self.observation=result['observation'];self.trace.append(dict(action=action,response=result['info']))
        return self.observation,result['info']
    def report(self):
        return dict(success=self.observe()['success'],trace=self.trace,scope='Remote control transcript only; physical validity must be checked in the simulator report')

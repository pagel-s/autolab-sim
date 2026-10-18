import json
import threading
import unittest
from http.server import HTTPServer
from urllib.error import HTTPError
from urllib.request import Request,urlopen
from test_environment import FixtureBackend,ROOT
from labenv import LabEnvironment,load_scenario
from labenv.http_api import handler_for


class HttpTests(unittest.TestCase):
    def setUp(self):
        self.env=LabEnvironment(load_scenario(ROOT/'configs/materials.environment.json'),FixtureBackend())
        self.reset=lambda:self.env.reset(seed=101)
        self.reset()
        self.server=HTTPServer(('127.0.0.1',0),handler_for(self.env,self.reset))
        self.thread=threading.Thread(target=self.server.serve_forever,daemon=True);self.thread.start()
        self.url='http://127.0.0.1:'+str(self.server.server_port)
    def tearDown(self):
        self.server.shutdown();self.thread.join();self.server.server_close()
    def request(self,path,body=None,headers=None):
        data=None if body is None else json.dumps(body).encode()
        req=Request(self.url+path,data=data,headers=headers or {'Content-Type':'application/json'})
        try:
            with urlopen(req,timeout=3) as r:return r.status,json.load(r)
        except HTTPError as r:return r.code,json.load(r)
    def test_wire_boundary_and_fixed_reset(self):
        self.assertEqual(self.request('/health')[0],200)
        self.assertEqual(self.request('/evaluator_report')[0],404)
        self.assertEqual(self.request('/reset',{'fault':'nominal'})[0],400)
        status,response=self.request('/step',{'action':'inspect','sample':'sample-0','observed_id':'forged'})
        self.assertEqual(status,200);self.assertEqual(response['info']['outcome'],'rejected')
        status,response=self.request('/step',{'action':'inspect','sample':'sample-0'})
        self.assertEqual(status,200);self.assertTrue(response['observation']['samples'][0]['identity_verified'])
        for secret in ('true_pose','reference_result','fault_label'):
            self.assertNotIn(secret,json.dumps(response))
        self.assertEqual(self.request('/reset',{})[0],200)
        self.assertFalse(self.request('/observe')[1]['samples'][0]['identity_verified'])
        self.assertEqual(self.request('/step',{'action':'stop'},headers={'Content-Type':'application/json','Origin':'https://example.com'})[0],403)
        self.assertEqual(self.request('/step',{'action':'inspect','sample':float('nan')})[0],400)
        schema=self.request('/actions')[1]
        self.assertTrue(all(not s['additionalProperties'] for s in schema['oneOf']))

if __name__=='__main__':unittest.main()

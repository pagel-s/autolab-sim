import json,socket,tempfile,threading,time,unittest
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request,build_opener,ProxyHandler
from labenv.facility import Facility,ContractMobileBackend
from labenv.physical_scheduler import scheduler_config
from labenv.physical_facility_api import RemoteFacility,serve_physical_facility
from scripts.run_facility import run_reference

class APIProtocolTests(unittest.TestCase):
    def setUp(self):
        network=json.loads((Path(__file__).resolve().parents[1]/'configs/facilities/materials.physical-network-archive.json').read_text())
        c=scheduler_config(network)
        for step in c['workflow']['steps']:
            if step['kind']=='process':step['provider']='process_event'
        # Protocol fixture only. This test does not certify physical execution.
        class ProtocolFixture(ContractMobileBackend):evidence_mode='live_isaac_physical_dispatch'
        self.env=Facility(c,backend=ProtocolFixture())
        with socket.socket() as sock:sock.bind(('127.0.0.1',0));self.port=sock.getsockname()[1]
    def test_remote_reference_and_reset_boundary(self):
        with tempfile.TemporaryDirectory() as tmp:
            status=Path(tmp)/'status.json';errors=[]
            def worker():
                try:serve_physical_facility(self.env,self.port,status,idle_timeout_s=5)
                except BaseException as e:errors.append(e)
            thread=threading.Thread(target=worker,daemon=True);thread.start()
            deadline=time.monotonic()+5
            while not status.exists() and time.monotonic()<deadline:time.sleep(.01)
            client=RemoteFacility(f'http://127.0.0.1:{self.port}')
            try:
                schema=client.request('/actions')
                start=next(x for x in schema['oneOf'] if x['properties']['action']['const']=='start')
                self.assertIn('station',start['required']);self.assertNotIn('device',start['required'])
                before=self.env.observe()
                with self.assertRaises(HTTPError) as error:client.request('/reset',{})
                self.assertEqual(error.exception.code,409);self.assertEqual(self.env.observe(),before)
                with self.assertRaises(HTTPError) as error:client.request('/report')
                self.assertEqual(error.exception.code,404)
                req=Request(client.url+'/step',data=b'{}',headers={'Content-Type':'application/json','Origin':'https://example.com'})
                with self.assertRaises(HTTPError) as error:build_opener(ProxyHandler({})).open(req)
                self.assertEqual(error.exception.code,403)
                self.assertTrue(run_reference(client)['success'])
            finally:thread.join(timeout=7)
            self.assertFalse(thread.is_alive());self.assertEqual(errors,[])
            self.assertEqual(json.loads(status.read_text())['status'],'completed')
    def test_idle_failure_persists_service_status(self):
        with tempfile.TemporaryDirectory() as tmp:
            status=Path(tmp)/'status.json'
            with self.assertRaisesRegex(RuntimeError,'idle timeout'):
                serve_physical_facility(self.env,self.port,status,idle_timeout_s=.01)
            self.assertEqual(json.loads(status.read_text())['status'],'failed')
    def test_non_loopback_client_rejected(self):
        for url in ['https://127.0.0.1:8791','http://example.com','http://127.0.0.1:8791/path']:
            with self.assertRaises(ValueError):RemoteFacility(url)

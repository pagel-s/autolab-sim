"""Responsive root composition preserves the original read-only gateway."""
import http.client
import threading
import unittest
from scripts.serve_contact_cycles_v2 import make_server


class ResponsiveGatewayTests(unittest.TestCase):
    def test_new_root_and_original_api_share_host_and_source_guards(self):
        class ExplicitFixture:
            catalog_bytes=b'{"fixture":true}'
            payloads={'fixture':b'{"not_physics":true}'}
            def guard(self):pass
        changed=False
        def guard():
            if changed:raise ValueError('Fixture source changed')
        web=make_server(0,ExplicitFixture(),guard)
        thread=threading.Thread(target=web.serve_forever,daemon=True);thread.start()
        def request(path,host=None):
            conn=http.client.HTTPConnection('127.0.0.1',web.server_port)
            conn.request('GET',path,headers={}if host is None else{'Host':host})
            r=conn.getresponse();status=r.status;body=r.read();conn.close();return status,body
        try:
            code,body=request('/');self.assertEqual(code,200)
            self.assertIn(b'Long-lived whole-suite stability remains unresolved',body)
            self.assertIn(b'responsive</title>',body)
            self.assertEqual(request('/api/cycles'),(200,b'{"fixture":true}'))
            self.assertEqual(request('/api/case?id=fixture'),(200,b'{"not_physics":true}'))
            self.assertEqual(request('/','external.invalid')[0],403)
            self.assertEqual(request('/api/cycles','external.invalid')[0],403)
            changed=True
            self.assertEqual(request('/')[0],503)
            self.assertEqual(request('/api/cycles')[0],503)
        finally:web.shutdown();web.server_close();thread.join()


if __name__=='__main__':unittest.main()

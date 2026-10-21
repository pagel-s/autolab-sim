import json
from http.server import BaseHTTPRequestHandler,HTTPServer
from threading import Thread
import unittest
from labenv.remote_model import RemoteTextModel

class RemoteModelTests(unittest.TestCase):
    def test_numbered_choices_and_usage(self):
        received=[]
        class Handler(BaseHTTPRequestHandler):
            def log_message(self,*args):pass
            def do_POST(self):
                received.append(json.loads(self.rfile.read(int(self.headers['Content-Length']))))
                body=json.dumps(dict(choices=[dict(message=dict(content='{"choice":2}'))],usage=dict(prompt_tokens=17,completion_tokens=5),model='test-model')).encode()
                self.send_response(200);self.send_header('Content-Length',str(len(body)));self.end_headers();self.wfile.write(body)
        server=HTTPServer(('127.0.0.1',0),Handler)
        thread=Thread(target=server.serve_forever,daemon=True);thread.start()
        try:
            client=RemoteTextModel(f'http://127.0.0.1:{server.server_port}/v1','test-model')
            result=client.infer([dict(role='user',content='Choose')],allowed_outputs=['{"choice":0}','{"choice":2}'])
            self.assertEqual(result['output_tokens'],5)
            self.assertEqual(received[0]['response_format']['json_schema']['schema']['properties']['choice']['enum'],[0,2])
            self.assertNotIn('api_key',received[0])
            sampled=RemoteTextModel(f'http://127.0.0.1:{server.server_port}/v1','test-model',temperature=.6)
            result=sampled.infer([dict(role='user',content='Choose')])
            self.assertEqual(received[-1]['temperature'],.6)
            self.assertEqual(result['requested_temperature'],.6)
            with self.assertRaises(ValueError):client.infer([],allowed_outputs=['{"action":"pick"}'])
        finally:server.shutdown();server.server_close();thread.join()

if __name__=='__main__':unittest.main()

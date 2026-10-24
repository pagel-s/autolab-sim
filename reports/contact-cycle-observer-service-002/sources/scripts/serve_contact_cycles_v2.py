"""Serve a fresh read-only, hash-bound recorded CPU material replay."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
from urllib.parse import urlsplit
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from labenv.owned_command import watch_parent


def make_server(port,cycles,source_guard=lambda:None):
    from labenv.contact_cycle_observer_v1 import server
    web=server(ROOT,port,cycles,source_guard)
    parent=web.RequestHandlerClass
    class ResponsiveHandler(parent):
        def do_GET(self):
            address=urlsplit(self.path)
            if address.path!='/' or address.query:
                return super().do_GET()
            if self.headers.get('Host')not in {f'127.0.0.1:{self.server.server_port}',f'localhost:{self.server.server_port}'}:
                return self.reply(403)
            try:
                source_guard();cycles.guard()
                return self.reply(200,(ROOT/'viewer/contact-cycle-v2.html').read_bytes(),'text/html; charset=utf-8')
            except (OSError,ValueError,KeyError,TypeError):
                return self.reply(503,b'{"status":"recorded_evidence_unavailable"}')
    web.RequestHandlerClass=ResponsiveHandler
    return web


def main():
    watch_parent()
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--catalog',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--port',type=int,default=8811)
    a=parser.parse_args();out=a.output.resolve();catalog=a.catalog.resolve()
    if not out.is_relative_to(ROOT/'reports') or not catalog.is_relative_to(ROOT/'reports') or not 1024<=a.port<=65535:
        parser.error('Fresh reports output, explicit reports catalog and unprivileged port required')
    if 'labenv.contact_cycle_observer_v1' in sys.modules:
        raise ValueError('Fresh source capture must precede the replay module import')
    assets=[ROOT/'viewer/contact-cycle-v1.html',ROOT/'viewer/contact-cycle-v1.js',
        ROOT/'viewer/spatial.css',ROOT/'viewer/vendor/three-r128.min.js']
    sources=[Path(__file__),ROOT/'labenv/contact_cycle_observer_v1.py',ROOT/'labenv/owned_command.py',catalog,
        ROOT/'labenv/__init__.py',ROOT/'labenv/environment.py',ROOT/'labenv/scenario.py',*assets,ROOT/'viewer/contact-cycle-v2.html']
    captured={str(p.relative_to(ROOT)):p.read_bytes()for p in sources}
    pins={name:hashlib.sha256(raw).hexdigest()for name,raw in captured.items()}
    out.mkdir(parents=True,exist_ok=False)
    for name,raw in captured.items():
        target=out/'sources'/name;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(raw)
    def guard():
        if any(hashlib.sha256((ROOT/name).read_bytes()).hexdigest()!=h for name,h in pins.items()):
            raise ValueError('Admitted replay source changed')
    guard()
    from labenv.contact_cycle_observer_v1 import ASSETS, RecordedCycles, server
    if {name for name,_ in ASSETS.values()} != {str(p.relative_to(ROOT))for p in assets}:
        raise ValueError('Exact captured renderer asset membership required')
    cycles=RecordedCycles(ROOT,catalog)
    guard();cycles.guard()
    web=make_server(a.port,cycles,guard)
    (out/'service.json').write_text(json.dumps(dict(status='bound',port=a.port,read_only=True,
        source_sha256=pins,evidence_input_sha256=cycles.inputs,catalog_projection_sha256=hashlib.sha256(cycles.catalog_bytes).hexdigest(),
        model_calls=0,SDK_steps=0,renderer='responsive-recorded-contact-cycles-2',scope='Human-only exact recorded CPU replay; no instrument control or agent observation'),indent=2)+'\n')
    web.serve_forever()


if __name__=='__main__':main()

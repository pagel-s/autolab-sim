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


def main():
    watch_parent()
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--catalog',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--port',type=int,default=8812)
    a=parser.parse_args();out=a.output.resolve();catalog=a.catalog.resolve()
    if not out.is_relative_to(ROOT/'reports') or not catalog.is_relative_to(ROOT/'reports') or not 1024<=a.port<=65535:
        parser.error('Fresh reports output, explicit reports catalog and unprivileged port required')
    if 'labenv.contact_cycle_observer_v3' in sys.modules:
        raise ValueError('Fresh source capture must precede the replay module import')
    assets=[ROOT/'viewer/contact-cycle-v3.html',ROOT/'viewer/contact-cycle-v2.js',
        ROOT/'viewer/spatial.css',ROOT/'viewer/vendor/three-r128.min.js']
    sources=[Path(__file__),ROOT/'labenv/contact_cycle_observer_v3.py',ROOT/'labenv/owned_command.py',catalog,
        ROOT/'labenv/__init__.py',ROOT/'labenv/environment.py',ROOT/'labenv/scenario.py',*assets]
    captured={str(p.relative_to(ROOT)):p.read_bytes()for p in sources}
    pins={name:hashlib.sha256(raw).hexdigest()for name,raw in captured.items()}
    out.mkdir(parents=True,exist_ok=False)
    for name,raw in captured.items():
        target=out/'sources'/name;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(raw)
    def guard():
        if any(hashlib.sha256((ROOT/name).read_bytes()).hexdigest()!=h for name,h in pins.items()):
            raise ValueError('Admitted replay source changed')
    guard()
    from labenv.contact_cycle_observer_v3 import ASSETS, RecordedCycles, server
    if {name for name,_ in ASSETS.values()} != {str(p.relative_to(ROOT))for p in assets}:
        raise ValueError('Exact captured renderer asset membership required')
    cycles=RecordedCycles(ROOT,catalog)
    guard();cycles.guard()
    web=server(ROOT,a.port,cycles,guard)
    (out/'service.json').write_text(json.dumps(dict(status='bound',port=a.port,read_only=True,
        source_sha256=pins,evidence_input_sha256=cycles.inputs,catalog_projection_sha256=hashlib.sha256(cycles.catalog_bytes).hexdigest(),
        model_calls=0,SDK_steps=0,renderer='preserved-refusal-provenance-recorded-contact-cycles-4',scope='Human-only exact recorded CPU replay; no instrument control or agent observation'),indent=2)+'\n')
    web.serve_forever()


if __name__=='__main__':main()

"""Serve the versioned application/evidence front door without starting lab jobs."""
import argparse
from datetime import datetime,timezone
import hashlib
from http.server import ThreadingHTTPServer
import json
import os
from pathlib import Path
import signal
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from labenv.application_evidence_v1 import CONFIG,handler_for,load_catalog
from labenv.owned_command import watch_parent


def main():
    watch_parent()
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--port',type=int,default=8804)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    out=args.output.resolve()
    if not out.is_relative_to(ROOT/'reports'):
        parser.error('Owned report directory required')
    out.mkdir(parents=True,exist_ok=False)
    catalog=load_catalog(ROOT)
    routes={'/':('applications-v1.html','text/html; charset=utf-8'),
            '/applications-v1.css':('applications-v1.css','text/css; charset=utf-8'),
            '/applications-v1.js':('applications-v1.js','text/javascript; charset=utf-8')}
    assets={route:((ROOT/'viewer'/name).read_bytes(),mime)for route,(name,mime)in routes.items()}
    paths={Path(__file__).resolve(),ROOT/CONFIG,*(ROOT/'viewer'/name for name,mime in routes.values())}
    for module in list(sys.modules.values()):
        name=getattr(module,'__file__',None)
        if name:
            p=Path(name).resolve()
            if p.is_relative_to(ROOT)and not p.is_relative_to(ROOT/'vendor')and p.suffix=='.py':
                paths.add(p)
    hashes={}
    for path in sorted(paths):
        name=str(path.relative_to(ROOT));raw=path.read_bytes()
        target=out/'sources'/name;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(raw)
        hashes[name]=hashlib.sha256(raw).hexdigest()
    record=dict(status='starting',pid=os.getpid(),started_utc=datetime.now(timezone.utc).isoformat(),
        source_sha256=hashes,catalog_sha256=catalog['sha256'],read_only=True,
        physics_started=False,inference_started=False,scope=__doc__)
    def save():
        tmp=out/'runtime.tmp';tmp.write_text(json.dumps(record,indent=2)+'\n');tmp.replace(out/'runtime.json')
    def stop(*_):
        raise KeyboardInterrupt('Owned evidence observer retired')
    signal.signal(signal.SIGTERM,stop)
    save()
    try:
        with ThreadingHTTPServer(('127.0.0.1',args.port),handler_for(ROOT,catalog,assets))as server:
            record.update(status='ready',port=server.server_port);save()
            print('APPLICATION_EVIDENCE_READY',server.server_port,flush=True)
            server.serve_forever()
    finally:
        record.update(status='stopped',finished_utc=datetime.now(timezone.utc).isoformat(),
            sources_unchanged_at_shutdown=all(hashlib.sha256((ROOT/n).read_bytes()).hexdigest()==d for n,d in hashes.items()))
        save()


if __name__=='__main__':
    main()

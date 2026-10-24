"""Own a source-bound human observer for the actual native furnished laboratories."""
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
from labenv.owned_command import watch_parent
from labenv.native_manager_observer import handler_for
from labenv import room_observer


def main():
    watch_parent();p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--port',type=int,default=8803);p.add_argument('--output',type=Path,required=True)
    args=p.parse_args();out=args.output.resolve();out.mkdir(parents=True,exist_ok=False)
    routes={'/':('native-manager.html','text/html; charset=utf-8'),
            '/native-manager.js':('native-manager.js','text/javascript; charset=utf-8'),
            '/native-manager.css':('native-manager.css','text/css; charset=utf-8'),
            '/program-scene.js':('program-scene.js','text/javascript; charset=utf-8'),
            '/three.js':('vendor/three-r128.min.js','text/javascript; charset=utf-8'),
            '/three.LICENSE':('vendor/three.LICENSE','text/plain; charset=utf-8')}
    assets={key:((ROOT/'viewer'/name).read_bytes(),mime)for key,(name,mime)in routes.items()}
    paths={Path(__file__).resolve(),*(ROOT/'viewer'/name for name,_mime in routes.values())}
    # Capture every project module actually imported by this service, including
    # the CPU/USD exporter, rather than a hand-maintained partial dependency list.
    for module in list(sys.modules.values()):
        name=getattr(module,'__file__',None)
        if name:
            path=Path(name).resolve()
            if path.is_relative_to(ROOT)and not path.is_relative_to(ROOT/'vendor')and path.suffix=='.py':paths.add(path)
    hashes={}
    for path in sorted(paths):
        raw=path.read_bytes();name=str(path.relative_to(ROOT));target=out/'sources'/name
        target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(raw);hashes[name]=hashlib.sha256(raw).hexdigest()
    record=dict(status='starting',pid=os.getpid(),started_utc=datetime.now(timezone.utc).isoformat(),read_only=True,
                gpu_physics_started=False,inference_started=False,source_sha256=hashes,scope=__doc__)
    def save():
        tmp=out/'runtime.tmp';tmp.write_text(json.dumps(record,indent=2)+'\n');tmp.replace(out/'runtime.json')
    def stop(_signum,_frame):raise KeyboardInterrupt('Owned observer retired')
    signal.signal(signal.SIGTERM,stop);save()
    try:
        with ThreadingHTTPServer(('127.0.0.1',args.port),handler_for(ROOT,assets))as server:
            record.update(status='ready',port=server.server_port);save()
            print('NATIVE_MANAGER_OBSERVER_READY',server.server_port,flush=True);server.serve_forever()
    finally:
        record.update(status='stopped',finished_utc=datetime.now(timezone.utc).isoformat(),
            sources_unchanged_at_shutdown=all(hashlib.sha256((ROOT/name).read_bytes()).hexdigest()==sha for name,sha in hashes.items()))
        save()


if __name__=='__main__':main()

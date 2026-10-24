"""Own the read-only program/room console without starting physics or inference."""
import argparse
from datetime import datetime,timezone
import hashlib
from http.server import ThreadingHTTPServer
import json
import os
from pathlib import Path
import signal
import sys

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from labenv.owned_command import watch_parent
from labenv.native_program_observer import handler_for


def main():
    watch_parent();p=argparse.ArgumentParser(description=__doc__);p.add_argument('--port',type=int,default=8801);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    if not 0<=a.port<=65535:p.error('Loopback port required')
    out=a.output.resolve();out.mkdir(parents=True,exist_ok=False)
    paths=[Path(__file__),*(ROOT/'labenv'/name for name in('program_observer.py','program_observer_http.py','owned_command.py','observer_digest_cache.py','room_observer.py','room_pose_records.py','room_worlds.py','native_program_observer.py','quantized_cpu_inference.py')),
        *(ROOT/'viewer'/name for name in('programs.html','programs.js','program-evidence.js','program-scene.js','programs.css','programs-native.js'))]
    hashes={}
    for path in paths:
        raw=path.read_bytes();name=str(path.relative_to(ROOT));target=out/'sources'/name;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(raw);hashes[name]=hashlib.sha256(raw).hexdigest()
    report=dict(status='starting',started_utc=datetime.now(timezone.utc).isoformat(),pid=os.getpid(),read_only=True,gpu_physics_started=False,inference_started=False,source_sha256=hashes,scope=__doc__)
    def save():
        temp=out/'runtime.tmp';temp.write_text(json.dumps(report,indent=2)+'\n');temp.replace(out/'runtime.json')
    def stop(signum,frame):raise KeyboardInterrupt('Owned observer interrupted')
    signal.signal(signal.SIGTERM,stop);save()
    try:
        with ThreadingHTTPServer(('127.0.0.1',a.port),handler_for(ROOT))as server:
            report.update(status='ready',port=server.server_port);save();print('PROGRAM_OBSERVER_READY',server.server_port,flush=True);server.serve_forever()
    finally:
        report.update(status='stopped',finished_utc=datetime.now(timezone.utc).isoformat(),sources_unchanged_at_shutdown=all(hashlib.sha256((ROOT/name).read_bytes()).hexdigest()==sha for name,sha in hashes.items()));save()


if __name__=='__main__':main()

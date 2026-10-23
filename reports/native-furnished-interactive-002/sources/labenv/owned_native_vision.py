"""Owned pinned local Cosmos service sharing its native session's GPU lease."""
import hashlib
import json
import os
from pathlib import Path
import re
import signal
import socket
import subprocess
import time
from urllib.request import urlopen

ROOT=Path(__file__).resolve().parents[1]


class OwnedNativeVision:
    def __init__(self,output,lease,*,port=8790):
        self.output=Path(output).resolve();self.lease=lease;self.port=port
        checkpoint=ROOT/'reports/cosmos-native-checkpoint.json';raw=checkpoint.read_bytes();self.checkpoint=json.loads(raw)
        self.path=(ROOT/self.checkpoint['path']).resolve();self.model=self.checkpoint['model'];self.revision=self.checkpoint['revision']
        if (self.model!='nvidia/Cosmos3-Edge' or not re.fullmatch('[0-9a-f]{40}',self.revision)
                or not self.path.is_relative_to(ROOT/'.cache/models') or self.path.name!=self.revision
                or not self.path.is_dir()):raise ValueError('Declared cached native Cosmos checkpoint required; no download or fallback')
        self.process=None;self.log=None
        self.manifest=dict(status='not_started',model=self.model,revision=self.revision,path=str(self.path),
            checkpoint_sha256=hashlib.sha256(raw).hexdigest(),thinking=True,thought_token_cap=768,decoding='sampled',temperature=.6)
    def save(self):
        temp=self.output/'owner.tmp';temp.write_text(json.dumps(self.manifest,indent=2)+'\n');temp.replace(self.output/'owner.json')
    def start(self):
        with socket.socket() as probe:probe.setsockopt(socket.SOL_SOCKET,socket.SO_REUSEADDR,1);probe.bind(('127.0.0.1',self.port))
        self.output.mkdir(parents=True,exist_ok=False)
        command=[str(ROOT/'.venv-cosmos3/bin/python'),str(ROOT/'scripts/serve_native_visual_agent.py'),
            '--model-path',str(self.path),'--model-id',self.model,'--revision',self.revision,'--port',str(self.port),
            '--output',str(self.output/'service'),'--thinking','on','--thought-token-cap','768','--decoding','sampled']
        self.log=(self.output/'model.log').open('w')
        try:
            self.process=subprocess.Popen(command,cwd=ROOT,stdout=self.log,stderr=subprocess.STDOUT,start_new_session=True,**self.lease.child_options())
            self.manifest.update(status='starting',owned_pid=self.process.pid,command=command);self.save()
            deadline=time.monotonic()+240
            while True:
                if self.process.poll() is not None:raise RuntimeError('Owned Cosmos service exited during startup')
                try:
                    with urlopen(f'http://127.0.0.1:{self.port}/health',timeout=2) as response:health=json.load(response)
                    if health.get('model')!=self.model or health.get('revision')!=self.revision:raise RuntimeError('Native checkpoint identity mismatch')
                    if health.get('status')=='ready':break
                except OSError:pass
                if time.monotonic()>deadline:raise TimeoutError('Owned native vision startup deadline')
                time.sleep(.1)
            self.manifest.update(status='ready',health=health);self.save();return self
        except BaseException:self.close();raise
    def close(self):
        if self.process is not None:
            if self.process.poll() is None:
                os.killpg(self.process.pid,signal.SIGINT)
                try:self.process.wait(timeout=20)
                except subprocess.TimeoutExpired:os.killpg(self.process.pid,signal.SIGKILL);self.process.wait(timeout=5)
            self.manifest.update(status='stopped',shutdown=dict(pid=self.process.pid,stopped=self.process.poll() is not None,returncode=self.process.returncode));self.save()
        if self.log is not None:self.log.close();self.log=None
    def __enter__(self):return self.start()
    def __exit__(self,*args):self.close()

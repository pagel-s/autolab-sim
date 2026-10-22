"""Owned cached checkpoint service under an already acquired GPU lease."""
import json
import os
from pathlib import Path
import signal
import socket
import subprocess
import time
from urllib.request import urlopen
from scripts.run_native_session_agents import CHECKPOINTS

ROOT=Path(__file__).resolve().parents[1]


class OwnedLocalModel:
    def __init__(self,output,lease,*,checkpoint='4b',port=8790,thinking=False):
        if type(thinking)is not bool:raise ValueError('Explicit boolean thinking mode required')
        self.output=Path(output).resolve();self.lease=lease;self.port=port
        self.thinking=thinking
        self.model,name,self.revision=CHECKPOINTS[checkpoint]
        self.path=ROOT/f'.cache/models/models--Qwen--{name}/snapshots/{self.revision}'
        self.process=None;self.log=None;self.manifest=dict(status='not_started',model=self.model,revision=self.revision)
    def save(self):
        temp=self.output/'owner.tmp';temp.write_text(json.dumps(self.manifest,indent=2)+'\n');temp.replace(self.output/'owner.json')
    def start(self):
        if not self.path.is_dir():raise ValueError('Pinned local checkpoint unavailable; no download or fallback')
        if self.output.exists():raise ValueError('New owned service output required')
        with socket.socket() as probe:probe.setsockopt(socket.SOL_SOCKET,socket.SO_REUSEADDR,1);probe.bind(('127.0.0.1',self.port))
        self.output.mkdir(parents=True)
        command=[str(ROOT/'.venv-cosmos3/bin/python'),str(ROOT/'scripts/serve_local_quantized_agent.py'),
            '--model-path',str(self.path),'--model-id',self.model,'--revision',self.revision,
            '--port',str(self.port),'--output',str(self.output/'service'),'--max-output-tokens','2048'if self.thinking else'1024']
        if self.thinking:command+=['--thinking','--thought-token-cap','512']
        self.log=(self.output/'model.log').open('w')
        try:
            self.process=subprocess.Popen(command,cwd=ROOT,stdout=self.log,stderr=subprocess.STDOUT,start_new_session=True,**self.lease.child_options())
            self.manifest.update(status='starting',owned_pid=self.process.pid,command=command);self.save()
            deadline=time.monotonic()+240
            while True:
                if self.process.poll() is not None:raise RuntimeError('Owned cached model exited during startup')
                try:
                    with urlopen(f'http://127.0.0.1:{self.port}/health',timeout=2) as response:health=json.load(response)
                    if health.get('model')!=self.model or health.get('revision')!=self.revision:raise RuntimeError('Local checkpoint identity mismatch')
                    if self.thinking and (health.get('thinking')is not True or health.get('thought_token_cap')!=512 or health.get('max_output_tokens')!=2048):raise RuntimeError('Local reasoning deployment budget mismatch')
                    if health.get('status')=='ready':break
                except OSError:pass
                if time.monotonic()>deadline:raise TimeoutError('Owned local model startup timeout')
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

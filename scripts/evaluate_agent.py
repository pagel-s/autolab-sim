"""Evaluate an actual policy through HTTP; cannot access simulator truth."""
import argparse
import hashlib
import subprocess
import json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from agent_client import AgentClient
from labenv.agents import LocalLLM,QPolicy,rollout

def main():
 p=argparse.ArgumentParser();p.add_argument('--policy',choices=['llm','q'],required=True);p.add_argument('--url',default='http://127.0.0.1:8782');p.add_argument('--output',required=True);p.add_argument('--reset',action='store_true');a=p.parse_args()
 client=AgentClient(a.url)
 if a.reset:client.reset()
 if a.policy=='q':policy=QPolicy(json.loads((ROOT/'reports/skill-q/policy.json').read_text()))
 else:policy=LocalLLM(str(ROOT/'.cache/models/models--Qwen--Qwen2.5-1.5B-Instruct/snapshots/989aa7980e4cf806f80c7fef2b1adb7bc71aa306'))
 initial=client.observe()
 report=rollout(client,policy)
 report['initial_observation']=initial
 report['code_base_commit']=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip()
 report['client_files_sha256_at_finish']={str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in [ROOT/'labenv/agents.py',ROOT/'labenv/environment.py',ROOT/'labenv/biology_backend.py',ROOT/'labenv/isaac_backend.py']}
 if a.policy=='q':report['policy_sha256']=hashlib.sha256((ROOT/'reports/skill-q/policy.json').read_bytes()).hexdigest()
 report.update(policy=a.policy,metadata=getattr(policy,'metadata',{}),generations=getattr(policy,'generations',[]))
 out=Path(a.output);out.parent.mkdir(parents=True,exist_ok=True);out.write_text(json.dumps(report,indent=2)+'\n')
 print(json.dumps({k:v for k,v in report.items() if k not in ('trace','generations')},indent=2))
if __name__=='__main__':main()

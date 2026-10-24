"""Serve a chosen protocol mission on loopback; no Isaac/LLM is started."""
import argparse
from datetime import datetime,timezone
import json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from labenv.protocol_benchmark import LEVELS,make_case,MissionSession
from labenv.protocol_api import ProtocolAPI,action_schema
from labenv.http_api import serve


def main():
    p=argparse.ArgumentParser()
    p.add_argument('--domain',choices=['materials','biology'],default='materials')
    p.add_argument('--level',choices=LEVELS,default='operational_adaptation')
    p.add_argument('--split',choices=['development','evaluation'],default='development')
    p.add_argument('--port',type=int,default=8784)
    a=p.parse_args()
    case=make_case(a.domain,a.level,a.split)
    session=MissionSession(case);api=ProtocolAPI(session)
    out=ROOT/'reports/protocol-server'/datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
    out.mkdir(parents=True)
    (out/'case.json').write_text(json.dumps(case,indent=2)+'\n')
    episode=0
    def save():
        (out/f'episode-{episode:04d}.json').write_text(json.dumps(session.report(),indent=2)+'\n')
    def reset():
        nonlocal episode
        save();episode+=1
        result=api.reset();save();return result
    print('Protocol mission; operational_contract only. Evaluator reports are private.',flush=True)
    try:
        serve(api,reset,a.port,save,action_schema)
    finally:save()

if __name__=='__main__':main()

"""Run the Isaac agent API on loopback. Seed/fault are controlled by the harness."""
import argparse
import json
from datetime import datetime, timezone
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from labenv import LabEnvironment,load_scenario
from labenv.http_api import serve


def main():
    p=argparse.ArgumentParser()
    p.add_argument('--config',default=str(ROOT/'configs/materials.environment.json'))
    p.add_argument('--seed',type=int,default=101)
    p.add_argument('--fault',choices=['nominal','misaligned_load','identity_uncertain'],default='nominal')
    p.add_argument('--port',type=int,default=8782)
    args=p.parse_args()
    config=load_scenario(args.config)
    if config['samples'][0]['type'] == 'plate384_carrier':
        from labenv.biology_backend import BiologyBackend as IsaacBackend
    else:
        from labenv.isaac_backend import IsaacBackend
    env=LabEnvironment(config,IsaacBackend())
    directory=ROOT/'reports/agent-server'/datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
    directory.mkdir(parents=True,exist_ok=True)
    (directory/'configuration.json').write_text(json.dumps(config,indent=2)+'\n')
    episode_number=0
    def save():
        if episode_number:
            (directory/f'episode-{episode_number:04d}.json').write_text(json.dumps(env.evaluator_report(),indent=2,allow_nan=False)+'\n')
    def reset():
        nonlocal episode_number
        save()
        observation=env.reset(seed=args.seed,options={'fault':args.fault})
        episode_number+=1
        save()
        return observation
    try:
        reset();serve(env,reset,args.port,on_transition=save)
    finally:
        save();env.close()

if __name__=='__main__':main()

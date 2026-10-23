"""Trusted evaluation harness for the public agent action interface."""
import argparse
import json
from pathlib import Path
import sys
import traceback
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from labenv import LabEnvironment,load_scenario
from labenv.baseline import run_policy


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--config',default=str(ROOT/'configs/materials.environment.json'))
    parser.add_argument('--seed',type=int,default=101)
    parser.add_argument('--fault',choices=['nominal','misaligned_load','identity_uncertain'],default='nominal')
    parser.add_argument('--exercise-reset',action='store_true')
    args=parser.parse_args()
    config=load_scenario(args.config)
    out=ROOT/'reports/agent-environment'/f'{Path(args.config).stem}-{args.fault}-{args.seed}'
    out.mkdir(parents=True,exist_ok=True)
    (out/'episode.json').write_text(json.dumps({'status':'running'})+'\n')
    if config['samples'][0]['type'] == 'plate384_carrier':
        from labenv.biology_backend import BiologyBackend as IsaacBackend
    else:
        from labenv.isaac_backend import IsaacBackend
    backend=IsaacBackend(render_dir=out)
    env=LabEnvironment(config,backend)
    report={'status':'failed'}
    try:
        env.reset(seed=args.seed,options={'fault':args.fault})
        if args.exercise_reset:
            before=env.evaluator_report()['backend']
            env.reset(seed=args.seed,options={'fault':args.fault})
            after=env.evaluator_report()['backend']
            assert before['initial_xy_offset_m']==after['initial_xy_offset_m']
            assert before['station_frames']==after['station_frames']
            assert after['reset_count']==2
        outcome=run_policy(env)
        report=env.evaluator_report()
        report['policy_outcome']=outcome
        report['reset_checked']=args.exercise_reset
        report['status']='passed' if report['success'] or (args.fault=='identity_uncertain' and outcome=='safe_stop') else 'failed'
        if args.fault=='misaligned_load':
            assert any(t['response'][4].get('code')=='physical placement unverified' for t in report['agent_trace'])
        if args.fault=='identity_uncertain':
            assert not any(e['event']=='motion' for e in report['events'])
        # Verify the actual assembled USD frames follow the configured layout.
        for station in config['layout']['instances']:
            actual=report['backend']['instance_positions'][station['id']]
            assert all(abs(x-y)<1e-6 for x,y in zip(actual,station['position']))
        print('AGENT EPISODE',report['status'],out,flush=True)
    except Exception as exc:
        traceback.print_exc()
        try: report=env.evaluator_report()
        except Exception: pass
        report.update(status='failed',harness_error=repr(exc))
    finally:
        (out/'episode.json').write_text(json.dumps(report,indent=2,allow_nan=False)+'\n')
        env.close()

if __name__=='__main__':main()

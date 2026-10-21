"""Physically execute a source plate, then fresh surrogate-prepared repeat plates.

The controller requests repeats from released missing-replicate evidence. Each
repeat has a fresh physical episode and independent stochastic preparation ID.
No empirical replication claim: the endpoint surrogate is explicitly unvalidated.
"""
import argparse,gzip,hashlib,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT));sys.path.insert(0,str(ROOT/'scripts'))
from labenv import LabEnvironment,load_scenario
from labenv.biology_repeats import SimulatedRepeatPlate,analyze_independent_repeats
from recorded_biology_controls import ControlledPlate
from run_multi_episode import policy

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',type=Path,required=True);p.add_argument('--seed',type=int,default=1301);p.add_argument('--repeats',type=int,default=2);a=p.parse_args()
    if not 2<=a.repeats<=3:raise ValueError('Repeat budget must be 2..3')
    out=a.output;out.mkdir(parents=True,exist_ok=False)
    (out/'source.py').write_bytes(Path(__file__).read_bytes())
    (out/'biology_repeats.py').write_bytes((ROOT/'labenv/biology_repeats.py').read_bytes())
    source_dir=out/'source';source_dir.mkdir()
    source_hashes={}
    for name in ['labenv/biology_backend.py','labenv/isaac_backend.py','labenv/environment.py','labenv/scenario.py','scripts/workflow_runtime.py','scripts/run_multi_episode.py','scripts/recorded_biology_controls.py']:
        raw=(ROOT/name).read_bytes();(source_dir/Path(name).name).write_bytes(raw);source_hashes[name]=hashlib.sha256(raw).hexdigest()
    (out/'execution-source-manifest.json').write_text(json.dumps(source_hashes,indent=2)+'\n')
    c=load_scenario(ROOT/'configs/biology.evaluation.environment.json')
    c['samples']=c['samples'][:1];c['samples'][0]['id']='prepared-AB'
    c['providers']['read']=dict(kind='cell_free_controls',lysate='AB')
    c['device_downtime']={};c['max_actions']=60
    (out/'configuration.json').write_text(json.dumps(c,indent=2)+'\n')
    from labenv.biology_backend import BiologyBackend
    class RepeatBackend(BiologyBackend):
        preparation=None
        def result(self,sid,step,jid,device):
            if step=='read' and self.preparation is not None:
                return self.preparation.result(sid,jid)
            return super().result(sid,step,jid,device)
    backend=RepeatBackend(render_dir=out/'frames');env=LabEnvironment(c,backend)
    report=dict(status='running',scope=__doc__,episodes=[],repeat_requests=[],seed=a.seed,source_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest())
    try:
        source=ControlledPlate('AB')
        for index in range(a.repeats+1):
            if index:
                if not report['repeat_requests']:raise RuntimeError('No evidence-based repeat request')
                backend.preparation=SimulatedRepeatPlate(source,preparation_id=f'preparation-{a.seed}-{index}',seed=a.seed)
            env.reset(seed=a.seed+index);policy(env)
            episode=env.evaluator_report()
            if not episode['success']:raise RuntimeError('Physical repeat workflow incomplete')
            physical=episode['backend']
            if not physical.get('contact_monitor_enabled') or physical.get('collision_events') or physical.get('peak_unintended_contact_N',float('inf'))>1.:raise RuntimeError('Physical repeat contact qualification failed')
            released=[t['response'][-1]['result'] for t in episode['agent_trace'] if 'result' in t['response'][-1] and 'formulations' in t['response'][-1]['result']]
            if len(released)!=1:raise RuntimeError('Expected one acquired plate per preparation')
            result=released[0]
            if index==0:
                report['repeat_requests']=[r['id'] for r in result['formulations'] if sum(v['quality']=='reported' for v in r['readings'])<3]
            with gzip.open(out/f'episode-{index}.json.gz','wt') as f:json.dump(episode,f)
            (out/f'measurement-{index}.json').write_text(json.dumps(result,indent=2)+'\n')
            report['episodes'].append(dict(index=index,physical_success=True,preparation_id=result.get('preparation_id'),provenance=result['provenance'],measurement_sha256=hashlib.sha256(json.dumps(result['formulations'],sort_keys=True).encode()).hexdigest(),backend=episode.get('backend')))
            (out/'progress.json').write_text(json.dumps(report,indent=2)+'\n')
        repeats=report['episodes'][1:]
        if len({r['preparation_id'] for r in repeats})!=a.repeats or len({r['measurement_sha256'] for r in report['episodes']})!=a.repeats+1:raise RuntimeError('Repeat independence failed')
        analysis=analyze_independent_repeats([json.loads((out/f'measurement-{i}.json').read_text()) for i in range(1,a.repeats+1)])
        (out/'repeat-analysis.json').write_text(json.dumps(analysis,indent=2)+'\n')
        report['independent_preparations_analyzed']=a.repeats
        report['status']='passed'
    except Exception as exc:
        report.update(status='failed',error=repr(exc))
        try:
            with gzip.open(out/'failed-episode.json.gz','wt') as f:json.dump(env.evaluator_report(),f)
        except Exception as evidence_error:report['evidence_error']=repr(evidence_error)
    finally:
        (out/'progress.json').write_text(json.dumps(report,indent=2)+'\n')
        (out/'qualification.json').write_text(json.dumps(report,indent=2)+'\n');print(report['status'],flush=True);env.close()
    return 0 if report['status']=='passed' else 1
if __name__=='__main__':sys.exit(main())

"""Own one GPU lease across native Cosmos and a physical diagnostic workflow."""
import argparse,fcntl,json,os,signal,socket,subprocess,sys,time,urllib.request
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.qualify_parallel_facilities import gpu_memory
from scripts.audit_mobile_diagnostic import audit

def main():
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);p.add_argument('--port',type=int,default=8792);p.add_argument('--thinking',choices=['on','off'],default='on');p.add_argument('--lighting',choices=['original','soft_fill'],default='original');a=p.parse_args()
    if not 1024<=a.port<=65535:raise ValueError('Invalid local port')
    out=a.output.resolve();out.mkdir(parents=True,exist_ok=False);(out/'source.py').write_bytes(Path(__file__).read_bytes())
    checkpoint=json.loads((ROOT/'reports/cosmos-native-checkpoint.json').read_text())
    report=dict(status='waiting_for_gpu',checkpoint=checkpoint,thinking=a.thinking=='on',lighting=a.lighting,scope='Reference mobile routing; native camera-conditioned scientific diagnostic decisions; no model fallback')
    children=[];logs=[]
    def save():(out/'qualification.json').write_text(json.dumps(report,indent=2)+'\n')
    def stop(*args):raise KeyboardInterrupt('Owned qualification stopped')
    signal.signal(signal.SIGTERM,stop);save()
    with (ROOT/'reports/.lab-gpu-owner.lock').open('a') as lease:
        try:
            fcntl.flock(lease,fcntl.LOCK_EX)
            with socket.socket() as probe:probe.bind(('127.0.0.1',a.port))
            memory=gpu_memory();report['initial_memory']=memory
            if memory['free_mib']<13000:raise RuntimeError('Native model plus Isaac requires 13 GiB free headroom')
            command=[str(ROOT/'.venv-cosmos3/bin/python'),str(ROOT/'scripts/serve_native_visual_agent.py'),'--thinking',a.thinking,'--model-path',str(ROOT/checkpoint['path']),'--model-id',checkpoint['model'],'--revision',checkpoint['revision'],'--port',str(a.port),'--output',str(out/'model')]
            log=(out/'model.log').open('w');logs.append(log)
            model=subprocess.Popen(command,cwd=ROOT,stdout=log,stderr=subprocess.STDOUT,start_new_session=True,pass_fds=(lease.fileno(),));children.append(model)
            deadline=time.monotonic()+300
            while True:
                if model.poll() is not None:raise RuntimeError('Native model exited before readiness')
                if time.monotonic()>deadline:raise RuntimeError('Native model readiness timeout')
                try:
                    with urllib.request.urlopen(f'http://127.0.0.1:{a.port}/health',timeout=2) as response:health=json.load(response)
                    if health.get('model')!=checkpoint['model'] or health.get('revision')!=checkpoint['revision']:raise RuntimeError('Wrong service at model endpoint')
                    if health.get('status')=='ready':break
                except OSError:time.sleep(1)
            report['model_health']=health;report['loaded_memory']=gpu_memory()
            if report['loaded_memory']['free_mib']<4096:raise RuntimeError('Insufficient free VRAM for simulator')
            report['status']='running';save()
            command=[str(ROOT/'vendor/IsaacLab/.venv/bin/python'),str(ROOT/'scripts/qualify_mobile_base.py'),'--arm','--dock','--pickup','--scientific-process','--facility-scheduler','--measurement-diagnostic','--diagnostic-model-endpoint',f'http://127.0.0.1:{a.port}/v1','--diagnostic-lighting',a.lighting,'--diagnostic-model-token-cap','1536' if a.thinking=='on' else '512','--diagnostic-model',checkpoint['model'],'--diagnostic-model-revision',checkpoint['revision'],'--config',str(ROOT/'benchmarks/mobile-manipulation-v1.json'),'--station-network',str(ROOT/'configs/facilities/materials.physical-network-archive.json'),'--output',str(out/'world-0')]
            report['physical_command']=command
            log=(out/'physical.log').open('w');logs.append(log)
            physical=subprocess.Popen(command,cwd=ROOT,env={**os.environ,'OMNI_KIT_ACCEPT_EULA':'yes'},stdout=log,stderr=subprocess.STDOUT,start_new_session=True,pass_fds=(lease.fileno(),));children.append(physical)
            deadline=time.monotonic()+1800;report['memory_samples']=[]
            while physical.poll() is None:
                memory=gpu_memory();report['memory_samples'].append(memory)
                if memory['free_mib']<512:raise RuntimeError('GPU memory reserve exhausted')
                if time.monotonic()>deadline:raise RuntimeError('Physical workflow timeout')
                time.sleep(2)
            result=json.loads((out/'world-0/qualification.json').read_text());assessment=audit(result)
            (out/'world-0/diagnostic-audit.json').write_text(json.dumps(assessment,indent=2)+'\n')
            trace_path=out/'world-0/visual-diagnostic-trace.json'
            trace=json.loads(trace_path.read_text()) if trace_path.exists() else []
            report.update(status='passed' if assessment['status']=='passed' and trace else 'failed',physical_status=result['status'],audit=assessment,model_decisions=len(trace),physical_error=result.get('error'))
            if not trace:report['decision_error']='No valid model action recorded; inspect model/failed-calls.jsonl and physical error'
        except BaseException as exc:report.update(status='failed',error=repr(exc))
        finally:
            for child in reversed(children):
                if child.poll() is None:
                    os.killpg(child.pid,signal.SIGTERM)
                    try:child.wait(timeout=20)
                    except subprocess.TimeoutExpired:os.killpg(child.pid,signal.SIGKILL);child.wait()
            report['owned_services_stopped']=all(c.poll() is not None for c in children)
            for log in logs:log.close()
            save()
    print(report['status'],flush=True);return report['status']!='passed'
if __name__=='__main__':sys.exit(main())

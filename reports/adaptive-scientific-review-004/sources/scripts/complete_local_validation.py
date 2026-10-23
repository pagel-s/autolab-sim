"""Recover interrupted validation without overwriting or selecting away outcomes.

Own one model process, serialize physical jobs, and retain every attempt. The
continuation includes all seven unfinished case/condition pairs, not a subset
selected on scientific outcome. Completed original episodes remain unchanged.
"""
import argparse, hashlib, json, os, signal, subprocess, sys, time, urllib.request, fcntl
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
p = argparse.ArgumentParser(description=__doc__)
p.add_argument('--output', type=Path, required=True)
a = p.parse_args()
out = a.output.resolve(); out.mkdir(parents=True, exist_ok=False)
python = ROOT/'vendor/IsaacLab/.venv/bin/python'
old = ROOT/'reports/expansion/qwen14b-thinking-20261020-v1/status.json'
prior = json.loads(old.read_text())
sources = {str(x.relative_to(ROOT)): hashlib.sha256(x.read_bytes()).hexdigest()
           for x in [*ROOT.glob('labenv/*.py'), *ROOT.glob('scripts/*.py'),
                     *ROOT.glob('configs/**/*.json'), *ROOT.glob('benchmarks/*.json')]}
changed = [k for k,v in prior['runtime_source_sha256'].items() if sources.get(k)!=v]
if changed != ['labenv/environment.py']:
    raise RuntimeError('Unexpected change from interrupted study: '+str(changed))
# This continuation permits only the additive elastic readout allowlist change.
original = subprocess.check_output(['git','show','c9a59ac:labenv/environment.py'], cwd=ROOT).decode()
current = (ROOT/'labenv/environment.py').read_text()
addition = ", 'displacement_m', 'elastic_strain_energy_J', 'max_axial_strain', 'within_declared_small_strain_domain'"
if current.replace(addition, '') != original:
    raise RuntimeError('Environment change is not the declared additive measurement change')
if hashlib.sha256(original.encode()).hexdigest()!=prior['runtime_source_sha256']['labenv/environment.py']:
    raise RuntimeError('Original environment source does not match frozen study')
state = dict(status='running', started_at_utc=datetime.now(timezone.utc).isoformat(),
             source_sha256=sources, continuation_of=str(old.relative_to(ROOT)),
             declared_source_delta=changed, jobs=[],
             limitations=['Model service restarted after interruption; no bitwise reproducibility claim.',
                          'Additive elastic readout API change; recorded compression provider is unchanged.',
                          'Five original completed outcomes and seven continuation outcomes; interrupted attempt retained separately.'])
def save():
    tmp=out/'status.tmp';tmp.write_text(json.dumps(state,indent=2)+'\n');tmp.replace(out/'status.json')
def check_sources():
    if any(hashlib.sha256((ROOT/k).read_bytes()).hexdigest()!=v for k,v in sources.items()):
        raise RuntimeError('Frozen validation sources changed')
def run(name, command, timeout=7200):
    check_sources()
    job=dict(name=name,command=list(map(str,command)),status='running',started_at_utc=datetime.now(timezone.utc).isoformat())
    state['jobs'].append(job);save()
    with (out/(name+'.log')).open('w') as log:
        result=subprocess.run(command,cwd=ROOT,env={**os.environ,'OMNI_KIT_ACCEPT_EULA':'yes'},stdout=log,stderr=subprocess.STDOUT,timeout=timeout)
    job.update(returncode=result.returncode,status='completed' if result.returncode==0 else 'failed',finished_at_utc=datetime.now(timezone.utc).isoformat());save()
    if result.returncode:raise RuntimeError(name+' process failed; retained log and artifacts')
save();server=None;lock=None
try:
    run('operator-launcher',[sys.executable,ROOT/'scripts/run_lab_experiment.py','--scenario','materials','--run-id','lab-launcher-qualification-001'])
    lock=(ROOT/'reports/.lab-gpu-owner.lock').open('a');fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    revision='40c069824f4251a91eefaf281ebe4c544efd3e18'
    model='qwen3-14b-nf4-thinking';endpoint='http://127.0.0.1:8790/v1'
    serverout=ROOT/'reports/agent-14b-server-thinking-002'
    with (out/'model.log').open('w') as log:
        server=subprocess.Popen([ROOT/'.venv-cosmos3/bin/python','-u',ROOT/'scripts/serve_local_quantized_agent.py',
          '--thinking','--thought-token-cap','256','--model-id',model,'--revision',revision,
          '--model-path',ROOT/'.cache/models/models--Qwen--Qwen3-14B/snapshots'/revision,'--output',serverout],cwd=ROOT,stdout=log,stderr=subprocess.STDOUT)
    state['owned_model_pid']=server.pid;save()
    for _ in range(180):
        if server.poll() is not None:raise RuntimeError('Thinking model exited during startup')
        try:
            with urllib.request.urlopen('http://127.0.0.1:8790/health',timeout=2) as response:health=json.load(response)
            if health['status']=='ready' and health['model']==model:break
        except (OSError,ValueError):pass
        time.sleep(2)
    else:raise TimeoutError('Thinking model readiness timeout')
    state['deployment']=health;save()
    batches=[]
    for suffix in ('interrupted-shared-a','remaining-b'):
        batch='qwen14b-thinking-'+suffix+'-20261021-v1';batches.append(batch)
        run(batch,[sys.executable,ROOT/'scripts/run_expansion_batch.py',
                   '--model-endpoint',endpoint,'--remote-model',model,'--remote-model-revision',revision,
                   '--spec',ROOT/('benchmarks/full-cell-thinking-'+suffix+'-20261021.json'),
                   '--batch-id',batch,'--skip-qualifications'])
    comparisons=list(prior['comparisons'])
    for batch in batches:
        data=json.loads((ROOT/'reports/expansion'/batch/'status.json').read_text())
        comparisons.extend(data['comparisons'])
    expected={(c['id'],condition) for c in prior['spec']['cases'] for condition in prior['spec']['conditions']}
    keys=[(c['case'],c['condition']) for c in comparisons]
    if set(keys)!=expected or len(keys)!=len(expected):raise RuntimeError('Missing or duplicate comparison cases')
    combined=dict(status='completed',spec=prior['spec'],comparisons=comparisons,
                  constituent_batches=[str(old.relative_to(ROOT)),*[f'reports/expansion/{b}/status.json' for b in batches]],
                  limitations=state['limitations'],finished_at_utc=datetime.now(timezone.utc).isoformat())
    (out/'combined-comparison.json').write_text(json.dumps(combined,indent=2)+'\n')
    state['status']='completed'
except BaseException as exc:
    state.update(status='interrupted' if isinstance(exc,KeyboardInterrupt) else 'failed',error=repr(exc));raise
finally:
    if server is not None and server.poll() is None:
        server.send_signal(signal.SIGINT)
        try:server.wait(timeout=60)
        except subprocess.TimeoutExpired:state['shutdown_error']='Owned model still running: '+str(server.pid)
    state['finished_at_utc']=datetime.now(timezone.utc).isoformat();save()
    if lock is not None:lock.close()
    subprocess.run([sys.executable,ROOT/'scripts/check_lab_readiness.py'],cwd=ROOT,check=False)

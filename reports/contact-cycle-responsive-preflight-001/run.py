import subprocess,os,json,hashlib,ast
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];OUT=Path(__file__).resolve().parent
names=['scripts/serve_contact_cycles_v2.py','viewer/contact-cycle-v2.html','tests/test_contact_cycle_observer_v2.py','docs/contact-cycle-observer-v2.md']
pins={n:hashlib.sha256((ROOT/n).read_bytes()).hexdigest()for n in names}
for n in names:
 p=OUT/'sources'/n;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((ROOT/n).read_bytes())
 if n.endswith('.py'):ast.parse((ROOT/n).read_text())
env={**os.environ,'PYTHONNOUSERSITE':'1','PYTHONPATH':str(ROOT/'.cache/python-stability-001/bootstrap')+os.pathsep+str(ROOT/'vendor/IsaacLab/.venv/lib/python3.12/site-packages'),'CUDA_VISIBLE_DEVICES':'','OMP_NUM_THREADS':'2','OPENBLAS_NUM_THREADS':'2'}
x=subprocess.run([str(ROOT/'.cache/python-stability-001/install/bin/python3.12'),'-X','faulthandler','-m','unittest','discover','-s','tests','-p','test_contact_cycle_observer_v2.py','-v'],cwd=ROOT,env=env,capture_output=True,text=True)
(OUT/'stdout.txt').write_text(x.stdout);(OUT/'stderr.txt').write_text(x.stderr)
unchanged=all(hashlib.sha256((ROOT/n).read_bytes()).hexdigest()==h for n,h in pins.items());v=dict(status='passed'if x.returncode==0 and unchanged else'failed',returncode=x.returncode,source_sha256=pins,sources_unchanged=unchanged,SDK_steps=0,model_calls=0,scope='Responsive root access/guard composition fixture; actualarrayprojectionandglobalruntime qualification separate')
(OUT/'assessment.json').write_text(json.dumps(v,indent=2)+chr(10));print(v['status']);print(x.stderr);raise SystemExit(x.returncode)

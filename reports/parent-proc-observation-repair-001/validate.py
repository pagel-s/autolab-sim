import subprocess,json,os,hashlib
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];OUT=Path(__file__).resolve().parent
p=ROOT/'tests/test_parent_bound_binary.py';before=hashlib.sha256(p.read_bytes()).hexdigest()
env={**os.environ,'PYTHONNOUSERSITE':'1','PYTHONPATH':str(ROOT/'.cache/python-stability-001/bootstrap')+os.pathsep+str(ROOT/'vendor/IsaacLab/.venv/lib/python3.12/site-packages'),'CUDA_VISIBLE_DEVICES':'','OMP_NUM_THREADS':'2','OPENBLAS_NUM_THREADS':'2'}
cmd=[str(ROOT/'.cache/python-stability-001/install/bin/python3.12'),'-X','faulthandler','-m','unittest','discover','-s','tests','-p','test_parent_bound_binary.py','-v']
x=subprocess.run(cmd,cwd=ROOT,env=env,capture_output=True,text=True)
(OUT/'unittest-stdout.txt').write_text(x.stdout);(OUT/'unittest-stderr.txt').write_text(x.stderr)
v=dict(status='passed'if x.returncode==0 and before==hashlib.sha256(p.read_bytes()).hexdigest()else'failed',returncode=x.returncode,command=cmd,source_sha256=before,source_unchanged=before==hashlib.sha256(p.read_bytes()).hexdigest(),scope='Three actual isolated binary-parent lifecycle tests; no scientific job/SDK/model execution or suppression')
(OUT/'validation.json').write_text(json.dumps(v,indent=2)+chr(10));print(x.stderr);raise SystemExit(x.returncode)

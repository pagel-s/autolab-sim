from pathlib import Path
import subprocess,os,json,hashlib,ast
ROOT=Path(__file__).resolve().parents[2];OUT=Path(__file__).resolve().parent
names=['labenv/contact_cycle_observer_v1.py','scripts/serve_contact_cycles_v1.py','viewer/contact-cycle-v1.html','viewer/contact-cycle-v1.js','tests/test_contact_cycle_observer_v1.py','docs/contact-cycle-observer-v1.md','viewer/spatial.css','viewer/vendor/three-r128.min.js']
def hashes():return {n:hashlib.sha256((ROOT/n).read_bytes()).hexdigest()for n in names}
before=hashes()
for n in names:
 p=OUT/'sources'/n;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((ROOT/n).read_bytes())
for n in names:
 if n.endswith('.py'):ast.parse((ROOT/n).read_text())
node=subprocess.run(['/home/sebastian/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/bin/node','--check',str(ROOT/'viewer/contact-cycle-v1.js')],capture_output=True,text=True)
(OUT/'node-stdout.txt').write_text(node.stdout);(OUT/'node-stderr.txt').write_text(node.stderr)
env={**os.environ,'PYTHONNOUSERSITE':'1','PYTHONPATH':str(ROOT/'.cache/python-stability-001/bootstrap')+os.pathsep+str(ROOT/'vendor/IsaacLab/.venv/lib/python3.12/site-packages'),'CUDA_VISIBLE_DEVICES':'','OMP_NUM_THREADS':'2','OPENBLAS_NUM_THREADS':'2'}
result=subprocess.run([str(ROOT/'.cache/python-stability-001/install/bin/python3.12'),'-X','faulthandler','-m','unittest','discover','-s','tests','-p','test_contact_cycle_observer_v1.py','-v'],cwd=ROOT,env=env,capture_output=True,text=True)
(OUT/'unittest-stdout.txt').write_text(result.stdout);(OUT/'unittest-stderr.txt').write_text(result.stderr)
v=dict(status='passed'if result.returncode==node.returncode==0 and hashes()==before else'failed',test_returncode=result.returncode,node_syntax_returncode=node.returncode,source_sha256=before,sources_unchanged=hashes()==before,AST_checks=3,SDK_steps=0,model_calls=0,scope='Focused actual2160-step projection, negative assessment/source/path binding and localHTTP boundaries; no scientific/numerical qualification')
(OUT/'assessment.json').write_text(json.dumps(v,indent=2)+'\n');print(v['status']);print(result.stderr)
raise SystemExit(0 if v['status']=='passed'else 1)

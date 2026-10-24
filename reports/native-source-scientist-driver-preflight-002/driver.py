import hashlib,json,os,subprocess,time
from pathlib import Path
root=Path(__file__).resolve().parents[2];out=Path(__file__).resolve().parent
sources={name:hashlib.sha256((root/name).read_bytes()).hexdigest()for name in ('integrations/arena/qualify_native_source_scientist_v1.py','tests/test_native_source_scientist_driver_v1.py')}
rows=[]
for label,python in [('cpu','vendor/IsaacLab/.venv/bin/python'),('native','vendor/IsaacLab-Arena/.venv/bin/python')]:
 command=[str(root/python),'-X','faulthandler','-m','unittest','discover','-s','tests','-p','test_native_source_scientist_driver_v1.py','-v']
 start=time.monotonic();r=subprocess.run(command,cwd=root,env={**os.environ,'CUDA_VISIBLE_DEVICES':'','OMP_NUM_THREADS':'2','OPENBLAS_NUM_THREADS':'2'},stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
 (out/(label+'-unittest.txt')).write_bytes(r.stdout)
 rows.append(dict(runtime=label,command=command,returncode=r.returncode,seconds=time.monotonic()-start,stdout_sha256=hashlib.sha256(r.stdout).hexdigest()))
unchanged=all(hashlib.sha256((root/name).read_bytes()).hexdigest()==digest for name,digest in sources.items())
report=dict(status='passed'if unchanged and all(r['returncode']==0 for r in rows)else'failed',scope='Seven CPU-only driver admission/selection/ackclock fixture tests in each runtime; no native room, servicecall or fullsuitequalification',source_sha256=sources,sources_unchanged=unchanged,runtimes=rows,native_physics_qualified=False,actual_model_run_qualified=False,prior_test_fixture_failures=['attempt001 erroneousbindingfieldmass_kg;actualrecorded_mass_kg','secondfixtureexpectedacceptkindomitted retained requested_action'])
(out/'qualification.json').write_text(json.dumps(report,indent=2)+'\n')
raise SystemExit(0 if report['status']=='passed'else 1)

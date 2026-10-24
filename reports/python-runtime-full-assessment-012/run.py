import argparse,hashlib,json,os,subprocess,time
from collections import Counter
from datetime import datetime,timezone
from expectations import current_expectations,require
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];OUT=Path(__file__).resolve().parent
runtime=ROOT/'.cache/python-stability-001/install/bin/python3.12'
bootstrap=ROOT/'.cache/python-stability-001/bootstrap/sitecustomize.py'
packages=ROOT/'vendor/IsaacLab/.venv/lib/python3.12/site-packages'
command=[str(runtime),'-X','faulthandler',str(ROOT/'scripts/qualify_software_isolated_modules_v1.py'),'--output',str(ROOT/'reports/software-qualification-175')]
env={**os.environ,'PYTHONPATH':str(bootstrap.parent)+os.pathsep+str(packages),'CUDA_VISIBLE_DEVICES':'','OMP_NUM_THREADS':'2','OPENBLAS_NUM_THREADS':'2','PYTHONNOUSERSITE':'1','PYTHONDONTWRITEBYTECODE':'1'}
for k in ('PYTHONHOME','PYTHONMALLOC','AUTOLAB_OWNED_COMMAND_PARENT_PID'):env.pop(k,None)
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def snapshot(pid):
 proc=Path('/proc')/str(pid)
 a=(proc/'stat').read_text();argv=[x.decode()for x in(proc/'cmdline').read_bytes().split(b'\0')if x];cwd=str((proc/'cwd').resolve());b=(proc/'stat').read_text()
 af=a.rsplit(')',1)[1].split();bf=b.rsplit(')',1)[1].split()
 return dict(pid=pid,start_ticks=int(bf[19]),same_generation=int(af[19])==int(bf[19]),argv=argv,ppid=int(bf[1]),cwd=cwd,stat_before=a,stat_after=b)
parser=argparse.ArgumentParser(description="Once-only175 complete module-isolated software gate; no scientific execution")
parser.add_argument('--approval',type=Path,required=True)
args=parser.parse_args()
approval_path=args.approval.resolve()
require(approval_path.is_relative_to(ROOT/'reports'),"Reports-owned actual root approval required")
expected=current_expectations()
prepared_path=OUT/'expected-inventory.json'
require(json.loads(prepared_path.read_text())==expected,"Prepared/current source/module/prior-ID inventory differs")
approval=json.loads(approval_path.read_text())
require(approval['status']=='authorized_isolated_software175_once' and approval['automatic_retries_allowed'] is False
    and approval['SDK_calls']==approval['model_calls']==approval['native_jobs']==0,"Explicit once-only software175 root approval required")
require(approval['runner_sha256']==sha(Path(__file__)) and approval['planning_helper_sha256']==sha(OUT/'expectations.py')
    and approval['expected_inventory_sha256']==sha(prepared_path)
    and approval['prior_qualification']==expected['prior_qualification']
    and approval['qualification_output']=='reports/software-qualification-175'
    and approval['runtime_assessment_output']==str(OUT.relative_to(ROOT)),"Root approval does not bind exact175 runner/inventory/baseline")
require(approval['command']==command,"Root approval command differs")
require(datetime.fromisoformat(approval['utc']).tzinfo is not None and datetime.fromisoformat(approval['utc']) <= datetime.now(timezone.utc),"Actual root approval must precede launch")
require(type(approval['review_input_sha256']) is dict and bool(approval['review_input_sha256']),"Exact root-reviewed input pins required")
for name,digest in approval['review_input_sha256'].items():
 require(sha(ROOT/name)==digest,"Root-reviewed input changed: "+name)
if (OUT/'assessment.json').exists() or (ROOT/'reports/software-qualification-175').exists():raise SystemExit('Refusing repeated full-suite invocation')
record=dict(schema_version='isolated-runtime-full-suite-1',status='prepared',command=command,runtime_sha256=sha(runtime),bootstrap_path=str(bootstrap.relative_to(ROOT)),bootstrap_sha256=sha(bootstrap),package_root=str(packages),build='reports/python-stability-build-003/build.json',runtime_comparison='reports/python-runtime-comparison-001/comparison.json',qualification_mode='fresh_process_per_test_module_v1',long_lived_runtime_stability_established=False,environment={k:env[k]for k in ('PYTHONPATH','CUDA_VISIBLE_DEVICES','OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','PYTHONNOUSERSITE','PYTHONDONTWRITEBYTECODE')},installed_runtime_modified=False,queued_jobs_modified=False,root_cause_identified=False,repair_established=False,started_unix=time.time())
record['runner_generation']=snapshot(os.getpid())
record['root_approval_path']=str(approval_path.relative_to(ROOT));record['root_approval_sha256']=sha(approval_path)
record['expected_inventory_sha256']=sha(prepared_path);record['prior174_test_count']=expected['prior_test_count']
def save():
 t=OUT/'assessment.tmp';t.write_text(json.dumps(record,indent=2)+'\n');t.replace(OUT/'assessment.json')
save()
meta_code="import sys,sysconfig,json,numpy; print(json.dumps(dict(executable=sys.executable,version=sys.version,numpy=numpy.__version__,numpy_path=numpy.__file__,config={k:sysconfig.get_config_var(k)for k in ('CONFIG_ARGS','CC','CFLAGS','LDFLAGS')},sys_path=sys.path)))"
meta=subprocess.run([str(runtime),'-c',meta_code],cwd=ROOT,env=env,capture_output=True,text=True)
(OUT/'metadata-stdout.txt').write_text(meta.stdout);(OUT/'metadata-stderr.txt').write_text(meta.stderr)
record['metadata_returncode']=meta.returncode
if meta.returncode:record['status']='refused_metadata';save();raise SystemExit(1)
record['runtime_metadata']=json.loads(meta.stdout)
with(OUT/'stdout-stderr.log').open('w')as stream:
 p=subprocess.Popen(command,cwd=ROOT,env=env,stdout=stream,stderr=subprocess.STDOUT,stdin=subprocess.DEVNULL,start_new_session=True)
 record.update(status='running',pid=p.pid);save();descriptor=os.pidfd_open(p.pid)
 try:
  while p.poll() is None:
   if 'supervisor_preterminal' not in record:
    try:
     s=snapshot(p.pid)
     if s['argv']==command and s['same_generation'] and s['ppid']==os.getpid() and s['cwd']==str(ROOT):record['supervisor_preterminal']=s;save()
    except OSError:pass
   owner=ROOT/'reports/software-qualification-175/worker/owner.json'
   if 'worker_preterminal' not in record and owner.exists():
    try:
     w=json.loads(owner.read_text());s=snapshot(w['owned_pid'])
     if s['same_generation'] and s['start_ticks']==w['owned_start_ticks'] and s['ppid']==p.pid and s['argv']==w['command'] and s['cwd']==str(ROOT):record['worker_preterminal']=s;save()
    except (OSError,KeyError,ValueError):pass
   time.sleep(.01)
  code=p.wait()
 finally:os.close(descriptor)
record.update(status='exited',returncode=code,termination_signal=-code if code<0 else None,finished_unix=time.time(),stopped=True)
qualification=ROOT/'reports/software-qualification-175/qualification.json'
if qualification.exists():
 q=json.loads(qualification.read_text());record['software_result']={k:v for k,v in q.items()if k not in ('source_sha256','supervision')}
 record['source_snapshot_sha256']=sha(ROOT/'reports/software-qualification-175/source-snapshot.json')
record['prior174_and_current_membership_coverage_passed']=False
if qualification.exists():
 record['prior174_and_current_membership_coverage_passed']=(q.get('module_inventory')==expected['module_inventory']
  and Counter(q.get('test_ids',[]))==Counter(expected['expected_test_ids'])
  and q.get('test_count')==expected['expected_test_count']
  and q.get('source_sha256')==expected['source_sha256'] and current_expectations()==expected)
record['isolated_runtime_suite_passed']=(code==0 and record.get('software_result',{}).get('status')=='passed'
 and record['prior174_and_current_membership_coverage_passed'])
save();result=record.get('software_result',{});print(json.dumps({k:record.get(k) for k in ('status','returncode','isolated_runtime_suite_passed','root_cause_identified','repair_established')}|{k:result.get(k) for k in ('test_count','failures','errors','skipped','expected_module_workers','completed_module_workers')}),flush=True)
raise SystemExit(0 if record['isolated_runtime_suite_passed'] else 1)

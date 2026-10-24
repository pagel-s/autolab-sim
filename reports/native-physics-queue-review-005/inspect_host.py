"""Read-only bounded host/queue observation; changes reports only."""
from datetime import datetime,timezone
from pathlib import Path
import hashlib,json,os,subprocess,time
ROOT=Path(__file__).resolve().parents[2];OUT=Path(__file__).resolve().parent
owners=['078','079','113','116','124'];pins={}
def read_json(path):
 raw=Path(path).read_bytes();pins[str(Path(path).relative_to(ROOT))]=hashlib.sha256(raw).hexdigest();return json.loads(raw)
def stat(pid):
 raw=Path(f'/proc/{pid}/stat').read_text();tail=raw[raw.rfind(')')+2:].split()
 return dict(pid=int(raw[:raw.find('(')].strip()),state=tail[0],ppid=int(tail[1]),start_ticks=int(tail[19]),utime_ticks=int(tail[11]),stime_ticks=int(tail[12]),raw=raw)
def observed(pid,expected_start=None,expected_command=None,expected_parent=None):
 try:
  before=stat(pid);argv=Path(f'/proc/{pid}/cmdline').read_bytes().rstrip(b'\x00').decode().split('\x00');cwd=os.readlink(f'/proc/{pid}/cwd');wchan=Path(f'/proc/{pid}/wchan').read_text();after=stat(pid)
  valid=before['pid']==after['pid']==pid and before['start_ticks']==after['start_ticks'] and after['state']not in ('Z','X')
  if expected_start is not None:valid &= before['start_ticks']==expected_start
  if expected_command is not None:valid &= argv==expected_command
  if expected_parent is not None:valid &= before['ppid']==after['ppid']==expected_parent
  return dict(present=True,identity_matches=bool(valid),stat_before=before,stat_after=after,argv=argv,cwd=cwd,wchan=wchan,expected_start_ticks=expected_start,expected_command=expected_command,expected_parent=expected_parent)
 except (OSError,ValueError)as e:return dict(present=False,identity_matches=False,error=repr(e),pid=pid)
def checkpoint():
 now=datetime.now(timezone.utc).isoformat();records={};targets=[]
 for owner in owners:
  base=ROOT/f'reports/development-owned-qualification-{owner}';launch=read_json(base/'launch.json');job=launch['jobs'][0];row=read_json(base/'command/owner.json')
  chain=[dict(kind='outer_supervisor',observation=observed(job['pid'],job['start_ticks'],job['command'])),
         dict(kind='owned_child',owner_record=row,observation=observed(row['owned_pid'],row['owned_start_ticks'],row['command'],job['pid']))]
  if owner=='078':
   for name in ['reports/development-owned-qualification-078/barrier/child/owner.json','reports/mpm-gs-convergence-003/matrix-worker/owner.json']:
    r=read_json(ROOT/name);chain.append(dict(kind=name,owner_record=r,observation=observed(r['owned_pid'],r['owned_start_ticks'],r['command'],r['coordinator_pid'])))
  if owner=='116':
   r=read_json(ROOT/'reports/native-boundary-lifecycle-003/worker/owner.json');chain.append(dict(kind='native_worker',owner_record=r,observation=observed(r['owned_pid'],r['owned_start_ticks'],r['command'],r['coordinator_pid'])))
  records[owner]=chain
 lock=ROOT/'reports/.lab-gpu-owner.lock';st=lock.stat();identity=f'{os.major(st.st_dev):02x}:{os.minor(st.st_dev):02x}:{st.st_ino}'
 lines=[line for line in Path('/proc/locks').read_text().splitlines() if identity in line]
 gpu=subprocess.run(['nvidia-smi','--query-compute-apps=pid,used_memory','--format=csv,noheader,nounits'],capture_output=True,text=True)
 cases={}
 matrix=ROOT/'reports/mpm-gs-convergence-003/matrix'
 for name in ['baseline','half-timestep','refined-particles']:
  folder=matrix/name;row=dict(folder_exists=folder.exists())
  process=folder/'process.json'
  if process.exists():
   value=read_json(process);row.update(process_sha256=pins[str(process.relative_to(ROOT))],process_bytes=process.stat().st_size,process_status=value.get('status'),process_keys=list(value))
   for key in ['dt_s','steps','total_steps','time_s','wall_time_s','runtime','solver_options','numerically_qualified','error']:
    if key in value:row[key]=value[key]
  diag=folder/'solver-diagnostics.jsonl'
  if diag.exists():
   raw=diag.read_bytes();complete=raw.splitlines();parsed=[];errors=[]
   for i,line in enumerate(complete):
    try:parsed.append(json.loads(line))
    except (ValueError,TypeError)as e:errors.append(dict(line=i,error=repr(e)))
   row.update(diagnostics=dict(sha256=hashlib.sha256(raw).hexdigest(),bytes=len(raw),mtime_ns=diag.stat().st_mtime_ns,complete_rows=len(parsed),parse_errors=errors,first=parsed[0]if parsed else None,last=parsed[-1]if parsed else None))
  row['snapshots']=[p.name for p in folder.glob('world-*-step-*.json')];cases[name]=row
 scope={}
 for label,name in [('MPM_matrix','reports/mpm-gs-convergence-003/matrix/qualification.json'),('corrected_contact','reports/native-contact-acquisition-probe-001/progress.json'),('source_dependency','reports/native-published-source-workflow-001/dependency.json')]:
  path=ROOT/name
  if path.exists():
   value=read_json(path);scope[label]={k:value.get(k)for k in ['status','active_case','stage','physics_started','run_state','numerical_assessment','protocol_profiles','cases','qualified_protocol_ids','candidate_protocol_ids','pid','start_ticks']if k in value}
 return dict(observed_utc=now,generations=records,gpu_lock_inode=identity,kernel_lock_entries=lines,nvidia_smi=dict(returncode=gpu.returncode,stdout=gpu.stdout,stderr=gpu.stderr),cases=cases,scope=scope)
a=checkpoint();(OUT/'host-observation-0.json').write_text(json.dumps(a,indent=2)+'\n');time.sleep(5)
b=checkpoint();(OUT/'host-observation-1.json').write_text(json.dumps(b,indent=2)+'\n')
(OUT/'host-observation-manifest.json').write_text(json.dumps(dict(schema_version='native-physics-queue-pointtime-1',source_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),recorded_input_sha256=pins,scope='Read-only actual host process generations/kernel lock/GPU processes and bounded mutable progress snapshots; no ownership or source changes.'),indent=2)+'\n')
print(a['observed_utc'],b['observed_utc'])
for key,chain in b['generations'].items():print(key,[(x['kind'],x['observation']['identity_matches'],x['observation'].get('wchan'))for x in chain])
print('GPU',b['kernel_lock_entries'],b['nvidia_smi']['stdout'])
for key,value in b['cases'].items():print(key,value.get('process_status'),value.get('diagnostics',{}).get('complete_rows'),value.get('diagnostics',{}).get('last'))

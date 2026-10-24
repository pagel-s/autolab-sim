import hashlib,json,os,subprocess,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];OUT=Path(__file__).resolve().parent
interpreters=[('installed',ROOT/'vendor/IsaacLab/.venv/bin/python'),('isolated_gcc',ROOT/'.cache/python-stability-001/install/bin/python3.12')]
plan=dict(schema_version='python-build-comparison-1',predeclared_repetitions=dict(default_allocator=12,debug_allocator=4),cases='Exact10-sourceprefix assessment tests; same project source and old CPU site packages',hypothesis='Compare runtime builds, not an isolated compiler/BOLT causal test',no_global_runtime_or_job_mutation=True)
(OUT/'design.json').write_text(json.dumps(plan,indent=2)+'\n');rows=[]
for allocator,n in [('default',12),('debug',4)]:
 for i in range(n):
  for label,python in interpreters:
   folder=OUT/(label+'-'+allocator+'-'+str(i).zfill(2));folder.mkdir(exist_ok=False)
   command=[str(python),'-X','faulthandler','-S','-u',str(OUT/'worker.py'),str(folder)]
   env={**os.environ,'PYTHONPATH':'','CUDA_VISIBLE_DEVICES':'','OMP_NUM_THREADS':'2','OPENBLAS_NUM_THREADS':'2'}
   for key in('PYTHONHOME','PYTHONMALLOC','AUTOLAB_OWNED_COMMAND_PARENT_PID'):env.pop(key,None)
   if allocator=='debug':env['PYTHONMALLOC']='debug'
   row=dict(runtime=label,allocator=allocator,index=i,command=command,started_unix=time.time(),status='starting')
   with(folder/'stdout-stderr.log').open('wb')as stream:
    p=subprocess.Popen(command,cwd=ROOT,env=env,stdout=stream,stderr=subprocess.STDOUT,stdin=subprocess.DEVNULL,start_new_session=True)
    row['pid']=p.pid
    try:
     proc=Path('/proc')/str(p.pid);a=(proc/'stat').read_text();argv=[x.decode()for x in(proc/'cmdline').read_bytes().split(b'\0')if x];b=(proc/'stat').read_text();fields=b.rsplit(')',1)[1].split()
     row['preterminal']=dict(pid=p.pid,start_ticks=int(fields[19]),argv=argv,ppid=int(fields[1]),cwd=str((proc/'cwd').resolve()),stat_before=a,stat_after=b)
    except OSError as e:row['observation_error']=repr(e)
    code=p.wait()
   row.update(status='exited',returncode=code,termination_signal=-code if code<0 else None,finished_unix=time.time(),stopped=True)
   if(folder/'result.json').exists():row['test_result']=json.loads((folder/'result.json').read_text())
   (folder/'owner.json').write_text(json.dumps(row,indent=2)+'\n');rows.append(row)
   summary=dict(status='running'if len(rows)<32 else'completed_diagnostic',design=plan,workers=rows,root_cause_identified=False,repair_established=False,full_software_qualified=False)
   (OUT/'comparison.json').write_text(json.dumps(summary,indent=2)+'\n')
print({name:{mode:[r['returncode']for r in rows if r['runtime']==name and r['allocator']==mode]for mode in('default','debug')}for name,_ in interpreters},flush=True)

"""One predeclared owned CPU run plus durable read-only host witnessing.

Reports-only launcher. It never imports a test, model, Newton, Warp or app module;
never sends signals, retries, mutates held sources or touches the GPU queue.
The actual scientific process uses the existing standard owned-command wrapper.
"""
from pathlib import Path
from datetime import datetime,timezone
import argparse,hashlib,json,os,subprocess,sys,time
ROOT=Path(__file__).resolve().parents[2]
MATRIX=False
OWNER=ROOT/'reports/development-owned-qualification-144'
OUTPUT=ROOT/'reports/native-contact-construction-cpu-001'
ENTRY=ROOT/'scripts/probe_native_contact_construction_cpu_v3.py'
PYTHON=ROOT/'.cache/python-stability-001/install/bin/python3.12'
PROFILES=((64,96),(64,192),(128,96),(128,192))
ENVIRONMENT={'CUDA_VISIBLE_DEVICES':'','PYTHONNOUSERSITE':'1','PYTHONPATH':str(ROOT/'integrations/contact_cpu_bootstrap_v1'),'OMP_NUM_THREADS':'2','OPENBLAS_NUM_THREADS':'2','MKL_NUM_THREADS':'2'}
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
now=lambda:datetime.now(timezone.utc).isoformat()
def save(path,value):
    path=Path(path);temp=path.with_suffix('.tmp');temp.write_text(json.dumps(value,indent=2,allow_nan=False)+'\n');temp.replace(path)
def read(path):return json.loads(Path(path).read_text())
def active(pid,ticks):
    p=Path('/proc')/str(pid)
    try:
        raw=(p/'stat').read_text();fields=raw.rsplit(')',1)[1].split()
        return {'pid':pid,'recorded_start_ticks':ticks,'proc_exists':True,'stat':raw,'same_generation_running':int(fields[19])==ticks and fields[0] not in ('Z','X','x')}
    except (FileNotFoundError,ProcessLookupError):
        return {'pid':pid,'recorded_start_ticks':ticks,'proc_exists':False,'same_generation_running':False}
def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--approval',type=Path,required=True);parser.add_argument('--metadata-preflight',type=Path,required=True);args=parser.parse_args()
    assert not OWNER.exists() and not OUTPUT.exists(),'Owned attempt must be fresh; no retries'
    assert args.approval.resolve().is_relative_to(ROOT/'reports') and args.metadata_preflight.resolve().is_relative_to(ROOT/'reports')
    approval=read(args.approval);preflight=read(args.metadata_preflight);gatepath=ROOT/'reports/software-qualification-172/qualification.json';gate=read(gatepath)
    assert approval['status'].startswith('authorized_') and approval['owner']==str(OWNER.relative_to(ROOT)) and approval['output']==str(OUTPUT.relative_to(ROOT))
    assert approval['max_SDK_calls']==(2160 if MATRIX else 0) and approval['no_automatic_retries'] is True and approval['no_GPU_or_queue_intervention'] is True
    assert approval['source_sha256'][str(Path(__file__).resolve().relative_to(ROOT))]==sha(__file__),'Root must approve these exact launch/witness bytes'
    assert all(sha(ROOT/name)==value for name,value in approval['source_sha256'].items())
    assert all(sha(ROOT/name)==value for name,value in approval['input_sha256'].items())
    assert preflight['status']=='passed_actual_admission_metadata_only' and preflight['SDK_calls']==preflight['worker_processes_started']==0
    assert preflight['software_gate']=='reports/software-qualification-172/qualification.json' and preflight['software_gate_sha256']==sha(gatepath)
    assert gate['status']=='passed' and gate['qualification_mode']=='fresh_process_per_test_module_v1' and gate['production_scope'] is True and gate['production_full_suite_qualified'] is True
    assert gate['failures']==gate['errors']==gate['skipped']==0 and gate['sources_unchanged_during_run'] is True
    assert gate['supervision']['status']=='exited' and gate['supervision']['returncode']==0 and gate['supervision']['stopped'] is True
    assert not any(gate['supervision'].get(k) for k in ('termination_signal','interruption_signal','forced_kill'))
    assert all(sha(ROOT/name)==value for name,value in gate['source_sha256'].items())
    OWNER.mkdir(parents=True,exist_ok=False)
    owncommand=[str(PYTHON),'-X','faulthandler','-u',str(ENTRY),'--output',str(OUTPUT)]
    outer=[str(PYTHON),'-X','faulthandler','-u',str(ROOT/'scripts/run_owned_command.py'),'--output',str(OWNER/'command'),'--cwd',str(ROOT),'--',*owncommand]
    created=now();record={'schema_version':'native-contact-v3-owned-launch-1','jobs':[],'output':str(OUTPUT),'environment':ENVIRONMENT,'created_utc':created,'observer_pid':os.getpid(),'observer_start_ticks':int(Path('/proc/self/stat').read_text().rsplit(')',1)[1].split()[19]),'observer_source_sha256':sha(__file__),'root_approval_path':str(args.approval.resolve().relative_to(ROOT)),'root_approval_sha256':sha(args.approval),'metadata_preflight_path':str(args.metadata_preflight.resolve().relative_to(ROOT)),'metadata_preflight_sha256':sha(args.metadata_preflight),'software_gate_sha256':sha(gatepath),'scope':'One exact approved constructor/matrix. Read-only durable host witness; no SDK observation, signals, retry, GPU or queue interaction.'}
    save(OWNER/'prelaunch.json',record)
    environment={**os.environ,**ENVIRONMENT,'AUTOLAB_OWNED_COMMAND_PARENT_PID':str(os.getpid())}
    for key in ('PYTHONHOME','PYTHONMALLOC'):environment.pop(key,None)
    known={};positive=set();frames=[];errors=[];start=time.monotonic()
    def capture(role,identity,records):
        pid,ticks,command,parent=identity;proc=Path('/proc')/str(pid);begin=now()
        try:
            before=(proc/'stat').read_text();a=before.rsplit(')',1)[1].split();argv=[x.decode() for x in (proc/'cmdline').read_bytes().split(b'\0') if x]
            cwd=str((proc/'cwd').resolve());exe=str((proc/'exe').resolve());maps=(proc/'maps').read_text();env={}
            for field in (proc/'environ').read_bytes().split(b'\0'):
                key,sep,value=field.partition(b'=');name=key.decode(errors='replace')
                if name in ENVIRONMENT:env[name]=value.decode()
            after=(proc/'stat').read_text();b=after.rsplit(')',1)[1].split()
            assert int(a[19])==int(b[19])==ticks and a[0] not in ('Z','X','x') and b[0] not in ('Z','X','x')
            assert argv==command and cwd==str(ROOT) and int(a[1])==int(b[1])==parent
            assert env==ENVIRONMENT
            value={'role':role,'pid':pid,'start_ticks':ticks,'stat_before':before,'stat_after':after,'argv':argv,'cwd':cwd,'executable':exe,'executable_sha256':sha(exe),'maps':maps,'environment':env,'observed_utc_start':begin,'observed_utc_end':now()}
            positive.add(role)
        except (OSError,ValueError,AssertionError) as exc:
            value={'role':role,'pid':pid,'start_ticks':ticks,'error':repr(exc),'observed_utc_start':begin,'observed_utc_end':now()}
        path=OWNER/f'preterminal-{len(frames):05d}-{role}.json';save(path,{'reviewer_host_pid':os.getpid(),'observed_utc':now(),'observer_source_sha256':sha(__file__),'owner_records':records,'processes':[value]});frames.append(str(path.relative_to(ROOT)))
        return 'error' not in value
    with (OWNER/'outer.log').open('w') as stream:
        process=subprocess.Popen(outer,cwd=ROOT,env=environment,stdin=subprocess.DEVNULL,stdout=stream,stderr=subprocess.STDOUT,start_new_session=True)
        ticks=int(Path(f'/proc/{process.pid}/stat').read_text().rsplit(')',1)[1].split()[19]);known['outer']=(process.pid,ticks,outer,os.getpid());record['jobs']=[{'pid':process.pid,'start_ticks':ticks,'command':outer}];save(OWNER/'launch.json',record)
        print(json.dumps({'status':'launched_once','pid':process.pid,'start_ticks':ticks,'owner':str(OWNER.relative_to(ROOT))}),flush=True)
        capture('outer',known['outer'],{})
        while process.poll() is None:
            records={};life=None
            try:
                life=read(OWNER/'command/owner.json');records[str((OWNER/'command/owner.json').relative_to(ROOT))]=life
                if type(life.get('owned_pid')) is int and type(life.get('owned_start_ticks')) is int:
                    assert life['command']==owncommand and life['coordinator_pid']==process.pid
                    known['coordinator']=(life['owned_pid'],life['owned_start_ticks'],owncommand,process.pid)
                if MATRIX:
                    for s,i in PROFILES:
                        label=f'substeps-{s}-iterations-{i}';path=OUTPUT/('owner-'+label)/'owner.json'
                        if not path.exists():continue
                        row=read(path);records[str(path.relative_to(ROOT))]=row
                        expected=[str(PYTHON),'-X','faulthandler','-u',str(ENTRY),'--output',str(OUTPUT/label),'--substeps',str(s),'--iterations',str(i),'--captured-input',str(OUTPUT)]
                        assert row['command']==expected and row['coordinator_pid']==known['coordinator'][0]
                        if type(row.get('owned_pid')) is int and type(row.get('owned_start_ticks')) is int:known[label]=(row['owned_pid'],row['owned_start_ticks'],expected,known['coordinator'][0])
                # Poll durably, retaining the first genuine frame per generation.
                # Fresh core frames at each new worker give later in-lifetime proof
                # without dumping identical megabytes of process maps every second.
                for role,identity in list(known.items()):
                    if role not in positive:
                        if capture(role,identity,records) and role not in ('outer','coordinator'):
                            for core in ('outer','coordinator'):
                                capture(core,known[core],records)
                            print('witnessed',role,identity[0],flush=True)
            except (OSError,KeyError,ValueError,AssertionError) as exc:
                errors.append({'observed_utc':now(),'error':repr(exc)})
            time.sleep(.01 if time.monotonic()-start<2. else .25)
        code=process.wait()
    post={'reviewer_host_pid':os.getpid(),'observed_utc':now(),'processes':[active(pid,ticks) for pid,ticks,command,parent in known.values()]};save(OWNER/'postterminal-host.json',post)
    manifest={'preterminal_paths':frames,'postterminal_path':str((OWNER/'postterminal-host.json').relative_to(ROOT))};save(OWNER/'host-observations.json',manifest)
    expected_roles={'outer','coordinator'}|({f'substeps-{s}-iterations-{i}' for s,i in PROFILES} if MATRIX else set())
    summary={'status':'completed_readonly_host_observation','finished_utc':now(),'outer_returncode':code,'known_roles':sorted(known),'positive_roles':sorted(positive),'missing_positive_roles':sorted(expected_roles-positive),'all_expected_generations_observed':positive==expected_roles,'all_known_generations_inactive':all(not v['same_generation_running'] for v in post['processes']),'observation_errors':errors,'SDK_modules_loaded':[n for n in sys.modules if n=='warp' or n.startswith('warp.') or n=='newton' or n.startswith('newton.')],'SDK_calls':0,'model_calls':0,'signals_sent':0,'automatic_retries':0,'observer_source_sha256':sha(__file__),'host_observation_manifest_sha256':sha(OWNER/'host-observations.json'),'qualification':False}
    save(OWNER/'host-monitor-summary.json',summary);print(json.dumps(summary),flush=True)
    return 0 if code==0 and positive==expected_roles and summary['all_known_generations_inactive'] else 1
if __name__=='__main__':raise SystemExit(main())

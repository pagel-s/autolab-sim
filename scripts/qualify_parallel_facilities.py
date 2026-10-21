"""Two complete process-isolated physical labs under one GPU ownership lease.

This is concurrent complete workflow execution, not native Arena world batching
or a claim that PhysX itself uses the GPU. Rendering and the Warp assay use CUDA.
"""
import argparse,fcntl,hashlib,json,os,signal,socket,subprocess,sys,time
from datetime import datetime,timezone
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from labenv.physical_facility import validate_station_network
from labenv.physical_handoff_audit import audit_handoffs


def gpu_memory():
    line=subprocess.check_output(['nvidia-smi','--query-gpu=memory.total,memory.used,memory.free','--format=csv,noheader,nounits'],text=True).strip().splitlines()
    if len(line)!=1:raise RuntimeError('This qualification requires one explicitly owned GPU')
    total,used,free=map(int,line[0].split(','));return dict(total_mib=total,used_mib=used,free_mib=free)


def summarize_worlds(worlds,elapsed):
    if len(worlds)!=2 or elapsed<=0:raise ValueError('Two worlds and positive measured runtime required')
    overlap=min(w['finished_offset_s'] for w in worlds)-max(w['started_offset_s'] for w in worlds)
    valid=all(w['physical_status']=='passed' and w['audit']['status']=='passed' and w['scheduler_success'] is True for w in worlds)
    return dict(status='passed' if valid and overlap>0 else 'failed',elapsed_s=elapsed,process_overlap_s=overlap,complete_workflows_per_hour=sum(w['physical_status']=='passed' and w['audit']['status']=='passed' and w['scheduler_success'] is True for w in worlds)*3600/elapsed,aggregate_environment_steps_per_second=sum(w.get('physics_steps') or 0 for w in worlds)/elapsed)


def main():
    def interrupt(signum,frame):raise KeyboardInterrupt('Coordinator received signal '+str(signum))
    signal.signal(signal.SIGTERM,interrupt)
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--control-port-base',type=int,help='Use distinct HTTP reference clients at base and base+1')
    parser.add_argument('--suite',type=Path,required=True);parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args();suite=json.loads(args.suite.read_text())
    if args.control_port_base is not None and not 1024<=args.control_port_base<=65534:raise ValueError('Invalid base control port')
    if len(suite)!=2:raise ValueError('Exactly two worlds are currently qualified by this coordinator')
    networks=[]
    for row in suite:
        if not {'network','plan_transfers','qualification'}<=set(row) or set(row)-{'network','plan_transfers','qualification','measurement_diagnostic'} or type(row['plan_transfers']) is not bool or type(row.get('measurement_diagnostic',False)) is not bool:raise ValueError('Invalid world specification')
        network=(ROOT/row['network']).resolve()
        if not network.is_relative_to(ROOT):raise ValueError('Network must be repository-owned')
        raw=network.read_bytes();validate_station_network(json.loads(raw));networks.append(raw)
    out=args.output.resolve()
    if not out.is_relative_to(ROOT/'reports'):raise ValueError('Output must be under repository reports')
    out.mkdir(parents=True,exist_ok=False)
    inputs=out/'inputs';inputs.mkdir()
    for i,raw in enumerate(networks):(inputs/f'world-{i}.json').write_bytes(raw)
    (inputs/'mobile-config.json').write_bytes((ROOT/'benchmarks/mobile-manipulation-v1.json').read_bytes())
    control_paths=['scripts/qualify_mobile_base.py','scripts/run_facility.py','labenv/facility.py','labenv/physical_scheduler.py','labenv/physical_facility.py','labenv/facility_route_planner.py','labenv/mobile_science.py','labenv/elastic_process.py','labenv/physical_handoff_audit.py','labenv/measurement_tools.py']
    control_paths += ['scripts/run_remote_facility.py','labenv/physical_facility_api.py','labenv/facility_api.py','labenv/http_api.py','scripts/audit_mobile_diagnostic.py']
    control_hashes={name:hashlib.sha256((ROOT/name).read_bytes()).hexdigest() for name in control_paths}
    source=Path(__file__).read_bytes();(out/'source.py').write_bytes(source)
    (out/'suite.json').write_text(json.dumps(suite,indent=2)+'\n')
    report=dict(status='waiting_for_gpu',scope=__doc__,worlds=[],memory_samples=[],source_sha256=hashlib.sha256(source).hexdigest(),control_source_sha256=control_hashes)
    children=[];clients=[];logs=[];started=None
    def save():
        tmp=out/'progress.tmp';tmp.write_text(json.dumps(report,indent=2)+'\n');tmp.replace(out/'progress.json')
    def stop_owned():
        for proc in children+clients:
            if proc.poll() is None:
                try:os.killpg(proc.pid,signal.SIGTERM)
                except ProcessLookupError:pass
        deadline=time.monotonic()+15
        while any(p.poll() is None for p in children+clients) and time.monotonic()<deadline:time.sleep(.2)
        for proc in children+clients:
            if proc.poll() is None:
                try:os.killpg(proc.pid,signal.SIGKILL)
                except ProcessLookupError:pass
        for proc in children+clients:proc.wait()
    save()
    with (ROOT/'reports/.lab-gpu-owner.lock').open('a') as lease:
        try:
            fcntl.flock(lease,fcntl.LOCK_EX)
            if any(hashlib.sha256((ROOT/name).read_bytes()).hexdigest()!=digest for name,digest in control_hashes.items()):raise RuntimeError('Control source changed while waiting for GPU ownership')
            from labenv.facility_route_planner import plan_network
            for i,row in enumerate(suite):
                proof_path=(ROOT/row['qualification']).resolve()
                if not proof_path.is_relative_to(ROOT/'reports'):raise ValueError('Qualification must be repository evidence')
                proof=json.loads(proof_path.read_text())
                expected=json.loads(networks[i]);expected=plan_network(expected) if row['plan_transfers'] else expected
                if row.get('measurement_diagnostic'):
                    from scripts.audit_mobile_diagnostic import audit
                    if audit(proof)['status']!='passed':raise RuntimeError('Diagnostic workflow needs standalone physical qualification')
                if audit_handoffs(proof)['status']!='passed' or proof.get('station_network')!=expected:raise RuntimeError('Each layout needs matching successful standalone physical evidence')
            if args.control_port_base is not None:
                for port in (args.control_port_base,args.control_port_base+1):
                    with socket.socket() as probe:probe.bind(('127.0.0.1',port))
            memory=gpu_memory();report['preflight_memory']=memory
            # Measured single-process residency is ~2.3 GiB. Reserve 4 GiB per
            # world plus 1 GiB free headroom, then monitor actual total usage.
            if memory['free_mib']<2*4096+1024:raise RuntimeError('Insufficient VRAM headroom for two complete labs')
            report['status']='running';started=time.monotonic()
            report['started_at_utc']=datetime.now(timezone.utc).isoformat()
            for i,row in enumerate(suite):
                directory=out/f'world-{i}';log=(out/f'world-{i}.log').open('w');logs.append(log)
                command=[str(ROOT/'vendor/IsaacLab/.venv/bin/python'),str(ROOT/'scripts/qualify_mobile_base.py'),'--arm','--dock','--pickup','--scientific-process','--facility-scheduler','--config',str(inputs/'mobile-config.json'),'--station-network',str(inputs/f'world-{i}.json'),'--output',str(directory)]
                if args.control_port_base is not None:command+=['--facility-api-port',str(args.control_port_base+i)]
                if row['plan_transfers']:command.append('--plan-transfers')
                if row.get('measurement_diagnostic'):command.append('--measurement-diagnostic')
                proc=subprocess.Popen(command,cwd=ROOT,env={**os.environ,'OMNI_KIT_ACCEPT_EULA':'yes'},stdout=log,stderr=subprocess.STDOUT,start_new_session=True,pass_fds=(lease.fileno(),))
                children.append(proc);report['worlds'].append(dict(id=i,pid=proc.pid,output=str(directory.relative_to(ROOT)),started_offset_s=time.monotonic()-started,command=command,network_sha256=hashlib.sha256(networks[i]).hexdigest()))
                if args.control_port_base is not None:
                    client_command=[sys.executable,str(ROOT/'scripts/run_remote_facility.py'),'--url',f'http://127.0.0.1:{args.control_port_base+i}','--output',str(directory/'client-transcript.json')]
                    if row.get('measurement_diagnostic'):client_command.append('--diagnostics')
                    client_log=(out/f'client-{i}.log').open('w');logs.append(client_log)
                    client=subprocess.Popen(client_command,cwd=ROOT,stdout=client_log,stderr=subprocess.STDOUT,start_new_session=True,pass_fds=(lease.fileno(),));clients.append(client)
                    report['worlds'][-1].update(client_pid=client.pid,client_command=client_command,control_url=f'http://127.0.0.1:{args.control_port_base+i}')
            while any(p.poll() is None for p in children):
                if any(c.poll() not in (None,0) for c in clients):raise RuntimeError('Independent world controller failed')
                elapsed=time.monotonic()-started;memory=gpu_memory()
                frames={}
                for row in report['worlds']:
                    frame=ROOT/row['output']/'live-frame.png'
                    if frame.exists():frames[str(row['id'])]=frame.stat().st_mtime
                report['memory_samples'].append(dict(elapsed_s=elapsed,frame_updated_s=frames,**memory))
                if memory['free_mib']<1024:raise RuntimeError('GPU free-memory safety reserve exhausted')
                if elapsed>1800:raise RuntimeError('Parallel workflow timeout')
                for proc,row in zip(children,report['worlds']):
                    if proc.poll() is not None and 'finished_offset_s' not in row:
                        row.update(finished_offset_s=elapsed,exit_code=proc.returncode)
                save();time.sleep(2)
            elapsed=time.monotonic()-started
            for proc,row in zip(children,report['worlds']):
                row.setdefault('finished_offset_s',elapsed);row.setdefault('exit_code',proc.returncode)
                directory=ROOT/row['output'];result=json.loads((directory/'qualification.json').read_text())
                audit=audit_handoffs(result)
                if clients:
                    client=clients[row['id']];client.wait(timeout=10)
                    transcript=json.loads((directory/'client-transcript.json').read_text())
                    row['client_success']=client.returncode==0 and transcript['success']
                    row['client_trace_matches_physics']=[t['action'] for t in transcript['trace']]==[t['action'] for t in result['facility_scheduler']['trace']]
                    if not row['client_success'] or not row['client_trace_matches_physics']:audit['status']='failed';audit['failures'].append('Independent HTTP controller trace mismatch')
                if suite[row['id']].get('measurement_diagnostic'):
                    from scripts.audit_mobile_diagnostic import audit as audit_diagnostic
                    diagnostic=audit_diagnostic(result)
                    if diagnostic['status']!='passed':audit['status']='failed';audit['failures']+=diagnostic['failures']
                if hashlib.sha256((directory/'source.py').read_bytes()).hexdigest()!=result.get('source_sha256'):
                    audit['status']='failed';audit['failures'].append('Executed source snapshot hash mismatch')
                (directory/'handoff-audit.json').write_text(json.dumps(audit,indent=2)+'\n')
                row.update(physical_status=result['status'],audit=audit,physics_steps=result.get('physics_steps'),final_sample_station=result.get('final_sample_station'),scheduler_success=result.get('facility_scheduler',{}).get('success'))
            if any(hashlib.sha256((ROOT/name).read_bytes()).hexdigest()!=digest for name,digest in control_hashes.items()):raise RuntimeError('Control source changed during qualification')
            report.update(summarize_worlds(report['worlds'],elapsed))
            report.update(timing_scope='Includes simulator startup, rendering, all physical actions and shutdown',isolation='Separate OS processes, physics scenes, specimen custody and job stores; shared read-only assets and CUDA device',native_gpu_world_batching=False)

        except BaseException as exc:
            report.update(status='failed',error=repr(exc));stop_owned()
        finally:
            for log in logs:log.close()
            report['finished_at_utc']=datetime.now(timezone.utc).isoformat();save()
            (out/'qualification.json').write_text(json.dumps(report,indent=2)+'\n')
    print(report['status'],out,flush=True)
    return 0 if report['status']=='passed' else 1

if __name__=='__main__':sys.exit(main())

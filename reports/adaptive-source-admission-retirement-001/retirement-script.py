from pathlib import Path
from datetime import datetime,timezone
import hashlib,json,os,select,signal,time
root=Path('/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim');output=root/'reports/adaptive-source-admission-retirement-001';output.mkdir(exist_ok=False)
(output/'retirement-script.py').write_bytes(Path(__file__).read_bytes())
spec=[('074','adaptive-scientific-review-002/run.json'),('069','development-owned-qualification-069/barrier/runtime.json'),('068','development-owned-qualification-068/barrier/runtime.json'),('060','adaptive-scientific-campaign-001/campaign.json')]
def read(p):return json.loads(p.read_text())
def empty_work():
 c=read(root/'reports/adaptive-scientific-campaign-001/campaign.json')
 assert c['status']=='waiting_for_dependency'and c['model_calls']==0 and c['physical_trials']==[]
 assert not(root/'reports/adaptive-scientific-campaign-001/agent.json').exists()
 assert not(root/'reports/adaptive-scientific-campaign-001/model-wire').exists()
 assert not(root/'reports/adaptive-scientific-campaign-001/physical').exists()
 assert not(root/'reports/adaptive-scientific-review-002/token-review').exists()
 for n in ['068','069']:
  q=read(root/f'reports/development-owned-qualification-{n}/barrier/runtime.json')
  assert q['status']=='waiting_for_priority_owners'and q['child_started']is False
  assert not(root/f'reports/development-owned-qualification-{n}/barrier/child').exists()
empty_work();results=[]
for number,runtime in spec:
 if number=='060':
  q=read(root/'reports/adaptive-scientific-campaign-001/campaign.json')
  assert q['status']=='waiting_for_dependency'and q['model_calls']==0 and q['physical_trials']==[]
  assert not(root/'reports/adaptive-scientific-campaign-001/model-wire').exists()
  assert not(root/'reports/adaptive-scientific-campaign-001/agent.json').exists()
  assert not(root/'reports/adaptive-scientific-campaign-001/physical').exists()
 ownerfolder=root/f'reports/development-owned-qualification-{number}';launch=read(ownerfolder/'launch.json');owner=read(ownerfolder/'command/owner.json');job=launch['jobs'][0]
 target=output/f'owner-{number}';target.mkdir();processes=[]
 for role,pid,ticks,argv in [('supervisor',job['pid'],job['start_ticks'],job['command']),('coordinator',owner['owned_pid'],owner['owned_start_ticks'],owner['command'])]:
  p=Path('/proc')/str(pid);s=p.joinpath('stat').read_text();a=[x.decode()for x in p.joinpath('cmdline').read_bytes().split(b'\0')if x]
  assert int(s.rsplit(')',1)[1].split()[19])==ticks and a==argv and p.joinpath('cwd').resolve()==root
  processes.append(dict(role=role,pid=pid,start_ticks=ticks,command=a,cwd=str(p.joinpath('cwd').resolve()),stat=s))
 for name,path in [('launch.json',ownerfolder/'launch.json'),('owner-before.json',ownerfolder/'command/owner.json'),('runtime-before.json',root/'reports'/runtime)]:target.joinpath(name).write_bytes(path.read_bytes())
 target.joinpath('verified-processes.json').write_text(json.dumps(processes,indent=2)+'\n')
 fd=os.pidfd_open(job['pid']);assert int(Path(f'/proc/{job["pid"]}/stat').read_text().rsplit(')',1)[1].split()[19])==job['start_ticks']
 signal.pidfd_send_signal(fd,signal.SIGINT);poll=select.poll();poll.register(fd,select.POLLIN)
 if not poll.poll(25000):raise RuntimeError('Exact owned supervisor did not retire promptly; no alternate process signalled')
 os.close(fd)
 after=read(ownerfolder/'command/owner.json');assert after['status']=='exited'and after['stopped']is True and after.get('interruption_signal')==2 and after['returncode']==-2
 target.joinpath('owner-after.json').write_bytes((ownerfolder/'command/owner.json').read_bytes());target.joinpath('runtime-after.json').write_bytes((root/'reports'/runtime).read_bytes())
 results.append(dict(owner=number,supervisor_pid=job['pid'],start_ticks=job['start_ticks'],coordinator_pid=owner['owned_pid'],coordinator_start_ticks=owner['owned_start_ticks'],status='intentionally_retired_while_queued',zero_actual_model_calls=True,zero_physical_trials=True,returncode=after['returncode'],scientific_success_inferred=False))
 print(json.dumps(results[-1]),flush=True)
report=dict(status='all_exact_queued_owners_retired',reason='Repair a known incomplete pre-inference dynamic application-source closure before any model choice or physics. Fresh versioned admission; original outputs not relabelled and no choices migrated.',order=[n for n,_ in spec],results=results,finished_utc=datetime.now(timezone.utc).isoformat(),scientific_success_inferred=False)
report['input_sha256']={str(p.relative_to(output)):hashlib.sha256(p.read_bytes()).hexdigest()for p in output.rglob('*')if p.is_file()};output.joinpath('qualification.json').write_text(json.dumps(report,indent=2)+'\n')

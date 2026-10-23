from pathlib import Path
from datetime import datetime,timezone
import hashlib,json,os,select,signal
r=Path('/home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim');out=r/'reports/adaptive-package-admission-retirement-001';out.mkdir(exist_ok=False);out.joinpath('retirement-script.py').write_bytes(Path(__file__).read_bytes())
def read(p):return json.loads(p.read_text())
def zero():
 q=read(r/'reports/adaptive-scientific-campaign-002/campaign.json');assert q['status']=='waiting_for_dependency'and q['model_calls']==0 and q['physical_trials']==[]
 for name in ['model-wire','agent.json','physical']:assert not(r/'reports/adaptive-scientific-campaign-002'/name).exists()
 assert not(r/'reports/adaptive-scientific-review-003/token-review').exists()
zero();results=[]
for n,runtime in [('077','adaptive-scientific-review-003/run.json'),('076','adaptive-scientific-campaign-002/campaign.json')]:
 zero();ownerfolder=r/f'reports/development-owned-qualification-{n}';launch=read(ownerfolder/'launch.json');owner=read(ownerfolder/'command/owner.json');job=launch['jobs'][0];folder=out/f'owner-{n}';folder.mkdir();rows=[]
 for role,pid,ticks,argv in [('supervisor',job['pid'],job['start_ticks'],job['command']),('coordinator',owner['owned_pid'],owner['owned_start_ticks'],owner['command'])]:
  p=Path('/proc')/str(pid);s=p.joinpath('stat').read_text();a=[v.decode()for v in p.joinpath('cmdline').read_bytes().split(b'\0')if v];assert int(s.rsplit(')',1)[1].split()[19])==ticks and a==argv and p.joinpath('cwd').resolve()==r
  rows.append(dict(role=role,pid=pid,start_ticks=ticks,command=a,cwd=str(r),stat=s))
 for name,p in [('launch.json',ownerfolder/'launch.json'),('owner-before.json',ownerfolder/'command/owner.json'),('runtime-before.json',r/'reports'/runtime)]:folder.joinpath(name).write_bytes(p.read_bytes())
 folder.joinpath('verified-processes.json').write_text(json.dumps(rows,indent=2)+'\n');zero();fd=os.pidfd_open(job['pid']);assert int(Path(f'/proc/{job["pid"]}/stat').read_text().rsplit(')',1)[1].split()[19])==job['start_ticks'];signal.pidfd_send_signal(fd,signal.SIGINT);poll=select.poll();poll.register(fd,select.POLLIN)
 if not poll.poll(25000):raise RuntimeError('Exact owner did not retire promptly')
 os.close(fd);after=read(ownerfolder/'command/owner.json');assert after['status']=='exited'and after['stopped']is True and after.get('interruption_signal')==2 and after['returncode']==-2
 folder.joinpath('owner-after.json').write_bytes((ownerfolder/'command/owner.json').read_bytes());folder.joinpath('runtime-after.json').write_bytes((r/'reports'/runtime).read_bytes())
 results.append(dict(owner=n,supervisor_pid=job['pid'],start_ticks=job['start_ticks'],coordinator_pid=owner['owned_pid'],coordinator_start_ticks=owner['owned_start_ticks'],zero_actual_model_calls=True,zero_physical_trials=True,status='intentionally_retired_while_queued',returncode=after['returncode'],scientific_success_inferred=False));print(json.dumps(results[-1]),flush=True)
report=dict(status='all_exact_queued_owners_retired',order=['077','076'],reason='Replace selective transitive closure with a conservative snapshot of every owned application Python source, including implicit package initialization. No choices or scientific outputs migrated.',results=results,scientific_success_inferred=False,finished_utc=datetime.now(timezone.utc).isoformat(),input_sha256={str(p.relative_to(out)):hashlib.sha256(p.read_bytes()).hexdigest()for p in out.rglob('*')if p.is_file()});out.joinpath('qualification.json').write_text(json.dumps(report,indent=2)+'\n')

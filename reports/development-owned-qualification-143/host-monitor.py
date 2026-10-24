"""One-purpose read-only host witness for the existing143 CPU matrix."""
import hashlib,json,os,sys,time
from pathlib import Path
from datetime import datetime,timezone
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from labenv.owned_command import watch_parent
watch_parent()
OWNER=Path(__file__).resolve().parent
launch=json.loads((OWNER/'launch.json').read_text());OUT=Path(launch['output'])
seen=set();files=[];known={};started=datetime.now(timezone.utc).isoformat()
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def inactive(pid,ticks):
 p=Path(f'/proc/{pid}')
 if not p.exists():return dict(pid=pid,recorded_start_ticks=ticks,proc_exists=False,same_generation_running=False)
 raw=(p/'stat').read_text();a=raw.rsplit(')',1)[1].split()
 return dict(pid=pid,recorded_start_ticks=ticks,proc_exists=True,stat=raw,same_generation_running=int(a[19])==ticks and a[0] not in ('Z','X','x'))
def snapshot(items,records,label):
 frames=[]
 for role,pid,ticks in items:
  proc=Path(f'/proc/{pid}');begin=datetime.now(timezone.utc).isoformat()
  try:
   before=(proc/'stat').read_text();argv=[x.decode() for x in (proc/'cmdline').read_bytes().split(b'\0') if x];cwd=str((proc/'cwd').resolve());exe=str((proc/'exe').resolve());maps=(proc/'maps').read_text();env={}
   for field in (proc/'environ').read_bytes().split(b'\0'):
    key,sep,value=field.partition(b'=')
    if key.decode(errors='replace') in launch['environment']:env[key.decode()]=value.decode()
   after=(proc/'stat').read_text();assert int(before.rsplit(')',1)[1].split()[19])==ticks==int(after.rsplit(')',1)[1].split()[19])
   assert before.rsplit(')',1)[1].split()[0] not in ('Z','X','x')
   frames.append(dict(role=role,pid=pid,start_ticks=ticks,stat_before=before,stat_after=after,argv=argv,cwd=cwd,executable=exe,executable_sha256=sha(exe),maps=maps,environment=env,observed_utc_start=begin,observed_utc_end=datetime.now(timezone.utc).isoformat()))
  except (OSError,AssertionError) as exc:frames.append(dict(role=role,pid=pid,start_ticks=ticks,error=repr(exc),observed_utc_start=begin,observed_utc_end=datetime.now(timezone.utc).isoformat()))
 stamp=datetime.now(timezone.utc).strftime('%H%M%S%f');path=OWNER/f'preterminal-auto-{label}-{stamp}.json'
 path.write_text(json.dumps(dict(reviewer_host_pid=os.getpid(),owner_records=records,processes=frames,observed_utc=datetime.now(timezone.utc).isoformat(),observer_source_sha256=sha(__file__)),indent=2)+'\n');files.append(str(path.relative_to(ROOT)))
 return all('error' not in f for f in frames)
while True:
 records={};jobs=launch['jobs'];outer=('outer',jobs[0]['pid'],jobs[0]['start_ticks']);known['outer']=outer
 life_path=OWNER/'command/owner.json'
 life=json.loads(life_path.read_text());records[str(life_path.relative_to(ROOT))]=life
 core=[outer]
 if life.get('owned_pid') and life.get('owned_start_ticks'):
  core.append(('coordinator',life['owned_pid'],life['owned_start_ticks']));known['coordinator']=core[-1]
 for p in sorted(OUT.glob('owner-*/owner.json')):
  value=json.loads(p.read_text());label=p.parent.name.removeprefix('owner-');records[str(p.relative_to(ROOT))]=value
  if value.get('owned_pid') and value.get('owned_start_ticks'):
   item=(label,value['owned_pid'],value['owned_start_ticks']);known[label]=item
   if value.get('status')=='running' and (item[1],item[2]) not in seen:
    if snapshot(core+[item],records,label):seen.add((item[1],item[2]));print('witnessed',label,item[1],flush=True)
 if life.get('status') in ('exited','failed') and life.get('stopped') is True and not inactive(outer[1],outer[2])['same_generation_running']:break
 time.sleep(1.)
rows=[inactive(pid,ticks) for role,pid,ticks in known.values()]
post=OWNER/'postterminal-auto-host.json';post.write_text(json.dumps(dict(reviewer_host_pid=os.getpid(),observed_utc=datetime.now(timezone.utc).isoformat(),processes=rows),indent=2)+'\n')
existing=sorted(str(p.relative_to(ROOT)) for p in OWNER.glob('preterminal*.json'))
manifest=OWNER/'host-observations.json';assert not manifest.exists();manifest.write_text(json.dumps(dict(preterminal_paths=existing,postterminal_path=str(post.relative_to(ROOT))),indent=2)+'\n')
loaded=[k for k in sys.modules if k=='warp' or k.startswith('warp.') or k=='newton' or k.startswith('newton.')]
summary=dict(status='completed_readonly_host_observation',started_utc=started,finished_utc=datetime.now(timezone.utc).isoformat(),observed_generation_count=len(known),positive_worker_generations=[list(x) for x in sorted(seen)],recorded_missing_historical_worker='substeps-64-iterations-192',SDK_modules_loaded=loaded,SDK_calls=0,signals_sent=0,source_sha256=sha(__file__),all_original_generations_inactive=all(not r['same_generation_running'] for r in rows))
(OWNER/'host-monitor-summary.json').write_text(json.dumps(summary,indent=2)+'\n');print(summary,flush=True)

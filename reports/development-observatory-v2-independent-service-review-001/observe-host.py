"""Read only the two declared observer140 generations on the actual host."""
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[1]
launch = json.loads((ROOT/'reports/development-owned-qualification-140/launch.json').read_bytes())
owner = json.loads((ROOT/'reports/development-owned-qualification-140/command/owner.json').read_bytes())
job = launch['jobs'][0]
rows=[]
for role, pid, ticks, command, parent in [
    ('supervisor', job['pid'], job['start_ticks'], job['command'], None),
    ('service', owner['owned_pid'], owner['owned_start_ticks'], owner['command'], job['pid']),
]:
    proc = Path('/proc')/str(pid)
    before = (proc/'stat').read_text()
    argv = [p.decode() for p in (proc/'cmdline').read_bytes().split(b'\0') if p]
    exe, cwd = os.readlink(proc/'exe'), os.readlink(proc/'cwd')
    after = (proc/'stat').read_text()
    a,b = [raw.rsplit(')',1)[1].split() for raw in (before,after)]
    rows.append(dict(role=role, pid=pid, expected_start_ticks=ticks,
        stat_before=before, stat_after=after, argv=argv, executable=exe,
        executable_sha256=hashlib.sha256(Path(exe).read_bytes()).hexdigest(), cwd=cwd,
        exact_live_binding=int(a[19]) == int(b[19]) == ticks and a[0] not in ('Z','X','x')
            and b[0] not in ('Z','X','x') and argv == command and cwd == str(ROOT)
            and (parent is None or int(a[1]) == int(b[1]) == parent)))
observer=dict(pid=os.getpid(), stat=Path('/proc/self/stat').read_text(), executable=os.readlink('/proc/self/exe'))
assert observer['pid'] > 1 and observer['stat'].startswith(str(observer['pid'])+' ')
result=dict(observed_utc=datetime.now(timezone.utc).isoformat(), observer=observer,
    generations=rows, status='passed' if all(r['exact_live_binding'] for r in rows) else 'failed',
    read_only=True, signals_sent=False, http_calls=False)
with (OUT/'host-observations.json').open('x') as stream:stream.write(json.dumps(result,indent=2)+'\n')
print(json.dumps(dict(status=result['status'],observer_pid=observer['pid'],checked_generations=[r['pid'] for r in rows])))

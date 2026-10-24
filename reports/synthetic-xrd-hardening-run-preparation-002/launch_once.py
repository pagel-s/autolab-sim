"""Root-reviewed once-only saved-trace audit launcher; no model or SDK calls."""
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import subprocess
import time

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / 'reports/synthetic-xrd-benchmark-hardening-002'
OUT = ROOT / 'reports/synthetic-xrd-benchmark-hardening-validation-002'


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def save(path, value):
    with Path(path).open('x') as stream:
        json.dump(value, stream, indent=2, allow_nan=False)
        stream.write('\n')


def observed(pid):
    proc = Path('/proc') / str(pid)
    first = (proc / 'stat').read_text()
    fields = first.rsplit(')', 1)[1].split()
    argv = (proc / 'cmdline').read_bytes().rstrip(b'\0').decode().split('\0')
    cwd, exe = os.readlink(proc / 'cwd'), os.readlink(proc / 'exe')
    second = (proc / 'stat').read_text()
    other = second.rsplit(')', 1)[1].split()
    if fields[19] != other[19] or other[0] in ('Z', 'X'):
        raise RuntimeError('Process generation changed during actual observation')
    return dict(pid=pid, start_ticks=int(fields[19]), ppid=int(fields[1]),
                argv=argv, cwd=cwd, executable=exe, executable_sha256=sha(exe),
                raw_stat_before=first, raw_stat_after=second)


def main():
    launch = json.loads((SOURCE / 'launch-plan.json').read_text())
    approval_path = SOURCE / 'root-hardening-approval.json'
    approval = json.loads(approval_path.read_text())
    for name, expected in approval['input_sha256'].items():
        if sha(ROOT / name) != expected:
            raise RuntimeError('Root-reviewed input changed: ' + name)
    if approval['launcher_sha256'] != sha(__file__):
        raise RuntimeError('Root did not admit this exact launcher')
    OUT.mkdir(exist_ok=False)
    env = os.environ.copy()
    for name in launch['clear_inherited_environment']:
        env.pop(name, None)
    env.update(launch['environment'])
    command = launch['command']
    save(OUT / 'actual-invocation.json', dict(utc=datetime.now(timezone.utc).isoformat(),
        command=command, cwd=str(ROOT), selected_environment=launch['environment'],
        cleared_environment=launch['clear_inherited_environment'],
        root_approval_sha256=sha(approval_path), launcher_sha256=sha(__file__),
        automatic_retries_allowed=False))
    with (OUT / 'supervisor.log').open('xb') as log:
        process = subprocess.Popen(command, cwd=ROOT, env=env, stdout=log, stderr=subprocess.STDOUT)
        deadline = time.monotonic() + 40
        ready_path = OUT / 'validation/ready.json'
        while not ready_path.exists():
            if process.poll() is not None or time.monotonic() > deadline:
                raise RuntimeError('Owned audit did not reach genuine preoperation gate; no retry')
            time.sleep(.05)
        ready = json.loads(ready_path.read_text())
        owner = json.loads((OUT / 'command/owner.json').read_text())
        supervisor, child = observed(process.pid), observed(ready['pid'])
        if not (owner['status'] == 'running' and owner['coordinator_pid'] == process.pid
                and owner['owned_pid'] == child['pid']
                and owner['owned_start_ticks'] == ready['start_ticks'] == child['start_ticks']
                and supervisor['argv'] == command and child['argv'] == command[command.index('--')+1:]
                and supervisor['cwd'] == child['cwd'] == str(ROOT)
                and child['ppid'] == supervisor['pid']):
            raise RuntimeError('Actual original owned process identity did not match')
        save(OUT / 'actual-preoperation-host.json', dict(utc=datetime.now(timezone.utc).isoformat(),
             supervisor=supervisor, child=child, ready_sha256=sha(ready_path), owner=owner))
        (OUT / 'validation/continue-after-host-observation').write_text('Actual original host generations observed.\n')
        # This wait does not restart, signal or transform a failed scientific run.
        code = process.wait()
    owner = json.loads((OUT / 'command/owner.json').read_text())
    closure = []
    for row in (supervisor, child):
        path = Path('/proc') / str(row['pid']) / 'stat'
        current = path.read_text() if path.exists() else None
        alive = current is not None and int(current.rsplit(')',1)[1].split()[19]) == row['start_ticks'] and current.rsplit(')',1)[1].split()[0] not in ('Z','X')
        closure.append(dict(pid=row['pid'], original_start_ticks=row['start_ticks'],
                            current_raw_stat=current, original_generation_alive=alive))
    unchanged = all(sha(ROOT / p) == digest for p, digest in approval['input_sha256'].items())
    save(OUT / 'terminal-closure.json', dict(utc=datetime.now(timezone.utc).isoformat(),
         status='passed' if code == 0 and owner.get('returncode') == 0 and unchanged and not any(r['original_generation_alive'] for r in closure) else 'not_qualified',
         actual_popen_returncode=code, owner=owner, generations=closure,
         admitted_inputs_unchanged=unchanged, model_calls=0, SDK_steps=0,
         new_experimental_acquisitions=0, new_independent_preparations=0))
    print(json.dumps(dict(returncode=code, output=str(OUT.relative_to(ROOT)),
                          qualification=json.loads((OUT/'validation/qualification.json').read_text())['status'])), flush=True)
    return code


if __name__ == '__main__':
    raise SystemExit(main())

"""Launch one exact local read-only exported XRD view; retain original owners."""
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import socket
import subprocess
import time

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
OWNER = ROOT / 'reports/development-owned-qualification-149'
BUNDLE = ROOT / 'reports/synthetic-xrd-operator-export-001/bundle'
PORT = 8813


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def save(path, value):
    with Path(path).open('x') as stream:
        json.dump(value, stream, indent=2, allow_nan=False)
        stream.write('\n')


def observe(pid):
    proc = Path('/proc') / str(pid)
    first = (proc / 'stat').read_text()
    a = first.rsplit(')', 1)[1].split()
    argv = (proc / 'cmdline').read_bytes().rstrip(b'\0').decode().split('\0')
    cwd, executable = os.readlink(proc / 'cwd'), os.readlink(proc / 'exe')
    last = (proc / 'stat').read_text()
    b = last.rsplit(')', 1)[1].split()
    if a[19] != b[19] or b[0] in ('Z', 'X'):
        raise RuntimeError('Actual service generation changed during observation')
    return dict(pid=pid, start_ticks=int(b[19]), ppid=int(b[1]), argv=argv,
        cwd=cwd, executable=executable, executable_sha256=sha(executable),
        stat_before=first, stat_after=last)


def main():
    approval_path = HERE / 'root-service-approval.json'
    approval = json.loads(approval_path.read_text())
    if not (approval['status'] == 'authorized_readonly_xrd_operator149_once'
            and approval['port'] == PORT and approval['launcher_sha256'] == sha(__file__)
            and approval['automatic_retries_allowed'] is False):
        raise RuntimeError('Distinct current root service approval required')
    for name, digest in approval['input_sha256'].items():
        if sha(ROOT / name) != digest:
            raise RuntimeError('Admitted service source/input changed: ' + name)
    if OWNER.exists():
        raise RuntimeError('Original149 owner must never be reused')
    manifest = json.loads((BUNDLE / 'manifest.json').read_text())
    for name, digest in manifest['files'].items():
        if sha(BUNDLE / name) != digest:
            raise RuntimeError('Export bytes changed: ' + name)
    with socket.socket() as probe:
        probe.bind(('127.0.0.1', PORT))
    OWNER.mkdir()
    save(OWNER / 'admission.json', approval)
    py = str(ROOT / '.cache/python-stability-001/install/bin/python3.12')
    child = [py, '-B', '-S', '-u', str(ROOT / 'reports/synthetic-xrd-operator-view-candidate-002/sources/serve_xrd_operator_candidate_v2.py'),
             '--bundle', str(BUNDLE), '--port', str(PORT)]
    command = [py, '-B', '-S', '-u', str(ROOT / 'scripts/run_owned_command.py'),
               '--output', str(OWNER / 'command'), '--cwd', str(ROOT), '--', *child]
    env = os.environ.copy()
    for name in ('AUTOLAB_OWNED_COMMAND_PARENT_PID', 'PYTHONPATH', 'PYTHONHOME', 'LD_PRELOAD', 'PYTHONMALLOC'):
        env.pop(name, None)
    env.update(CUDA_VISIBLE_DEVICES='', PYTHONDONTWRITEBYTECODE='1', PYTHONNOUSERSITE='1')
    with (OWNER / 'supervisor.log').open('xb') as log:
        process = subprocess.Popen(command, cwd=ROOT, env=env, stdin=subprocess.DEVNULL,
            stdout=log, stderr=subprocess.STDOUT, start_new_session=True)
    supervisor = observe(process.pid)
    if supervisor['argv'] != command or supervisor['cwd'] != str(ROOT):
        raise RuntimeError('Actual original supervisor command differs')
    save(OWNER / 'launch.json', dict(created_utc=datetime.now(timezone.utc).isoformat(),
         jobs=[dict(pid=process.pid, start_ticks=supervisor['start_ticks'], command=command)],
         root_approval_sha256=sha(approval_path)))
    deadline = time.monotonic() + 30
    while True:
        owner_path = OWNER / 'command/owner.json'
        if owner_path.exists():
            owner = json.loads(owner_path.read_text())
            if owner.get('status') == 'running':
                with socket.socket() as probe:
                    bound = probe.connect_ex(('127.0.0.1', PORT)) == 0
                if bound:
                    actual = observe(owner['owned_pid'])
                    if not (actual['argv'] == child and actual['ppid'] == process.pid
                            and actual['start_ticks'] == owner['owned_start_ticks']
                            and actual['cwd'] == str(ROOT)):
                        raise RuntimeError('Exact original service child differs')
                    break
        if process.poll() is not None or time.monotonic() > deadline:
            raise RuntimeError('Actual service failed startup; preserve, no automatic retry')
        time.sleep(.05)
    save(OWNER / 'preterminal-live-generations.json', dict(utc=datetime.now(timezone.utc).isoformat(),
         supervisor=observe(process.pid), child=actual, child_owner=owner))
    for name, digest in approval['input_sha256'].items():
        if sha(ROOT / name) != digest:
            raise RuntimeError('Admitted source changed during actual startup')
    save(HERE / 'service.json', dict(status='bound_not_HTTP_or_browser_qualified',
         port=PORT, url=f'http://127.0.0.1:{PORT}/', supervisor_pid=process.pid,
         child_pid=actual['pid'], owner=str(OWNER.relative_to(ROOT)),
         source_and_input_sha256=approval['input_sha256'], read_only=True,
         new_acquisitions=0, model_calls=0, SDK_steps=0))
    print(json.dumps(dict(status='bound', port=PORT, supervisor_pid=process.pid,
                          child_pid=actual['pid'])), flush=True)


if __name__ == '__main__':
    main()

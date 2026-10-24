"""Prepared exact148/service003 launcher; running without actual root gates refuses."""
from datetime import datetime, timezone
import json
import os
import socket
import subprocess
import time
from common import HERE, ROOT, PLAN, PATHS, path, read, sha, require, validate_gates, observe, service_commands


def main():
    gates = validate_gates()  # All actual gates BEFORE output creation or subprocess.
    owner, out, catalog = [path(PATHS[k]) for k in ('owner', 'service', 'catalog')]
    require(not out.exists() and not catalog.exists()
            and not (owner / 'launch.json').exists() and not (owner / 'command').exists(),
            'Fresh148/service003/catalog002 only; no automatic retry or overwrite')
    with socket.socket() as sock:
        sock.bind(('127.0.0.1', PLAN['port']))  # Does not send traffic or start service.
    content = dict(schema_version='contact-cycle-observer-catalog-1',
                   campaign=PATHS['campaign'],
                   campaign_sha256=sha(path(PATHS['campaign'] + '/qualification.json').read_bytes()),
                   assessment=PATHS['assessment'],
                   assessment_sha256=sha(path(PATHS['assessment']).read_bytes()))
    catalog.parent.mkdir(parents=True, exist_ok=False)
    with catalog.open('x') as stream:
        stream.write(json.dumps(content, indent=2) + '\n')
    owner.mkdir(parents=True, exist_ok=True)
    admission = dict(schema_version='contact-cycle-readonly-service-admission-3',
                     root_service_approval=PATHS['service_approval'],
                     root_service_approval_sha256=gates['service_approval_sha256'],
                     source_sha256=PLAN['source_sha256'], catalog_sha256=sha(catalog.read_bytes()),
                     scope='Human-only exact recorded CPU145 replay; postterminalV5 audit disclosure. '
                           'No full-room/GPU/empirical/model/scientific-success claim; old8811 preserved.')
    with (owner / 'admission.json').open('x') as stream:
        stream.write(json.dumps(admission, indent=2) + '\n')
    child, outer = service_commands()
    env = dict(os.environ)
    for key in ('AUTOLAB_OWNED_COMMAND_PARENT_PID', 'PYTHONHOME', 'LD_PRELOAD', 'PYTHONMALLOC'):
        env.pop(key, None)
    env.update(PYTHONPATH=str(path('.cache/python-stability-001/bootstrap')) + os.pathsep
               + str(path(PLAN['package_root'])), PYTHONNOUSERSITE='1',
               PYTHONDONTWRITEBYTECODE='1', CUDA_VISIBLE_DEVICES='', OMP_NUM_THREADS='2',
               OPENBLAS_NUM_THREADS='2')
    (owner / 'actual-environment.json').write_text(json.dumps({k: env[k] for k in
        ('PYTHONPATH', 'PYTHONNOUSERSITE', 'PYTHONDONTWRITEBYTECODE', 'CUDA_VISIBLE_DEVICES',
         'OMP_NUM_THREADS', 'OPENBLAS_NUM_THREADS')}, indent=2) + '\n')
    with (owner / 'supervisor.log').open('xb') as stream:
        process = subprocess.Popen(outer, cwd=ROOT, env=env, stdin=subprocess.DEVNULL,
                                   stdout=stream, stderr=subprocess.STDOUT, start_new_session=True)
    supervisor = observe(process.pid, outer)
    launch = dict(jobs=[dict(pid=supervisor['pid'], start_ticks=supervisor['start_ticks'], command=outer)],
                  output=str(out), created_utc=datetime.now(timezone.utc).isoformat(),
                  admission_sha256=sha((owner / 'admission.json').read_bytes()))
    (owner / 'launch.json').write_text(json.dumps(launch, indent=2) + '\n')
    deadline = time.monotonic() + 30
    while True:
        try:
            raw = (owner / 'command/owner.json').read_bytes()
            life = json.loads(raw)
            if life.get('status') == 'running' and (out / 'service.json').exists():
                actual = observe(life['owned_pid'], child, parent=process.pid)
                require(actual['start_ticks'] == life['owned_start_ticks'], 'Child generation mismatch')
                proof = dict(observed_utc=datetime.now(timezone.utc).isoformat(),
                             supervisor=observe(process.pid, outer), child=actual,
                             child_owner=life, child_owner_sha256=sha(raw),
                             service_sha256=sha((out / 'service.json').read_bytes()))
                (owner / 'preterminal-live-generations.json').write_text(json.dumps(proof, indent=2) + '\n')
                break
        except (FileNotFoundError, KeyError, json.JSONDecodeError):
            pass  # Readiness only; never relaunch a process or alter its sources.
        if process.poll() is not None or time.monotonic() > deadline:
            raise RuntimeError('No exact live service; preserve owner/output, do not retry automatically')
        time.sleep(.05)
    validate_gates()  # Refuse attribution if any gate changed during actual startup.
    print(json.dumps(dict(status='actual_service_bound', port=PLAN['port'],
                          supervisor_pid=process.pid, child_pid=actual['pid'],
                          source=str((out / 'service.json').relative_to(ROOT)))), flush=True)


if __name__ == '__main__':
    main()

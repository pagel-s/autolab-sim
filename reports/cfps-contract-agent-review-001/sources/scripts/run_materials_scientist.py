"""Own one cached 4B scientist and physical finite-library campaign.

The model selects experiments; bounded reference skills handle and analyze them.
This compound job intentionally shares one inherited GPU lease. No hosted
provider, retries, video, fabrication or discovery claim is implicit.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import signal
import subprocess
import sys
import time
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from labenv.gpu_lease import GpuLease
from scripts.run_native_controlled import assert_unused_port


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--output', type=Path, required=True)
    p.add_argument('--split', choices=('development', 'validation', 'test'), default='validation')
    p.add_argument('--seed', type=int, default=403)
    p.add_argument('--budget', type=int, default=6)
    p.add_argument('--candidate-count', type=int, default=12)
    p.add_argument('--port', type=int, default=8791)
    a = p.parse_args()
    if not 1 <= a.budget <= a.candidate_count:
        p.error('Require 1 <= budget <= candidate-count')
    a.output = a.output.resolve()
    a.output.mkdir(parents=True, exist_ok=False)
    model_id = 'qwen3-4b-instruct-nf4'
    revision = 'cdbee75f17c01a7cc42f958dc650907174af0554'
    checkpoint = ROOT / '.cache/models/models--Qwen--Qwen3-4B-Instruct-2507/snapshots' / revision
    report = dict(status='waiting_for_gpu_lease', scope=__doc__, model=model_id,
                  model_revision=revision, coordinator_pid=os.getpid(), source_sha256={})
    for source in (Path(__file__), ROOT / 'labenv/gpu_lease.py', ROOT / 'scripts/run_native_controlled.py'):
        raw = source.read_bytes()
        (a.output / source.name).write_bytes(raw)
        report['source_sha256'][source.name] = hashlib.sha256(raw).hexdigest()

    def save():
        temp = a.output / 'qualification.tmp'
        temp.write_text(json.dumps(report, indent=2) + '\n')
        temp.replace(a.output / 'qualification.json')

    def interrupt(signum, frame):
        raise KeyboardInterrupt('Owned materials scientist interrupted')

    signal.signal(signal.SIGTERM, interrupt)
    lease = GpuLease.from_environment(ROOT / 'reports/.lab-gpu-owner.lock', legacy_flock=True)
    model = worker = None
    model_log = worker_log = None
    try:
        save()
        lease.acquire()
        report.update(status='loading', gpu_lease=lease.metadata())
        save()
        assert_unused_port(a.port)
        model_log = (a.output / 'model.log').open('w')
        command = [str(ROOT / '.venv-cosmos3/bin/python'), str(ROOT / 'scripts/serve_local_quantized_agent.py'),
                   '--model-path', str(checkpoint), '--model-id', model_id, '--revision', revision,
                   '--port', str(a.port), '--output', str(a.output / 'model')]
        model = subprocess.Popen(command, cwd=ROOT, stdout=model_log, stderr=subprocess.STDOUT,
                                 start_new_session=True, **lease.child_options())
        report.update(model_command=command, owned_model_pid=model.pid)
        save()
        deadline = time.monotonic() + 240
        while True:
            if model.poll() is not None:
                raise RuntimeError('Owned model exited before readiness')
            try:
                with urlopen(f'http://127.0.0.1:{a.port}/health', timeout=2) as response:
                    health = json.load(response)
                if health.get('model') != model_id or health.get('revision') != revision:
                    raise RuntimeError('Wrong model deployment')
                if health.get('status') == 'ready':
                    break
            except OSError:
                pass
            if time.monotonic() > deadline:
                raise TimeoutError('Owned model startup exceeded budget')
            time.sleep(.5)
        command = [str(ROOT / 'vendor/IsaacLab/.venv/bin/python'), '-u', str(ROOT / 'scripts/run_adaptive_materials.py'),
                   '--physics', '--acquisition', 'model', '--model-endpoint', f'http://127.0.0.1:{a.port}/v1',
                   '--model', model_id, '--model-revision', revision, '--split', a.split,
                   '--seed', str(a.seed), '--budget', str(a.budget), '--candidate-count', str(a.candidate_count),
                   '--output', str(a.output / 'campaign')]
        worker_log = (a.output / 'physical.log').open('w')
        worker = subprocess.Popen(command, cwd=ROOT, stdout=worker_log, stderr=subprocess.STDOUT,
                                  start_new_session=True, **lease.child_options({**os.environ, 'OMNI_KIT_ACCEPT_EULA': 'yes'}))
        report.update(status='running', model_health=health, campaign_command=command, owned_worker_pid=worker.pid)
        save()
        worker.wait()
        campaign = json.loads((a.output / 'campaign/qualification.json').read_text())
        report.update(status='completed' if worker.returncode == 0 and campaign['status'] == 'completed' else 'failed',
                      campaign_returncode=worker.returncode, result=campaign.get('result'))
        if report['status'] != 'completed':
            raise RuntimeError('Physical acquisition failed; inspect retained campaign evidence')
    except BaseException as exc:
        report.update(status='failed', error=repr(exc))
        raise
    finally:
        for label, process in (('worker', worker), ('model', model)):
            if process is None:
                continue
            if process.poll() is None:
                os.killpg(process.pid, signal.SIGINT)
                try:
                    process.wait(timeout=30)
                except subprocess.TimeoutExpired:
                    os.killpg(process.pid, signal.SIGKILL)
                    process.wait(timeout=5)
            report[label + '_shutdown'] = dict(pid=process.pid, stopped=process.poll() is not None, returncode=process.returncode)
        for stream in (worker_log, model_log):
            if stream is not None:
                stream.close()
        save()
        lease.close()


if __name__ == '__main__':
    main()

"""Read-only package entry point; receipts never substitute for live ownership.

This module starts no model, physics or GPU process. Its optional replay command
delegates only to the portable stdlib server, with an externally pinnable manifest.
"""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
from urllib.parse import urlparse
from urllib.request import urlopen


SERVICES = (
    ('recorded_replay', 'http://127.0.0.1:8802/health', 'http://127.0.0.1:8802/'),
    ('native_observer', 'http://127.0.0.1:8801/health', 'http://127.0.0.1:8801/?run=native-quantized-program-campaign-001&phase=rehearsal-000&world=0'),
    ('local_30b_model', 'http://127.0.0.1:8800/health', None),
)
RECEIPTS = (
    ('reference_program', 'native-room-reference-program-002/execution/program-audit.json'),
    ('unchanged_model_program', 'native-room-model-program-001/execution/program-audit.json'),
    ('native_model_campaign', 'native-quantized-program-campaign-001/campaign.json'),
    ('native_campaign_assessment', 'native-quantized-program-review-002/qualification.json'),
    ('native_arena_managers', 'native-furnished-manager-003/qualification.json'),
    ('native_arena_isolation', 'native-furnished-manager-isolation-003/qualification.json'),
    ('native_furnished_workflow', 'native-furnished-workflow-004/qualification.json'),
    ('native_interactive_skills', 'native-furnished-interactive-002/qualification.json'),
    ('native_token_integrity', 'native-token-integrity-001/qualification.json'),
    ('strict_native_campaign', 'native-quantized-program-review-003/qualification.json'),
    ('adaptive_campaign', 'adaptive-scientific-campaign-003/run.json'),
    ('adaptive_strict_assessment', 'adaptive-scientific-review-004/qualification.json'),
    ('paired_visual_science', 'structured-visual-science-001/run.json'),
    ('scientific_consequence_explainer', 'scientific-consequence-003/qualification.json'),
    ('mpm_convergence', 'mpm-gs-convergence-001/run.json'),
    ('biology_repeat', 'biology-agent-repeat-002/run.json'),
    ('portable_correspondence', 'portable-replay-assessment-003/qualification.json'),
)


def receipt(root, relative):
    root = Path(root).resolve()
    path = (root / relative).resolve()
    if not path.is_relative_to(root):
        raise ValueError('Receipt must remain inside this package')
    result = dict(path=relative, present=False, live_execution_inferred=False)
    try:
        raw = path.read_bytes()
        data = json.loads(raw)
        if not isinstance(data, dict):
            raise ValueError('Object receipt required')
        checks = data.get('checks', [])
        if isinstance(checks, dict):
            flags = list(checks.values())
        elif isinstance(checks, list):
            flags = [c.get('passed') if isinstance(c, dict) else None for c in checks]
        else:
            raise ValueError('Known receipt checks required')
        result.update(present=True, sha256=hashlib.sha256(raw).hexdigest(),
                      declared_status=data.get('status'),
                      checks_passed=sum(v is True for v in flags),
                      checks_failed=sum(v is False for v in flags),
                      checks_unclassified=sum(type(v) is not bool for v in flags))
        for key in ('scientific_valid_episodes', 'scientific_invalid_episodes',
                    'scientific_unscored_episodes', 'scientific_success_qualified',
                    'execution_integrity_passed', 'physical_qualification', 'error'):
            if key in data:
                result[key] = data[key]
    except FileNotFoundError:
        pass
    except (OSError, ValueError, TypeError) as exc:
        result['read_error'] = repr(exc)
    return result


def process_identity(root, job, proc_root=Path('/proc')):
    """Point-in-time check only; neither a PID nor an exit receipt proves success."""
    root = Path(root).resolve()
    pid, ticks, command = (job.get(k) for k in ('pid', 'start_ticks', 'command'))
    if type(pid) is not int or pid <= 1 or type(ticks) is not int or ticks <= 0 or not isinstance(command, list) or not command or any(not isinstance(v, str) for v in command):
        return dict(verified=False, status='invalid_recorded_identity')
    proc = Path(proc_root) / str(pid)
    try:
        fields = (proc / 'stat').read_text().rsplit(')', 1)[1].split()
        actual = [s.decode() for s in (proc / 'cmdline').read_bytes().split(b'\0') if s]
        same = int(fields[19]) == ticks and actual == command and (proc / 'cwd').resolve() == root
        if not same:
            return dict(verified=False, status='identity_mismatch')
        return dict(verified=fields[0] not in ('Z', 'X'), status='verified_live' if fields[0] not in ('Z', 'X') else 'exited')
    except FileNotFoundError:
        return dict(verified=False, status='not_observed')
    except (OSError, ValueError, IndexError, UnicodeError):
        return dict(verified=False, status='identity_unreadable')


def owner_snapshot(root, folder, proc_root=Path('/proc')):
    root = Path(root).resolve()
    folder = Path(folder).resolve()
    if not folder.is_relative_to(root / 'reports'):
        raise ValueError('Owned reports folder required')
    try:
        launch = json.loads((folder / 'launch.json').read_text())
        if not isinstance(launch, dict):
            raise ValueError('Object launch receipt required')
        jobs = launch.get('jobs', [])
        if not isinstance(jobs, list) or len(jobs) != 1 or not isinstance(jobs[0], dict):
            raise ValueError('One exact owner required')
        result = process_identity(root, jobs[0], proc_root)
        result.update(owner=folder.name, output=launch.get('output'), scientific_success_inferred=False)
        return result
    except (OSError, ValueError, TypeError, KeyError) as exc:
        return dict(owner=folder.name, verified=False, status='invalid_owner_record', error=repr(exc), scientific_success_inferred=False)


def health(url):
    parsed = urlparse(url)
    if parsed.scheme != 'http' or parsed.hostname != '127.0.0.1' or parsed.username or parsed.password or parsed.path != '/health' or parsed.query or parsed.fragment:
        raise ValueError('Exact loopback health URL required')
    try:
        with urlopen(url, timeout=3) as response:
            data = json.loads(response.read(262144))
        return dict(reachable=True, advertised=data, process_identity_verified=False,
                    scientific_success_inferred=False)
    except (OSError, ValueError) as exc:
        return dict(reachable=False, error=repr(exc), process_identity_verified=False,
                    scientific_success_inferred=False)


def snapshot(root, *, check_services=True):
    root = Path(root).resolve()
    owners = []
    # Inspect the recent development chain, retaining failed/retired owners too.
    for folder in sorted((root / 'reports').glob('development-owned-qualification-*')):
        try:
            if int(folder.name.rsplit('-', 1)[1]) < 44:
                continue
        except ValueError:
            continue
        owners.append(owner_snapshot(root, folder))
    return dict(schema_version='autolab-package-status-1', observed_utc=datetime.now(timezone.utc).isoformat(),
                scope='Point-in-time read-only inventory. Receipt status, process liveness and scientific qualification are separate.',
                services=[dict(name=name, url=page, **(health(url) if check_services else dict(reachable=None))) for name, url, page in SERVICES],
                receipts={name: receipt(root, 'reports/' + path) for name, path in RECEIPTS},
                owners=owners, launches_started=False, physics_started=False, inference_started=False,
                overall_goal_complete=False, tracker='docs/expansion-status.md')

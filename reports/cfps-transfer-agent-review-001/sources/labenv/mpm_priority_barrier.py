"""Resource-order barrier for fresh, unchanged MPM numerical attempts.

Exact owner exit permits scheduling only. It cannot establish scientific
success, replace a result, or relax an existing numerical acceptance limit.
"""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path

from .owned_command import run_owned
from .owned_job_dependency import wait_for_owner


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def guard_admission(root, admission_path, admission_sha256):
    root = Path(root).resolve()
    admission_path = Path(admission_path).resolve()
    if not admission_path.is_relative_to(root / 'reports') or sha(admission_path) != admission_sha256:
        raise ValueError('Exact report-local immutable barrier admission required')
    admission = json.loads(admission_path.read_text())
    if admission['schema_version'] != 'mpm-priority-barrier-1' or admission['scientific_success_inferred'] is not False:
        raise ValueError('Resource-only barrier admission required')
    for name, expected in admission['bound_files_sha256'].items():
        path = (root / name).resolve()
        if not path.is_relative_to(root) or sha(path) != expected:
            raise ValueError('Frozen MPM/barrier source or predecessor evidence changed: ' + name)
    for dependency in admission['dependencies']:
        path = (root / dependency['record']).resolve()
        if not path.is_relative_to(root / 'reports') or sha(path) != dependency['record_sha256']:
            raise ValueError('Exact scheduling dependency admission changed')
    command = admission['child_command']
    allowed = {'scripts/run_mpm_gs_convergence.py', 'scripts/run_mpm_contact_capacity_cycles.py'}
    if (not isinstance(command, list) or any(not isinstance(v, str) for v in command)
            or len(command) != 9 or command[1:4] != ['-X', 'faulthandler', '-u']
            or str(Path(command[4]).resolve().relative_to(root)) not in allowed
            or command[5] != '--after-owner-record' or command[7] != '--output'
            or Path(command[6]).resolve() not in {(root / row['record']).resolve() for row in admission['dependencies']}
            or Path(command[8]).resolve() != (root / admission['child_output']).resolve()):
        raise ValueError('Only the unchanged explicit numerical runner command is permitted')
    if sha(root / admission['previous_design']) != admission['expected_design_sha256']:
        raise ValueError('Original numerical design changed')
    return admission


def execute(root, admission_path, admission_sha256, *, waiter=wait_for_owner, runner=run_owned):
    root = Path(root).resolve()
    admission_path = Path(admission_path).resolve()
    admission = guard_admission(root, admission_path, admission_sha256)
    runtime = admission_path.parent / 'runtime.json'
    if runtime.exists():
        raise ValueError('Fresh barrier execution receipt required')
    report = dict(schema_version='mpm-priority-barrier-runtime-1', status='waiting_for_priority_owners',
                  admission_sha256=admission_sha256, dependencies=[], scientific_success_inferred=False,
                  started_utc=datetime.now(timezone.utc).isoformat(), child_started=False)

    def save():
        temporary = runtime.with_suffix('.tmp')
        temporary.write_text(json.dumps(report, indent=2, allow_nan=False) + '\n')
        temporary.replace(runtime)

    save()
    try:
        for dependency in admission['dependencies']:
            guard_admission(root, admission_path, admission_sha256)
            row = dict(record=dependency['record'], scientific_success_inferred=False)
            report['dependencies'].append(row)
            save()

            def observe(value):
                row['observation'] = value
                save()

            row['observation'] = waiter(root / dependency['record'], root=root, on_observation=observe)
            guard_admission(root, admission_path, admission_sha256)
            save()
        report.update(status='running_unchanged_numerical_child', child_started=True)
        save()
        result = runner(admission['child_command'], admission_path.parent / 'child', cwd=root)
        guard_admission(root, admission_path, admission_sha256)
        report['child_owner'] = result
        design = root / admission['child_output'] / 'design.json'
        report['same_original_numerical_design'] = design.is_file() and sha(design) == admission['expected_design_sha256']
        if not report['same_original_numerical_design']:
            raise ValueError('Fresh attempt did not retain the original numerical design')
        report['status'] = 'child_terminal_scientific_assessment_separate'
        code = result['returncode']
        return code if code >= 0 else 128 - code
    except BaseException as exc:
        report.update(status='failed_or_interrupted', error=repr(exc))
        raise
    finally:
        report['finished_utc'] = datetime.now(timezone.utc).isoformat()
        save()

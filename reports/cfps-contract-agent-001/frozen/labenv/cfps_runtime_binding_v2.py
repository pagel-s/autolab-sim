"""Explicit mixed Python roles for unchanged CFPS science/native inference.

The actor/reviewer use qualified isolated GCC Python. The unchanged token entry
really uses installed Python. No old canonical command is rewritten as evidence.
"""
import hashlib
import json
import os
from pathlib import Path

from .cfps_structured_terminal_v1 import campaign_command as science_command
from .cfps_structured_terminal_v1 import supervisor_command as old_supervisor_command
from .contact_acquisition_baseline_v1 import observed_generation

ROOT = Path(__file__).resolve().parents[1]
UNSET = ('PYTHONHOME', 'PYTHONMALLOC', 'PYTHONSTARTUP', 'PYTHONINSPECT', 'PYTHONOPTIMIZE', 'LD_PRELOAD')


def sha(path):
    value = hashlib.sha256()
    with Path(path).open('rb') as source:
        for block in iter(lambda: source.read(1024*1024), b''): value.update(block)
    return value.hexdigest()


def prepare_profile(*, root=ROOT):
    root = Path(root).resolve()
    gate_path = root/'reports/python-runtime-full-assessment-001/assessment.json'
    software_path = root/'reports/software-qualification-164/qualification.json'
    gate = json.loads(gate_path.read_bytes()); software = json.loads(software_path.read_bytes())
    if (gate.get('isolated_runtime_suite_passed') is not True or gate.get('returncode') != 0
        or gate.get('stopped') is not True or software.get('status') != 'passed'
        or any(software.get(key) != 0 for key in ('failures', 'errors', 'skipped'))
        or software.get('sources_unchanged_during_run') is not True):
        raise ValueError('The exact isolated-runtime qualification164 must pass first')
    actor = Path(gate['command'][0]); installed = root/'vendor/IsaacLab/.venv/bin/python'
    bootstrap = root/gate['bootstrap_path']; package_root = Path(gate['package_root'])
    if (sha(actor) != gate['runtime_sha256'] or sha(bootstrap) != gate['bootstrap_sha256']
        or actor != root/'.cache/python-stability-001/install/bin/python3.12'):
        raise ValueError('Qualified isolated runtime or bootstrap changed')
    environment = dict(gate['environment'])
    for key in UNSET: environment[key] = None
    return dict(schema_version='cfps-mixed-python-binding-2',
        roles={role: dict(executable=str(path), resolved_executable=str(path.resolve()), sha256=sha(path))
               for role, path in [('actor', actor), ('supervisor', actor), ('reviewer', actor), ('token', installed)]},
        bootstrap=dict(path=str(bootstrap), sha256=sha(bootstrap)), package_root=str(package_root),
        environment=environment,
        qualification_inputs={str(path.relative_to(root)): sha(path) for path in (gate_path, software_path)},
        builder_sources={name: sha(root/name) for name in ('labenv/cfps_runtime_binding_v2.py', 'scripts/prepare_cfps_runtime_profile_v2.py')},
        isolated_suite_test_count=software['test_count'], installed_runtime_modified=False,
        model_service_modified=False, old_runtime_crash_root_cause_identified=False,
        legacy_token_runtime_stability_qualified=False,
        scope='Explicit mixed execution roles; isolated actor/reviewer, real installed token worker. Scientific/provider contracts and native model service remain unchanged.')


def validate_profile(profile, *, root=ROOT):
    expected = prepare_profile(root=root)
    if profile != expected: raise ValueError('Exact runtime profile/current qualified bytes changed')
    return profile


def environment(profile, original=None):
    result = dict(os.environ if original is None else original)
    for key, value in profile['environment'].items():
        if value is None: result.pop(key, None)
        else: result[key] = value
    return result


def campaign_command(campaign, service, profile, *, configuration=None, max_output_tokens=512, root=ROOT):
    original = science_command(campaign, service, configuration=configuration, max_output_tokens=max_output_tokens, root=root)
    return [profile['roles']['actor']['executable'], *original[1:]]


def supervisor_command(owner_record, child, profile, *, root=ROOT):
    original = old_supervisor_command(owner_record, child, root=root)
    return [profile['roles']['supervisor']['executable'], *original[1:]]


def review_command(campaign, owner_record, output, profile_path, profile, *, wait=True, root=ROOT):
    command = [profile['roles']['reviewer']['executable'], '-X', 'faulthandler', '-u',
        str(Path(root).resolve()/'scripts/review_cfps_structured_terminal_v2.py'),
        '--campaign', str(Path(campaign).resolve()), '--owner-record', str(Path(owner_record).resolve()),
        '--output', str(Path(output).resolve()), '--runtime-profile', str(Path(profile_path).resolve())]
    if wait: command += ['--after-owner-record', str(Path(owner_record).resolve())]
    return command


def bind_host_role(observed, role, profile):
    pid = observed['pid']; proc = Path('/proc')/str(pid)
    before = (proc/'stat').read_text()
    executable = (proc/'exe').resolve()
    # Retain only declared runtime controls, never unrelated credentials.
    values = {}
    for item in (proc/'environ').read_bytes().split(b'\0'):
        if b'=' in item:
            key, value = item.split(b'=', 1)
            name = key.decode()
            if name in profile['environment']: values[name] = value.decode()
    selected = {key: values.get(key) for key in profile['environment']}
    observed = dict(observed, runtime=dict(role=role, executable=str(executable), executable_sha256=sha(executable),
        environment=selected, stat_before=before, stat_after=(proc/'stat').read_text()))
    validate_host_role(observed, role, profile)
    return observed


def validate_host_role(observed, role, profile):
    binding, actual = profile['roles'][role], observed['runtime']
    if (observed['command'][0] != binding['executable'] or actual['role'] != role
        or actual['executable'] != binding['resolved_executable'] or actual['executable_sha256'] != binding['sha256']
        or actual['environment'] != profile['environment']):
        raise ValueError('Actual host runtime role/executable/environment differs from explicit profile')
    frame = dict(observed, stat_before=actual['stat_before'], stat_after=actual['stat_after'])
    parent = int(observed['stat_before'].rsplit(')', 1)[1].split()[1])
    observed_generation(frame, observed['pid'], observed['start_ticks'], observed['command'], Path(observed['cwd']), parent_pid=parent)

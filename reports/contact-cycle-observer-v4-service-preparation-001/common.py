"""Reports-only exact admission/lifetime gates; no imports of simulator or app."""
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
PLAN = json.loads((HERE / 'plan.json').read_text())
PATHS = PLAN['paths']


def sha(data):
    return hashlib.sha256(data).hexdigest()


def path(name):
    value = (ROOT / name).resolve()
    if not value.is_relative_to(ROOT):
        raise ValueError('Preparation input escaped exact checkout')
    return value


def read(name, expected=None):
    raw = path(name).read_bytes()
    if expected is not None and sha(raw) != expected:
        raise ValueError('Exact retained bytes differ: ' + name)
    return json.loads(raw)


def require(condition, message):
    if not condition:
        raise ValueError(message)


def code_pins():
    return {str(p.relative_to(ROOT)): sha(p.read_bytes())
            for p in [HERE / name for name in
                      ('plan.json', 'common.py', 'launch.py', 'check.py')]}


def validate_gates():
    """No placeholders, synthetic approvals, source imports, HTTP, or launches."""
    for name, expected in PLAN['source_sha256'].items():
        require(sha(path(name).read_bytes()) == expected, 'Held source changed: ' + name)
    for key in ('runtime', 'bootstrap'):
        require(sha(path(PLAN[key]).read_bytes()) == PLAN[key + '_sha256'],
                'Exact GCC runtime/bootstrap changed')
    q = read(PATHS['software_gate'])
    require(q['status'] == 'passed' and q['production_full_suite_qualified'] is True
            and q['qualification_mode'] == 'fresh_process_per_test_module_v1'
            and q['production_scope'] is True and q['sources_unchanged_during_run'] is True
            and type(q['test_count']) is int and q['test_count'] > 1311
            and all(type(q[k]) is int and q[k] == 0 for k in ('failures', 'errors', 'skipped')),
            'Actual174 must be terminal passing, complete, source-stable software')
    for name, expected in PLAN['source_sha256'].items():
        if name == 'viewer/vendor/three-r128.min.js':
            # The whole-suite's declared inventory excludes this unchanged
            # vendored data asset. Its bytes are separately pinned, copied and
            # HTTP-compared; never describe it as a newly tested Python source.
            require(expected == '9274bbcec8d96168626c732b5d31c775aa8cfb7eaa0599bec0c175908a2c1ce2',
                    'Exact held Three.js asset required outside174 source inventory')
        else:
            require(q['source_sha256'].get(name) == expected,
                    'Exact service source not covered by174: ' + name)
    a = read(PATHS['runtime_assessment'])
    require(a['status'] == 'exited' and a['returncode'] == 0
            and a['isolated_runtime_suite_passed'] is True
            and a['qualification_mode'] == q['qualification_mode']
            and a['runtime_sha256'] == PLAN['runtime_sha256']
            and a['bootstrap_sha256'] == PLAN['bootstrap_sha256']
            and a['long_lived_runtime_stability_established'] is False,
            'Actual011 isolated GCC software assessment required; no long-lived repair claim')
    review = read(PATHS['independent_review'])
    require(review['status'] == 'passed'
            and review['schema_version'] == 'python-runtime-independent-module-isolated-review-11'
            and review['full_module_isolated_software_qualified'] is True
            and review['test_count'] == q['test_count']
            and bool(review['checks']) and all(x['passed'] is True for x in review['checks']),
            'Actual independent011 complete passing retained-data review required')
    for key in ('software_gate', 'runtime_assessment'):
        require(review['input_sha256'].get(PATHS[key]) == sha(path(PATHS[key]).read_bytes()),
                'Independent011 is not bound to exact actual gate: ' + key)
    terminal_review = read(PATHS['postterminal_independent_review'])
    require(terminal_review['status'] == 'passed'
            and terminal_review['generation_count'] == len(q['module_inventory']) + 2
            and all(c['passed'] is True for c in terminal_review['checks'])
            and terminal_review['input_sha256'][PATHS['independent_review']]
            == sha(path(PATHS['independent_review']).read_bytes()),
            'Actual independent011 postterminal all-generation closure required')
    numerical_approval = read(PATHS['numerical_approval'], PLAN['numerical_approval_sha256'])
    require(numerical_approval['status'] == 'authorized_postterminal_V5_assessment_once'
            and numerical_approval['output'] == str(Path(PATHS['assessment']).parent)
            and numerical_approval['qualification_mode'] == 'fresh174_for_new_assessor_producer172_unchanged'
            and numerical_approval['physical_simulator_calls'] == numerical_approval['model_calls'] == 0
            and numerical_approval['missing_receipt_synthesis_allowed'] is False
            and numerical_approval['automatic_retries_allowed'] is False
            and numerical_approval['new_service_authorized'] is False
            and numerical_approval['posthoc_contract_explicit'] is True,
            'Separate root preassessment numerical approval required')
    for key in ('software_gate', 'independent_review', 'postterminal_independent_review'):
        require(numerical_approval['input_sha256'].get(PATHS[key])
                == sha(path(PATHS[key]).read_bytes()),
                'Numerical approval must pin exact174 and independent011')
    for field in ('input_sha256', 'source_sha256'):
        for name, expected in numerical_approval[field].items():
            require(sha(path(name).read_bytes()) == expected, 'Root numerical approval input/source changed: ' + name)
    v5 = read(PATHS['assessment'])
    require(v5['schema_version'] == 'native-contact-short-cycle-independent-audit-5'
            and v5['status'] == 'qualified_bounded_cpu_short_cycle'
            and v5['bounded_cpu_short_cycle_numerical_qualified'] is True
            and v5['force_acquisition_qualified'] is True
            and v5['posthoc_operational_audit'] is True
            and v5['numerical_method_and_limits_unchanged'] is True
            and v5['original_refusal_preserved'] is True
            and v5['prior_operational_refusal_preserved'] is True
            and v5['software_gate'] == PATHS['software_gate'],
            'Actual correctedV5 numerical/force PASS required; pure fixtures never suffice')
    require(v5['original_assessment_path'] == PATHS['original_assessment']
            and v5['prior_operational_assessment_path'] == PATHS['prior_operational_assessment'],
            'Both exact original failed assessments must remain in lineage')
    for key, schema, hash_field in (
            ('original_assessment', 'native-contact-short-cycle-independent-audit-3',
             'original_assessment_sha256'),
            ('prior_operational_assessment', 'native-contact-short-cycle-independent-audit-4',
             'prior_operational_assessment_sha256')):
        old = read(PATHS[key], v5[hash_field])
        require(old['schema_version'] == schema and old['status'] == 'not_qualified'
                and old['bounded_cpu_short_cycle_numerical_qualified'] is False
                and old['force_acquisition_qualified'] is False,
                'Original refusal changed or incorrectly qualified')
        require(old['input_sha256'].get(PATHS['campaign'] + '/qualification.json')
                == sha(path(PATHS['campaign'] + '/qualification.json').read_bytes()),
                'Original refusal does not bind exact145 campaign')
    aggregate = read(PATHS['campaign'] + '/qualification.json')
    require(aggregate['diagnostic_capture_complete'] is True
            and aggregate['status'] == 'completed_diagnostic_unqualified'
            and aggregate['actual_solver_step_calls'] == aggregate['solver_step_invocations_issued'] == 2160,
            'Actual complete145 producer capture required; producer qualification stays false')
    for name, expected in v5['input_sha256'].items():
        require(sha(path(name).read_bytes()) == expected, 'V5 input changed: ' + name)
    for name, expected in v5['review_source_sha256'].items():
        require(sha(path(name).read_bytes()) == expected, 'V5 assessor source changed: ' + name)
    service_approval = read(PATHS['service_approval'])
    require(service_approval['status'] == 'authorized_once_owner148_service003_port8812'
            and service_approval['owner'] == PATHS['owner']
            and service_approval['service'] == PATHS['service']
            and service_approval['catalog'] == PATHS['catalog']
            and service_approval['port'] == PLAN['port']
            and service_approval['no_existing_service_changes'] is True
            and service_approval['SDK_calls_authorized'] == service_approval['model_calls_authorized'] == 0
            and service_approval['preparation_sha256'] == code_pins()
            and service_approval['source_sha256'] == PLAN['source_sha256'],
            'Distinct exact root service approval required, binding this candidate and scope')
    required_gates = [PATHS[k] for k in
                      ('software_gate', 'runtime_assessment', 'independent_review', 'postterminal_independent_review',
                       'numerical_approval', 'assessment', 'original_assessment',
                       'prior_operational_assessment')]
    required_gates += [PATHS['campaign'] + '/qualification.json']
    require(set(service_approval['gate_sha256']) == set(required_gates),
            'Service approval gate membership must be exact')
    for name in required_gates:
        require(service_approval['gate_sha256'][name] == sha(path(name).read_bytes()),
                'Service approval gate bytes changed: ' + name)
    for left, right in ((review['reviewed_utc'], numerical_approval['utc']),
                        (numerical_approval['utc'], v5['assessed_utc']),
                        (v5['assessed_utc'], service_approval['utc'])):
        require(datetime.fromisoformat(left) <= datetime.fromisoformat(right),
                'Root numerical authorization/result/service authorization order differs')
    return dict(software=q, runtime=a, independent=review, numerical=v5,
                service_approval=service_approval,
                service_approval_sha256=sha(path(PATHS['service_approval']).read_bytes()))


def observe(pid, command, parent=None):
    """Two genuine host reads bind one live process generation, argv, cwd, PPID."""
    p = Path('/proc') / str(pid)
    before = (p / 'stat').read_text()
    argv = [v.decode() for v in (p / 'cmdline').read_bytes().split(b'\0') if v]
    cwd = str((p / 'cwd').resolve())
    executable = str((p / 'exe').resolve())
    after = (p / 'stat').read_text()
    first, last = [raw.rsplit(')', 1)[1].split() for raw in (before, after)]
    require(int(first[19]) == int(last[19]) and first[0] not in ('Z', 'X', 'x')
            and last[0] not in ('Z', 'X', 'x') and argv == command and cwd == str(ROOT)
            and int(first[1]) == int(last[1])
            and (parent is None or int(first[1]) == parent),
            'No exact live generation/argv/cwd/parent; preserve failure without retry')
    require(sha(Path(executable).read_bytes()) == PLAN['runtime_sha256'],
            'Actual process executable is not the selected GCC interpreter')
    return dict(pid=pid, start_ticks=int(first[19]), ppid=int(first[1]), argv=argv,
                cwd=cwd, executable=executable, raw_stat_before=before, raw_stat_after=after)


def service_commands():
    python = str(path(PLAN['runtime']))
    child = [python, '-B', '-X', 'faulthandler', '-u',
             str(path('scripts/serve_contact_cycles_v4.py')), '--output',
             str(path(PATHS['service'])), '--port', str(PLAN['port']), '--catalog',
             str(path(PATHS['catalog']))]
    outer = [python, '-B', '-S', '-u', str(path('scripts/run_owned_command.py')),
             '--output', str(path(PATHS['owner']) / 'command'), '--cwd', str(ROOT), '--', *child]
    return child, outer

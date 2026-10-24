"""Postterminal owner composition for structured CFPS, without inference.

Raw host observations bind recorded process generations; they do not certify
scientific judgment or cryptographically authenticate model generation.
"""
from copy import deepcopy
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import time

from .cfps_gym_v1 import TransferConfig
from .cfps_structured_audit_v1 import audit_campaign, token_command
from .contact_acquisition_baseline_v1 import observed_generation

ROOT = Path(__file__).resolve().parents[1]


def campaign_command(campaign, service, *, configuration=None, max_output_tokens=512, root=ROOT):
    root = Path(root).resolve(); config = TransferConfig(**(configuration or {}))
    if type(max_output_tokens) is not int or not 128 <= max_output_tokens <= 1024:
        raise ValueError('Explicit output token budget required')
    return [str(root/'vendor/IsaacLab/.venv/bin/python'), '-X', 'faulthandler', '-u',
        str(root/'scripts/run_cfps_structured_agent_v1.py'), '--output', str(Path(campaign).resolve()),
        '--service', str(Path(service).resolve()), '--conditioning', config.conditioning, '--targets', *config.targets,
        '--acquisition-budget', str(config.acquisition_budget), '--decision-budget', str(config.decision_budget),
        '--acquisition-cost', str(config.acquisition_cost), '--decision-cost', str(config.decision_cost),
        '--output-tokens', str(max_output_tokens)]


def supervisor_command(owner_record, child, *, root=ROOT):
    root = Path(root).resolve()
    return [str(root/'vendor/IsaacLab/.venv/bin/python'), '-X', 'faulthandler', '-u',
        str(root/'scripts/run_owned_command.py'), '--output', str(Path(owner_record).resolve().parent/'command'),
        '--cwd', str(root), '--', *child]


def capture_generation(pid, ticks, command, *, root=ROOT, parent_pid=None):
    if type(pid) is not int or pid <= 1 or type(ticks) is not int or ticks <= 0:
        raise ValueError('Exact positive host process generation required')
    root = Path(root).resolve(); proc = Path('/proc')/str(pid)
    descriptor = os.pidfd_open(pid)
    try:
        before = (proc/'stat').read_text()
        argv = [v.decode() for v in (proc/'cmdline').read_bytes().split(b'\0') if v]
        cwd = (proc/'cwd').resolve()
        after = (proc/'stat').read_text()
        again = [v.decode() for v in (proc/'cmdline').read_bytes().split(b'\0') if v]
        if argv != command or again != command or cwd != root or (proc/'cwd').resolve() != root:
            raise ValueError('Live process argv or workspace differs from exact launch')
        row = dict(pid=pid, start_ticks=ticks, command=argv, cwd=str(cwd), stat_before=before,
                   stat_after=after, observed_live=True)
        observed_generation(row, pid, ticks, command, root, parent_pid=parent_pid)
        return row
    finally:
        os.close(descriptor)


def active_generation(pid, ticks):
    try:
        fields = (Path('/proc')/str(pid)/'stat').read_text().rsplit(')', 1)[1].split()
    except FileNotFoundError:
        return False
    return int(fields[19]) == ticks and fields[0] not in ('Z', 'X', 'x')


def _snapshot(raw):
    return dict(record=json.loads(raw), raw=raw.decode(), sha256=hashlib.sha256(raw).hexdigest())


def capture_outer(owner_record, *, root=ROOT, timeout=30):
    owner_record = Path(owner_record).resolve(); raw_launch = owner_record.read_bytes()
    launch = json.loads(raw_launch)
    if len(launch.get('jobs', [])) != 1: raise ValueError('One exact supervisor required')
    job = launch['jobs'][0]; until = time.monotonic()+timeout
    while True:
        supervisor = capture_generation(job['pid'], job['start_ticks'], job['command'], root=root)
        try:
            raw = (owner_record.parent/'command/owner.json').read_bytes(); live = json.loads(raw)
            if live.get('status') == 'running' and 'owned_start_ticks' in live:
                child = capture_generation(live['owned_pid'], live['owned_start_ticks'], live['command'],
                    root=root, parent_pid=job['pid'])
                return dict(schema_version='cfps-structured-owner-observation-1',
                    observed_utc=datetime.now(timezone.utc).isoformat(), launch=_snapshot(raw_launch),
                    child_owner=_snapshot(raw), supervisor=supervisor, child=child)
            if live.get('status') not in ('starting', 'running'):
                raise ValueError('Cannot manufacture a preterminal observation after actor exit')
        except FileNotFoundError:
            pass
        if time.monotonic() >= until: raise ValueError('Actor live generation was not observable')
        time.sleep(.05)


def capture_token(campaign, parent_pid, *, root=ROOT):
    campaign = Path(campaign).resolve()
    raw = (campaign/'token-command/owner.json').read_bytes(); owner = json.loads(raw)
    if owner.get('status') != 'running' or 'owned_start_ticks' not in owner:
        return None
    if owner['coordinator_pid'] != parent_pid: raise ValueError('Token worker belongs to another coordinator')
    child = capture_generation(owner['owned_pid'], owner['owned_start_ticks'], owner['command'],
                               root=root, parent_pid=parent_pid)
    return dict(observed_utc=datetime.now(timezone.utc).isoformat(), owner=_snapshot(raw), child=child)


def _clean(life):
    return (life.get('status') == 'exited' and type(life.get('returncode')) is int and life['returncode'] == 0
        and life.get('stopped') is True and life.get('termination_signal') is None
        and life.get('interruption_signal') is None and not life.get('forced_kill'))


def _bound_snapshot(snapshot):
    return (type(snapshot.get('raw')) is str and hashlib.sha256(snapshot['raw'].encode()).hexdigest() == snapshot['sha256']
            and json.loads(snapshot['raw']) == snapshot['record'])


def _within(observed, life):
    values = [datetime.fromisoformat(v) for v in (life['started_utc'], observed, life['finished_utc'])]
    return all(v.tzinfo is not None for v in values) and values[0] <= values[1] <= values[2]


def owner_checks(launch, life, proof, token_life, token_proof, run, design, *, campaign, owner_record, root=ROOT):
    root = Path(root).resolve(); campaign = Path(campaign).resolve(); owner_record = Path(owner_record).resolve()
    checks, error = [], None
    def check(name, value): checks.append(dict(name=name, passed=bool(value)))
    try:
        child = campaign_command(campaign, design['model_service'], configuration=design['configuration'],
                                 max_output_tokens=design['max_output_tokens'], root=root)
        supervisor = supervisor_command(owner_record, child, root=root)
        jobs = launch.get('jobs', [])
        if len(jobs) != 1: raise ValueError('One exact outer supervisor required')
        job = jobs[0]
        for pid, ticks in [(job['pid'], job['start_ticks']), (life['owned_pid'], life['owned_start_ticks']),
                           (token_life['owned_pid'], token_life['owned_start_ticks'])]:
            if type(pid) is not int or pid <= 1 or type(ticks) is not int or ticks <= 0:
                raise ValueError('Strict positive generation identities required')
        check('exact_canonical_campaign_service_configuration_and_outer_cwd', launch['output'] == str(campaign)
            and job['command'] == supervisor and life['command'] == child
            and life['coordinator_pid'] == job['pid'] and life['owned_pid'] == run['coordinator_pid'])
        check('original_live_launch_and_owner_bytes_bound', proof['schema_version'] == 'cfps-structured-owner-observation-1'
            and _bound_snapshot(proof['launch']) and proof['launch']['record'] == launch
            and _bound_snapshot(proof['child_owner']))
        observed_generation(proof['supervisor'], job['pid'], job['start_ticks'], supervisor, root)
        observed_generation(proof['child'], life['owned_pid'], life['owned_start_ticks'], child, root, parent_pid=job['pid'])
        live = proof['child_owner']['record']
        check('live_actor_receipt_matches_terminal_generation', live.get('status') == 'running'
            and live['coordinator_pid'] == job['pid'] and live['command'] == child
            and live['owned_pid'] == life['owned_pid'] and live['owned_start_ticks'] == life['owned_start_ticks']
            and live['started_utc'] == life['started_utc'])
        check('clean_actor_lifetime_and_preterminal_observation', _clean(life) and _within(proof['observed_utc'], life))
        expected_token = token_command(campaign, design['model_service'])
        check('exact_clean_owned_token_worker', _clean(token_life) and token_life['command'] == expected_token
            and token_life['coordinator_pid'] == life['owned_pid'])
        check('raw_live_token_owner_bytes_bound', _bound_snapshot(token_proof['owner']))
        observed_generation(token_proof['child'], token_life['owned_pid'], token_life['owned_start_ticks'],
                            expected_token, root, parent_pid=life['owned_pid'])
        live_token = token_proof['owner']['record']
        check('live_token_receipt_matches_terminal_generation', live_token.get('status') == 'running'
            and live_token['coordinator_pid'] == life['owned_pid'] and live_token['command'] == expected_token
            and live_token['owned_pid'] == token_life['owned_pid'] and live_token['owned_start_ticks'] == token_life['owned_start_ticks']
            and live_token['started_utc'] == token_life['started_utc'] and _within(token_proof['observed_utc'], token_life)
            and datetime.fromisoformat(life['started_utc']) <= datetime.fromisoformat(token_life['started_utc'])
            and datetime.fromisoformat(token_life['finished_utc']) <= datetime.fromisoformat(life['finished_utc']))
    except (ValueError, KeyError, TypeError, IndexError, OSError) as exc:
        error = repr(exc)
    return dict(passed=error is None and bool(checks) and all(c['passed'] for c in checks), checks=checks, error=error)


def mask_flags(value, passed):
    if isinstance(value, dict):
        return {key: False if not passed and item is True and (key.endswith(('_qualified', '_passed', '_established'))
                or key == 'recorded_source_recommendation_completed') else mask_flags(item, passed) for key, item in value.items()}
    if isinstance(value, list): return [mask_flags(v, passed) for v in value]
    return deepcopy(value)


def assess_terminal(campaign, owner_record, proof, token_proof, *, root=ROOT):
    root = Path(root).resolve(); campaign = Path(campaign).resolve(); owner_record = Path(owner_record).resolve()
    checks, inputs, base, error = [], {}, {}, None
    def check(name, value): checks.append(dict(name=name, passed=bool(value)))
    def read(path):
        path = Path(path).resolve()
        if not path.is_relative_to(root): raise ValueError('Owner audit input escaped repository')
        raw = path.read_bytes(); inputs[str(path.relative_to(root))] = hashlib.sha256(raw).hexdigest()
        return json.loads(raw)
    try:
        if not campaign.is_relative_to(root/'reports') or not owner_record.is_relative_to(root/'reports') or owner_record.name != 'launch.json':
            raise ValueError('Canonical report campaign and owner launch.json required')
        launch = read(owner_record); life = read(owner_record.parent/'command/owner.json')
        run = read(campaign/'run.json'); design = read(campaign/'design.json')
        token_life = read(campaign/'token-command/owner.json')
        bound = owner_checks(launch, life, proof, token_life, token_proof, run, design,
                             campaign=campaign, owner_record=owner_record, root=root)
        checks.extend(bound['checks'])
        if not bound['passed']: raise ValueError('Exact terminal ownership failed: '+str(bound['error']))
        for pid, ticks in [(launch['jobs'][0]['pid'], launch['jobs'][0]['start_ticks']),
                           (life['owned_pid'], life['owned_start_ticks']), (token_life['owned_pid'], token_life['owned_start_ticks'])]:
            check(f'generation-{pid}-{ticks}-no_longer_active', not active_generation(pid, ticks))
        required = {'labenv/cfps_structured_terminal_v1.py', 'scripts/review_cfps_structured_terminal_v1.py',
                    'labenv/contact_acquisition_baseline_v1.py', 'labenv/contact_protocol_assessment_v1.py',
                    'labenv/owned_job_dependency.py'}
        check('strict_wrapper_in_original_actor_admission', required.issubset(run['source_sha256']))
        for name, sha in {**run['source_sha256'], **run['input_sha256']}.items():
            for path in (root/name, campaign/'frozen'/name):
                path = path.resolve()
                if not path.is_relative_to(root): raise ValueError('Admitted source path escaped repository')
                raw = path.read_bytes(); actual = hashlib.sha256(raw).hexdigest()
                inputs[str(path.relative_to(root))] = actual
                check('current-byte-'+str(path.relative_to(root)), actual == sha)
        base = audit_campaign(campaign)
        check('fresh_independent_structured_campaign_replay', base['execution_integrity_passed'] is True)
        check('original_in_process_assessment_exactly_matches', read(campaign/'qualification.json') == base)
        for name, sha in base['input_sha256'].items():
            path = (campaign/name).resolve()
            if not path.is_relative_to(campaign): raise ValueError('Campaign assessment input escaped its folder')
            raw = path.read_bytes(); actual = hashlib.sha256(raw).hexdigest()
            inputs[str(path.relative_to(root))] = actual; check('base-byte-'+name, actual == sha)
    except (OSError, ValueError, KeyError, TypeError, IndexError) as exc:
        error = repr(exc)
    passed = error is None and bool(checks) and all(c['passed'] for c in checks)
    return dict(schema_version='cfps-structured-terminal-review-1', status='passed' if passed else 'failed',
        execution_integrity_passed=passed, terminal_supervisor_qualified=passed,
        recorded_source_recommendation_completed=passed and base.get('recorded_source_recommendation_completed') is True,
        physical_execution_qualified=False, empirical_prediction_qualified=False,
        new_biological_discovery_qualified=False, causal_agent_benefit_qualified=False,
        evaluator_only=True, never_agent_input=True, model_inference_started=False, gpu_started=False,
        assessment=mask_flags(base, passed), checks=checks, error=error, input_sha256=inputs, scope=__doc__)

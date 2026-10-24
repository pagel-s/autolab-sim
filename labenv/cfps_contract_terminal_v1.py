"""Exact mixed-runtime owner closure for an explicit versioned CFPS actor contract.

Original selected commands and unchanged Gym execution receipts remain separate.
No legacy canonical argv or evidence is rewritten to admit this new entry point.
"""
from datetime import datetime
import hashlib
import json
from pathlib import Path

from .cfps_runtime_binding_v2 import ROOT, supervisor_command, validate_host_role, validate_profile
from .cfps_actor_contract_v1 import get_contract
from .cfps_gym_v1 import TransferConfig
from .cfps_contract_audit_v1 import audit_campaign, token_command
from .cfps_structured_terminal_v1 import (_bound_snapshot, _clean, _within, active_generation,
    capture_outer as generation_outer, capture_token as generation_token, mask_flags)
from .cfps_runtime_binding_v2 import bind_host_role
from .contact_acquisition_baseline_v1 import observed_generation


def campaign_command(campaign, service, profile, *, actor_contract, configuration=None, max_output_tokens=512, root=ROOT):
    root = Path(root).resolve(); contract = get_contract(actor_contract)
    config = TransferConfig(**(configuration or {}))
    if type(max_output_tokens) is not int or not 128 <= max_output_tokens <= 1024:
        raise ValueError('Explicit output token budget required')
    return [profile['roles']['actor']['executable'], '-X', 'faulthandler', '-u',
        str(root/'scripts/run_cfps_contract_agent_v1.py'), '--output', str(Path(campaign).resolve()),
        '--service', str(Path(service).resolve()), '--actor-contract', contract.name,
        '--conditioning', config.conditioning, '--targets', *config.targets,
        '--acquisition-budget', str(config.acquisition_budget), '--decision-budget', str(config.decision_budget),
        '--acquisition-cost', str(config.acquisition_cost), '--decision-cost', str(config.decision_cost),
        '--output-tokens', str(max_output_tokens)]


def review_command(campaign, owner_record, output, profile_path, profile, *, actor_contract, wait=True, root=ROOT):
    contract = get_contract(actor_contract)
    command = [profile['roles']['reviewer']['executable'], '-X', 'faulthandler', '-u',
        str(Path(root).resolve()/'scripts/review_cfps_contract_terminal_v1.py'),
        '--campaign', str(Path(campaign).resolve()), '--owner-record', str(Path(owner_record).resolve()),
        '--output', str(Path(output).resolve()), '--runtime-profile', str(Path(profile_path).resolve()),
        '--actor-contract', contract.name]
    if wait: command += ['--after-owner-record', str(Path(owner_record).resolve())]
    return command


def capture_outer(owner_record, profile):
    proof = generation_outer(owner_record)
    proof['supervisor'] = bind_host_role(proof['supervisor'], 'supervisor', profile)
    proof['child'] = bind_host_role(proof['child'], 'actor', profile)
    return proof


def capture_token(campaign, parent_pid, profile):
    proof = generation_token(campaign, parent_pid)
    if proof is not None: proof['child'] = bind_host_role(proof['child'], 'token', profile)
    return proof


def owner_checks(launch, life, proof, token_life, token_proof, run, design, profile, *, campaign, owner_record, root=ROOT):
    root = Path(root).resolve(); campaign = Path(campaign).resolve(); owner_record = Path(owner_record).resolve()
    checks, error = [], None
    def check(name, value): checks.append(dict(name=name, passed=bool(value)))
    try:
        child = campaign_command(campaign, design['model_service'], profile, configuration=design['configuration'],
                                 max_output_tokens=design['max_output_tokens'], actor_contract=design['actor_contract'], root=root)
        supervisor = supervisor_command(owner_record, child, profile, root=root)
        if len(launch.get('jobs', [])) != 1: raise ValueError('One exact mixed-runtime supervisor required')
        job = launch['jobs'][0]
        for pid, ticks in [(job['pid'], job['start_ticks']), (life['owned_pid'], life['owned_start_ticks']),
                           (token_life['owned_pid'], token_life['owned_start_ticks'])]:
            if type(pid) is not int or pid <= 1 or type(ticks) is not int or ticks <= 0:
                raise ValueError('Positive exact generation required')
        check('explicit_contract_outer_and_actor_commands_not_legacy_canonical', launch['output'] == str(campaign)
            and job['command'] == supervisor and life['command'] == child
            and life['coordinator_pid'] == job['pid'] and life['owned_pid'] == run['coordinator_pid'])
        check('original_launch_and_live_owner_bytes', proof['schema_version'] == 'cfps-structured-owner-observation-1'
            and _bound_snapshot(proof['launch']) and proof['launch']['record'] == launch and _bound_snapshot(proof['child_owner']))
        observed_generation(proof['supervisor'], job['pid'], job['start_ticks'], supervisor, root)
        observed_generation(proof['child'], life['owned_pid'], life['owned_start_ticks'], child, root, parent_pid=job['pid'])
        validate_host_role(proof['supervisor'], 'supervisor', profile)
        validate_host_role(proof['child'], 'actor', profile)
        live = proof['child_owner']['record']
        check('live_actor_to_clean_terminal_generation', live.get('status') == 'running' and _clean(life)
            and live['coordinator_pid'] == job['pid'] and live['command'] == child
            and live['owned_pid'] == life['owned_pid'] and live['owned_start_ticks'] == life['owned_start_ticks']
            and live['started_utc'] == life['started_utc'] and _within(proof['observed_utc'], life))
        # Deliberately unchanged installed interpreter: v1 core audit must still
        # verify this real command. Never fabricate an isolated token receipt.
        expected_token = token_command(campaign, design['model_service'])
        check('actual_legacy_token_runtime_declared_and_clean', expected_token[0] == profile['roles']['token']['executable']
            and token_life['command'] == expected_token and _clean(token_life)
            and token_life['coordinator_pid'] == life['owned_pid'] and _bound_snapshot(token_proof['owner']))
        observed_generation(token_proof['child'], token_life['owned_pid'], token_life['owned_start_ticks'],
                            expected_token, root, parent_pid=life['owned_pid'])
        validate_host_role(token_proof['child'], 'token', profile)
        live_token = token_proof['owner']['record']
        check('live_token_to_clean_terminal_generation', live_token.get('status') == 'running'
            and live_token['coordinator_pid'] == life['owned_pid'] and live_token['command'] == expected_token
            and live_token['owned_pid'] == token_life['owned_pid'] and live_token['owned_start_ticks'] == token_life['owned_start_ticks']
            and live_token['started_utc'] == token_life['started_utc'] and _within(token_proof['observed_utc'], token_life)
            and datetime.fromisoformat(life['started_utc']) <= datetime.fromisoformat(token_life['started_utc'])
            and datetime.fromisoformat(token_life['finished_utc']) <= datetime.fromisoformat(life['finished_utc']))
    except (ValueError, KeyError, TypeError, IndexError, OSError) as exc:
        error = repr(exc)
    return dict(passed=error is None and bool(checks) and all(c['passed'] for c in checks), checks=checks, error=error)


def assess_terminal(campaign, owner_record, proof, token_proof, profile_path, reviewer, *, actor_contract, root=ROOT):
    root = Path(root).resolve(); campaign = Path(campaign).resolve(); owner_record = Path(owner_record).resolve()
    checks, inputs, base, error = [], {}, {}, None
    def check(name, value): checks.append(dict(name=name, passed=bool(value)))
    def read(path):
        path = Path(path).resolve()
        if not path.is_relative_to(root): raise ValueError('Mixed-runtime review input escaped repository')
        raw = path.read_bytes(); inputs[str(path.relative_to(root))] = hashlib.sha256(raw).hexdigest()
        return json.loads(raw)
    try:
        if not campaign.is_relative_to(root/'reports') or not owner_record.is_relative_to(root/'reports') or owner_record.name != 'launch.json':
            raise ValueError('Canonical report campaign/owner required')
        profile_path = Path(profile_path).resolve(); profile = validate_profile(read(profile_path), root=root)
        validate_host_role(reviewer, 'reviewer', profile)
        launch = read(owner_record); life = read(owner_record.parent/'command/owner.json')
        check('launch_bound_exact_profile', launch['runtime_binding'] == dict(path=str(profile_path), sha256=inputs[str(profile_path.relative_to(root))]))
        for name, sha in profile['qualification_inputs'].items():
            read(root/name); check('runtime-gate-'+name, inputs[name] == sha)
        run = read(campaign/'run.json'); design = read(campaign/'design.json')
        check('exact_requested_actor_contract', design['actor_contract'] == get_contract(actor_contract).name)
        token_life = read(campaign/'token-command/owner.json')
        bound = owner_checks(launch, life, proof, token_life, token_proof, run, design, profile,
                             campaign=campaign, owner_record=owner_record, root=root)
        checks.extend(bound['checks'])
        if not bound['passed']: raise ValueError('Explicit mixed-runtime owner binding failed: '+str(bound['error']))
        for pid, ticks in [(launch['jobs'][0]['pid'], launch['jobs'][0]['start_ticks']),
                           (life['owned_pid'], life['owned_start_ticks']), (token_life['owned_pid'], token_life['owned_start_ticks'])]:
            check(f'generation-{pid}-{ticks}-inactive', not active_generation(pid, ticks))
        required = {'labenv/cfps_contract_terminal_v1.py', 'scripts/review_cfps_contract_terminal_v1.py',
                    'labenv/cfps_actor_contract_v1.py', 'labenv/cfps_action_codec_v2.py',
                    'labenv/cfps_runtime_binding_v2.py', 'labenv/cfps_structured_terminal_v2.py',
                    'scripts/review_cfps_structured_terminal_v2.py', 'scripts/prepare_cfps_runtime_profile_v2.py',
                    'labenv/cfps_structured_terminal_v1.py', 'labenv/contact_acquisition_baseline_v1.py',
                    'labenv/contact_protocol_assessment_v1.py', 'labenv/owned_job_dependency.py'}
        check('runtime_wrapper_in_original_actor_source_admission', required.issubset(run['source_sha256']))
        for name, sha in {**run['source_sha256'], **run['input_sha256']}.items():
            for path in (root/name, campaign/'frozen'/name):
                path = path.resolve()
                if not path.is_relative_to(root): raise ValueError('Admitted source escaped repository')
                actual = hashlib.sha256(path.read_bytes()).hexdigest(); inputs[str(path.relative_to(root))] = actual
                check('current-byte-'+str(path.relative_to(root)), actual == sha)
        base = audit_campaign(campaign)
        check('explicit_contract_science_wire_and_actual_unmodified_token_audit', base['execution_integrity_passed'] is True)
        check('saved_core_assessment_exactly_matches', read(campaign/'qualification.json') == base)
        for name, sha in base['input_sha256'].items():
            path = (campaign/name).resolve()
            if not path.is_relative_to(campaign): raise ValueError('Core input escaped its campaign')
            actual = hashlib.sha256(path.read_bytes()).hexdigest(); inputs[str(path.relative_to(root))] = actual
            check('core-byte-'+name, actual == sha)
    except (OSError, ValueError, KeyError, TypeError, IndexError) as exc:
        error = repr(exc)
    passed = error is None and bool(checks) and all(c['passed'] for c in checks)
    return dict(schema_version='cfps-contract-terminal-review-1', actor_contract=actor_contract, status='passed' if passed else 'failed',
        execution_integrity_passed=passed, terminal_supervisor_qualified=passed, reviewer_terminal_qualified=False,
        recorded_source_recommendation_completed=passed and base.get('recorded_source_recommendation_completed') is True,
        physical_execution_qualified=False, empirical_prediction_qualified=False,
        new_biological_discovery_qualified=False, causal_agent_benefit_qualified=False,
        evaluator_only=True, never_agent_input=True, model_inference_started=False, gpu_started=False,
        legacy_token_runtime_stability_qualified=False, v1_outer_canonical_qualified=False,
        legacy_mixed_outer_canonical_qualified=False,
        assessment=mask_flags(base, passed), checks=checks, error=error, input_sha256=inputs, scope=__doc__)

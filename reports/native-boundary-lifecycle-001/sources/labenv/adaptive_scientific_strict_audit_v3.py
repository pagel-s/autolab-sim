"""Versioned strict assessment for the full-package actor088.

The actor's independently reconstructed scientific result is additionally bound
to a genuine preterminal owner observation and complete actual-token decoding.
Token consistency is not cryptographic authentication or scientific validity.
"""
from copy import deepcopy
from datetime import datetime
import hashlib
import json
from pathlib import Path

from .adaptive_scientific_campaign_audit import audit as base_audit
from .native_token_assessment import assess_text
from .adaptive_source_closure_v3 import application_dependencies, native_registry


def owner_binding_checks(launch, observed_launch, observed_owner, observation, terminal, campaign, design, *, root, folder):
    checks = []
    def check(name, value): checks.append(dict(name=name, passed=bool(value)))
    root = Path(root).resolve(); folder = Path(folder).resolve()
    jobs = launch['jobs']; processes = observation['processes']
    check('one_exact_launched_owner_and_two_observed_generations', len(jobs) == 1 and len(processes) == 2 and {p['role'] for p in processes} == {'supervisor', 'coordinator'})
    job = jobs[0]; supervisor = next(p for p in processes if p['role'] == 'supervisor'); coordinator = next(p for p in processes if p['role'] == 'coordinator')
    check('unchanged_live_observed_launch', launch == observed_launch)
    check('live_observation_is_resource_evidence_only', observation['schema_version'] == 'adaptive-live-owner-observation-1' and observation['status'] == 'live_owner_generations_verified' and observation['scientific_success_inferred'] is False)
    for row in (supervisor, coordinator):
        fields = row['stat'].rsplit(')', 1)[1].split()
        check(row['role'] + '_raw_stat_matches_observed_generation', int(row['stat'].split('(', 1)[0]) == row['pid'] and int(fields[19]) == row['start_ticks'] and fields[0] == row['state'] and fields[0] != 'Z' and type(row['start_ticks']) is int and row['start_ticks'] > 0)
        check(row['role'] + '_actual_observed_workspace', row['cwd'] == str(root))
    check('exact_launch_supervisor_pid_start_and_argv', supervisor['pid'] == job['pid'] == terminal['coordinator_pid'] == observed_owner['coordinator_pid'] and supervisor['start_ticks'] == job['start_ticks'] and supervisor['command'] == job['command'])
    check('exact_child_pid_start_and_argv_across_terminal_boundary', coordinator['pid'] == terminal['owned_pid'] == observed_owner['owned_pid'] == campaign['coordinator_pid'] and coordinator['start_ticks'] == terminal['owned_start_ticks'] == observed_owner['owned_start_ticks'] and coordinator['command'] == terminal['command'] == observed_owner['command'])
    child_ppid = int(coordinator['stat'].rsplit(')', 1)[1].split()[1])
    check('actual_observed_child_parent_generation', child_ppid == supervisor['pid'] and observed_owner['status'] == 'running')
    command = job['command']; separator = command.index('--')
    check('exact_supervisor_child_command_relationship', command[separator + 1:] == terminal['command'] and command[:5] == [str(root/'vendor/IsaacLab/.venv/bin/python'), '-X', 'faulthandler', '-u', str(root/'scripts/run_owned_command.py')])
    check('exact_supervisor_output_boundary', command[5:separator] == ['--output', str(root/'reports/development-owned-qualification-088/command')])
    child = terminal['command']; flags = child[5:]
    expected = {'--after-owner-record': str(root/'reports/development-owned-qualification-053/launch.json'), '--split': design['split'], '--seed': str(design['seed']), '--candidate-count': str(design['candidate_count']), '--budget': str(design['budget']), '--max-decisions': str(design['max_decisions']), '--output': str(folder)}
    check('exact_actor_entrypoint_and_reserved_arguments', child[:5] == [str(root/'vendor/IsaacLab/.venv/bin/python'), '-X', 'faulthandler', '-u', str(root/'scripts/run_adaptive_scientific_campaign_v3.py')] and len(flags) == 2 * len(expected) and len(set(flags[::2])) == len(expected) and dict(zip(flags[::2], flags[1::2])) == expected)
    check('clean_terminal_actor_lifetime', terminal['status'] == 'exited' and terminal['returncode'] == 0 and terminal['stopped'] is True and terminal.get('termination_signal') is None and not terminal.get('interruption_signal') and not terminal.get('forced_kill'))
    check('genuine_observation_precedes_actor_terminal_receipt', datetime.fromisoformat(observation['observed_utc']) <= datetime.fromisoformat(terminal['finished_utc']))
    return checks


def domain_checks(campaign, agent, design):
    domain = 'bear-recorded-specific-absorption'
    return [dict(name='exact_source_replay_provider_domain', passed=campaign['measurement_kind'] == agent['measurement_kind'] == design['measurement_kind'] == domain and all(t.get('public', {}).get('measurement_kind') == domain and (t['public']['measurement'] is None or t['public']['measurement']['source_kind'] == 'recorded_data') for t in agent['trials']))]


def mask_qualification_flags(value, passed):
    if isinstance(value, dict):
        return {key: (False if not passed and item is True and (key.endswith(('_qualified', '_passed', '_established', '_scientifically_valid')) or key == 'recommendation_scientifically_valid') else mask_qualification_flags(item, passed)) for key, item in value.items()}
    if isinstance(value, list): return [mask_qualification_flags(item, passed) for item in value]
    return deepcopy(value)


def audit(folder, root, owner_folder, observation_folder, token_folder):
    folder = Path(folder).resolve(); root = Path(root).resolve(); owner_folder = Path(owner_folder).resolve(); observation_folder = Path(observation_folder).resolve(); token_folder = Path(token_folder).resolve()
    checks = []; inputs = {}; error = None; base = {}; tokens = {}
    def check(name, value): checks.append(dict(name=name, passed=bool(value)))
    def read(path, raw=False):
        path = Path(path).resolve()
        if not path.is_relative_to(root): raise ValueError('Repository-owned captured evidence required')
        data = path.read_bytes(); inputs[str(path.relative_to(root))] = hashlib.sha256(data).hexdigest()
        return data if raw else json.loads(data)
    try:
        campaign = read(folder/'campaign.json'); agent = read(folder/'agent.json'); design = read(folder/'frozen/design.json')
        entries = ['scripts/run_adaptive_scientific_campaign_v3.py', 'labenv/adaptive_scientific_strict_audit_v3.py', 'labenv/adaptive_scientific_campaign_audit.py', 'labenv/adaptive_scientific_campaign.py', 'labenv/adaptive_material_provider.py']
        expected_sources = {str(path.relative_to(root)) for path in application_dependencies(root, entries)}
        check('fixed_preinference_owned_snapshot_includes_package_initializers_and_native_registry', set(campaign['source_sha256']).issubset(expected_sources) and set(read(folder/'frozen/native-application-registry.json')).issubset(campaign['source_sha256']) and read(folder/'frozen/native-application-registry.json') == [str(path.relative_to(root)) for path in native_registry(root)])
        check('preinference_source_inventory_and_actual_package_initializers_bound', read(folder/'frozen/application-source-inventory.json') == campaign['source_sha256'] and {'labenv/__init__.py', 'labenv/environment.py', 'labenv/scenario.py'}.issubset(campaign['source_sha256']))
        lineage = read(folder/'frozen/admission-lineage.json'); retired_folder = root/'reports/adaptive-package-admission-retirement-001'; retired = read(retired_folder/'qualification.json')
        for name, expected in retired['input_sha256'].items(): check('bound_intentional_zero_work_retirement_' + name, hashlib.sha256(read(retired_folder/name, True)).hexdigest() == expected)
        previous = root/'reports/adaptive-scientific-campaign-002'
        check('intentional_zero_work_retirement_without_choice_or_result_migration', lineage['previous_owner'] == '076' and lineage['previous_review_owner'] == '077' and lineage['new_owner'] == '088' and lineage['zero_calls_and_physics_before_retirement'] is True and lineage['no_model_choices_or_scientific_outputs_migrated'] is True and retired['status'] == 'all_exact_queued_owners_retired' and retired['order'] == ['077', '076'] and all(r['zero_actual_model_calls'] is True and r['zero_physical_trials'] is True and r['returncode'] == -2 for r in retired['results']) and hashlib.sha256(read(previous/'admission-snapshot.json', True)).hexdigest() == lineage['previous_admission_sha256'] and hashlib.sha256(read(retired_folder/'qualification.json', True)).hexdigest() == lineage['retirement_receipt_sha256'])
        check('same_unexecuted_candidate_identities_and_experiment_budgets', all(read(folder/'frozen'/name, True) == read(previous/'frozen'/name, True) for name in ('catalog-private.json', 'catalog-public.json', 'design.json')))
        launch = read(owner_folder/'launch.json'); terminal = read(owner_folder/'command/owner.json')
        observed_launch = read(observation_folder/'launch.json'); observed_owner = read(observation_folder/'owner-at-observation.json'); observation = read(observation_folder/'observation.json')
        for name, expected in observation['input_sha256'].items(): check('bound_live_observation_' + name, hashlib.sha256(read(observation_folder/name, True)).hexdigest() == expected)
        checks.extend(owner_binding_checks(launch, observed_launch, observed_owner, observation, terminal, campaign, design, root=root, folder=folder))
        checks.extend(domain_checks(campaign, agent, design))
        base = base_audit(folder, root, owner_folder)
        check('independent_complete_causal_physical_and_scientific_assessment', base['execution_integrity_passed'])
        for name, expected in base['input_sha256'].items(): check('bound_base_' + name, hashlib.sha256(read(root/name, True)).hexdigest() == expected)
        tokens = read(token_folder/'qualification.json')
        for name, expected in tokens['input_sha256'].items(): check('bound_token_review_' + name, hashlib.sha256(read(token_folder/name, True)).hexdigest() == expected)
        check('independent_token_review_passes_without_generation_or_physics', tokens['token_text_integrity_passed'] is True and tokens['inference_started'] is False and tokens['physics_started'] is False and tokens['scientific_success_qualified'] is False and tokens['generation_authentication_qualified'] is False)
        runtime = read(folder/'model-wire/runtime.json'); proof = read(folder/'model-wire/ready-proof.json'); preparation = read(folder/'model-wire/preparation.json')
        check('exact_actor_native_model_metadata', runtime['model'] == campaign['model'] == tokens['model'] and runtime['revision'] == campaign['model_revision'] == tokens['revision'] and runtime['model_sha256'] == tokens['model_sha256'] == preparation['gguf_sha256'] and runtime['native_pid'] == proof['pid'] and runtime['native_start_ticks'] == proof['start_ticks'])
        identity = dict(pid=proof['pid'], start_ticks=proof['start_ticks'], command=runtime['native_command'], model_mapped=True, cpu_only=True, owns_loopback=True)
        check('same_live_native_generation_at_independent_review', tokens['final_identity'] == identity)
        for name, expected in {**runtime['source_sha256'], **runtime['libraries']}.items():
            path = (root/name).resolve()
            if not path.is_relative_to(root): raise ValueError('Native source/library escapes repository')
            actual = hashlib.sha256(path.read_bytes()).hexdigest(); inputs[str(path.relative_to(root))] = actual
            check('native_source_or_library_' + name, actual == expected)
        requests = read(token_folder/'tokenizer-requests.json')
        check('only_actual_same_generation_tokenizer_routes', bool(requests) and all(r['route'] in ('/props', '/v1/models', '/tokenize', '/detokenize') and r['before'] == r['after'] == identity for r in requests))
        props_rows = [r for r in requests if r['method'] == 'GET' and r['route'] == '/props']
        model_rows = [r for r in requests if r['method'] == 'GET' and r['route'] == '/v1/models']
        if len(props_rows) != 1 or len(model_rows) != 1: raise ValueError('One actual native tokenizer metadata response required')
        props = props_rows[0]['response']; models = [r for r in model_rows[0]['response']['data'] if r['id'] == runtime['model']]
        check('independent_actual_vocabulary_model_and_EOS_metadata', len(models) == 1 and models[0]['meta']['n_vocab'] == tokens['vocabulary_size'] and props['model_alias'] == runtime['model'] and props['model_path'] == runtime['native_command'][runtime['native_command'].index('-m') + 1] and props['eos_token'] == tokens['eos_text'])
        eos_rows = [r for r in requests if r['route'] == '/tokenize' and r['payload'] == dict(content=props['eos_token'], add_special=False, parse_special=True)]
        check('independent_actual_EOS_ID', len(eos_rows) == 1 and eos_rows[0]['response']['tokens'] == [tokens['eos_id']])
        prefixes = tokens['original_prefixes']; paths = sorted((folder/'model-wire').glob('call-*/record.json')); expected_calls = [c for row in agent['decisions'] for c in row['calls']]
        check('full_terminal_call_set_not_only_a_successful_prefix', len(prefixes) == 1 and prefixes[0]['source'] == str((folder/'model-wire').relative_to(root)) and len(paths) == len(expected_calls) == campaign['model_calls'] == len(prefixes[0]['completed_call_prefix']) == len(tokens['assessments']) and bool(paths))
        prefix = prefixes[0]
        for name, expected in prefix['metadata_sha256'].items():
            raw = read(folder/'model-wire'/name, True); copied = read(token_folder/'prefixes/prefix-000'/name, True)
            check('exact_prefix_model_metadata_' + name, hashlib.sha256(raw).hexdigest() == expected and raw == copied)
        for index, path in enumerate(paths):
            source = read(path); entry = prefix['completed_call_prefix'][index]; copied_raw = read(token_folder/entry['path'], True); copied = json.loads(copied_raw)
            check(f'call{index}_exact_complete_terminal_record', source == copied and source['status'] == 'completed' and source['index'] == index and entry['source'] == str(path.relative_to(root)) and entry['sha256'] == hashlib.sha256(copied_raw).hexdigest())
            matching = [r for r in requests if r['route'] == '/detokenize' and r['payload'] == dict(tokens=source['native_response']['tokens'])]
            if not matching: raise ValueError('Actual generated token IDs were not independently detokenized')
            assessed = assess_text(source, matching[0]['response']['content'], vocabulary_size=tokens['vocabulary_size'], eos_id=tokens['eos_id'], eos_text=tokens['eos_text'])
            recorded = tokens['assessments'][index]
            check(f'call{index}_independently_redecoded_exact_agent_reply', assessed['token_text_integrity_passed'] and recorded['record'] == entry['path'] and recorded['assessment'] == assessed)
        check('retained_valid_ID_and_wrong_text_adversaries_rejected', {r['name'] for r in tokens['retained_mutations']} == {'out_of_vocabulary_token', 'substituted_valid_vocabulary_token', 'changed_native_and_agent_text'} and all(r['rejected'] is True for r in tokens['retained_mutations']))
    except (OSError, ValueError, KeyError, TypeError, IndexError, OverflowError, ZeroDivisionError, StopIteration) as exc:
        error = repr(exc); check('complete_strict_independent_evidence', False)
    passed = bool(checks) and all(row['passed'] for row in checks)
    result = mask_qualification_flags(base, passed)
    result.update(schema_version='adaptive-scientific-strict-review-3', status=base.get('status') if passed else 'not_qualified', outcome=base.get('outcome') if passed else 'unverified', execution_integrity_passed=passed,
                  strict_owner_and_native_wire_qualified=passed, token_text_integrity_passed=passed and tokens.get('token_text_integrity_passed', False),
                  comparative_acquisition_advantage_established=False, calibrated_uncertainty_qualified=False, discovery_established=False, model_generation_authentication_qualified=False,
                  checks=checks, error=error, input_sha256=inputs, audit_source_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(), scope=__doc__)
    return result

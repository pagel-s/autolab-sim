"""Public-only compact observation and existing-bin retrieval, not a scientist.

No imports from the acquisition engine, evaluator, numerical stack, or model
service. An eventual runner must independently authenticate the domain backend
and actual model wire; this module authenticates neither.
"""
from copy import deepcopy
import hashlib
import json
import math

VERSION = 'synthetic-xrd-public-tool-adapter-1'
MAX_READ_BINS = 128
STATE_FIELDS = {'schema_version', 'config', 'data_revision', 'observations',
    'analyses', 'time_spent_ticks', 'acquisitions_used', 'decisions_used', 'final',
    'terminated', 'truncated', 'available_actions', 'evidence_units',
    'private_evaluator_oracle_included'}
CONFIG_FIELDS = {'schema_version', 'phases', 'known_reference_mass_fractions',
    'windows', 'exposures', 'time_budget_ticks', 'acquisition_budget',
    'decision_budget', 'cost', 'declared_tick_duration_s', 'fit', 'scoring', 'scope'}
SCAN_FIELDS = {'id', 'specimen', 'window', 'exposure', 'edges_degree', 'counts',
    'instrument_model', 'provenance'}
ANALYSIS_FIELDS = {'id', 'mode', 'data_revision', 'calibration', 'estimate',
    'unknown_ids', 'reference_ids', 'new_observations', 'independent_preparations'}
ESTIMATE_FIELDS = {'anatase_mass_fraction', 'rutile_mass_fraction',
    'fitted_common_gain', 'poisson_deviance', 'detector_bins',
    'acquired_total_counts', 'basis_rank', 'basis_condition_number',
    'identifiability_and_uncertainty_certificate', 'assumed_offset_degree',
    'assumed_fwhm_degree', 'solver_success', 'solver_evaluations',
    'input_observation_ids', 'input_observation_sha256', 'fit_method',
    'uncertainty_coverage_qualified', 'confidence_interval', 'scope'}
CALIBRATION_FIELDS = {'offset_degree', 'fwhm_degree', 'fitted_common_gain',
    'poisson_deviance', 'acquired_total_counts', 'local_fit_jacobian_rank',
    'solver_success', 'solver_status', 'solver_evaluations',
    'input_observation_ids', 'input_observation_sha256',
    'uncertainty_coverage_qualified', 'confidence_interval', 'scope'}
DOMAIN_ACTIONS = {
    'acquire': ['action', 'specimen:unknown|reference', 'window:configuredID',
                'exposure:configuredValue'],
    'analyze': ['action', 'mode:nominal|reference_calibrated',
                'unknown_ids:nonemptyUnique', 'reference_ids:unique'],
    'report_fraction': ['action', 'anatase_mass_fraction:[0,1]',
                        'evidence_ids:acquiredIncludingUnknown'],
    'abstain': ['action']}


class PublicAdapterError(ValueError):
    pass


def canonical(value):
    try:
        return json.dumps(value, sort_keys=True, separators=(',', ':'),
                          allow_nan=False).encode('utf-8')
    except (ValueError, TypeError, OverflowError) as error:
        raise PublicAdapterError('Finite JSON evidence required') from error


def digest(value):
    return hashlib.sha256(canonical(value)).hexdigest()


def exact(value, fields, label):
    if type(value) is not dict or set(value) != set(fields):
        raise PublicAdapterError('Exact public ' + label + ' fields required')


def integer(value, label, minimum=0):
    if type(value) is not int or value < minimum:
        raise PublicAdapterError('Integer public ' + label + ' required')


def finite(value, label):
    if type(value) not in (int, float) or not math.isfinite(value):
        raise PublicAdapterError('Finite public ' + label + ' required')


def sha(value):
    if (type(value) is not str or len(value) != 64
            or any(c not in '0123456789abcdef' for c in value)):
        raise PublicAdapterError('Canonical SHA256 required')


def ids(value, available, label):
    if (type(value) is not list or any(type(x) is not str for x in value)
            or len(value) != len(set(value)) or any(x not in available for x in value)):
        raise PublicAdapterError('Unique acquired public ' + label + ' IDs required')


def validate_public_state(state):
    """Fail closed on schema extensions: no evaluator object can be projected.

    This is a disclosure/type boundary, not proof that a supplied public record
    came from the frozen simulator. Exact domain replay is a separate audit.
    """
    exact(state, STATE_FIELDS, 'state')
    canonical(state)
    if (state['schema_version'] != 'synthetic-xrd-public-state-1'
            or state['private_evaluator_oracle_included'] is not False):
        raise PublicAdapterError('Only original public-state-1 is admitted')
    config = state['config']
    exact(config, CONFIG_FIELDS, 'configuration')
    if (config['schema_version'] != 'synthetic-xrd-acquisition-contract-1'
            or config['phases'] != ['anatase', 'rutile']):
        raise PublicAdapterError('Exact frozen two-phase contract required')
    for key in ('time_budget_ticks', 'acquisition_budget', 'decision_budget'):
        integer(config[key], key, 1)
    exact(config['cost'], {'mount_ticks', 'dwell_ticks_per_bin_exposure',
                          'analysis_ticks'}, 'cost')
    for key, value in config['cost'].items():
        integer(value, key)
    finite(config['declared_tick_duration_s'], 'tick duration')
    if config['declared_tick_duration_s'] <= 0:
        raise PublicAdapterError('Positive declared tick duration required')
    if (type(config['known_reference_mass_fractions']) is not list
            or len(config['known_reference_mass_fractions']) != 2):
        raise PublicAdapterError('Declared two-phase reference required')
    for value in config['known_reference_mass_fractions']:
        finite(value, 'known reference composition')
    if (any(x < 0 for x in config['known_reference_mass_fractions'])
            or abs(sum(config['known_reference_mass_fractions']) - 1) > 1e-12):
        raise PublicAdapterError('Unit-sum declared reference required')
    if type(config['windows']) is not dict or not config['windows']:
        raise PublicAdapterError('Configured windows required')
    for name, window in config['windows'].items():
        if type(name) is not str or not name:
            raise PublicAdapterError('Named configured window required')
        exact(window, {'first_degree', 'last_degree', 'bins'}, 'window')
        integer(window['bins'], 'window bin count', 2)
        finite(window['first_degree'], 'window first angle')
        finite(window['last_degree'], 'window last angle')
        if not 0 < window['first_degree'] < window['last_degree'] < 180 or window['bins'] > 10000:
            raise PublicAdapterError('Admitted angular range required')
    if type(config['exposures']) is not list or not config['exposures']:
        raise PublicAdapterError('Declared exposures required')
    for exposure in config['exposures']:
        finite(exposure, 'exposure')
        if exposure <= 0 or exposure != int(exposure):
            raise PublicAdapterError('Positive whole exposure quanta required')
    if len(set(config['exposures'])) != len(config['exposures']):
        raise PublicAdapterError('Unique declared exposures required')
    exact(config['fit'], {'nominal_offset_degree', 'nominal_width_degree',
                          'offset_bounds_degree', 'width_bounds_degree'}, 'fit')
    for nominal, bound in (('nominal_offset_degree', 'offset_bounds_degree'),
                           ('nominal_width_degree', 'width_bounds_degree')):
        finite(config['fit'][nominal], nominal)
        values = config['fit'][bound]
        if type(values) is not list or len(values) != 2:
            raise PublicAdapterError('Declared fit bounds required')
        for value in values:
            finite(value, bound)
        if not values[0] <= config['fit'][nominal] <= values[1] or values[0] >= values[1]:
            raise PublicAdapterError('Nominal setting inside declared fit bounds required')
    exact(config['scoring'], {'fraction_absolute_tolerance'}, 'scoring')
    finite(config['scoring']['fraction_absolute_tolerance'], 'scoring tolerance')
    if type(config['scope']) is not str or type(state['evidence_units']) is not str:
        raise PublicAdapterError('Public scope and evidence-unit text required')
    for key in ('data_revision', 'time_spent_ticks', 'acquisitions_used', 'decisions_used'):
        integer(state[key], key)
    for key in ('terminated', 'truncated'):
        if type(state[key]) is not bool:
            raise PublicAdapterError('Boolean episode terminal flags required')
    if (state['available_actions'] != DOMAIN_ACTIONS
            or type(state['observations']) is not list
            or type(state['analyses']) is not list):
        raise PublicAdapterError('Complete unchanged domain action catalog and evidence lists required')
    scans = {}
    for scan in state['observations']:
        exact(scan, SCAN_FIELDS, 'scan')
        if (type(scan['id']) is not str or not scan['id'] or scan['id'] in scans
                or scan['specimen'] not in ('unknown', 'reference')
                or type(scan['window']) is not str or scan['window'] not in config['windows']
                or type(scan['instrument_model']) is not str):
            raise PublicAdapterError('Unique acquired scan identity/settings required')
        finite(scan['exposure'], 'acquired exposure')
        if scan['exposure'] not in config['exposures']:
            raise PublicAdapterError('Acquired exposure must be configured')
        bins = config['windows'][scan['window']]['bins']
        if (type(scan['counts']) is not list or len(scan['counts']) != bins
                or type(scan['edges_degree']) is not list or len(scan['edges_degree']) != bins + 1):
            raise PublicAdapterError('Complete counts and bin edges required')
        for value in scan['counts']:
            integer(value, 'acquired count')
        for value in scan['edges_degree']:
            finite(value, 'acquired edge')
        if (any(a >= b for a, b in zip(scan['edges_degree'], scan['edges_degree'][1:]))
                or scan['edges_degree'][0] != config['windows'][scan['window']]['first_degree']
                or scan['edges_degree'][-1] != config['windows'][scan['window']]['last_degree']):
            raise PublicAdapterError('Ordered complete configured edge range required')
        exact(scan['provenance'], {'provider_sha256', 'acquisition_kind',
                                  'empirical', 'independent_preparations'}, 'scan provenance')
        sha(scan['provenance']['provider_sha256'])
        if (scan['provenance']['acquisition_kind'] != 'fresh_synthetic_conditional_Poisson'
                or scan['provenance']['empirical'] is not False
                or type(scan['provenance']['independent_preparations']) is not int
                or scan['provenance']['independent_preparations'] != 0):
            raise PublicAdapterError('Original synthetic technical-acquisition provenance required')
        scans[scan['id']] = scan
    if state['data_revision'] != len(scans) or state['acquisitions_used'] != len(scans):
        raise PublicAdapterError('Current data revision/acquisition count must match complete acquired list')
    analysis_ids = set()
    for analysis in state['analyses']:
        exact(analysis, ANALYSIS_FIELDS, 'analysis')
        if (type(analysis['id']) is not str or not analysis['id'] or analysis['id'] in analysis_ids
                or analysis['mode'] not in ('nominal', 'reference_calibrated')):
            raise PublicAdapterError('Unique analysis identity/mode required')
        integer(analysis['data_revision'], 'analysis data revision')
        if analysis['data_revision'] > state['data_revision']:
            raise PublicAdapterError('Analysis cannot use a future data revision')
        ids(analysis['unknown_ids'], scans, 'unknown')
        ids(analysis['reference_ids'], scans, 'reference')
        if (not analysis['unknown_ids'] or any(scans[x]['specimen'] != 'unknown' for x in analysis['unknown_ids'])
                or any(scans[x]['specimen'] != 'reference' for x in analysis['reference_ids'])
                or type(analysis['new_observations']) is not int or analysis['new_observations'] != 0
                or type(analysis['independent_preparations']) is not int or analysis['independent_preparations'] != 0):
            raise PublicAdapterError('Actual acquired analysis inputs and zero new evidence required')
        estimate = analysis['estimate']
        exact(estimate, ESTIMATE_FIELDS, 'estimate')
        _validate_fit_record(estimate, analysis['unknown_ids'], scans)
        calibration = analysis['calibration']
        if calibration is not None:
            exact(calibration, CALIBRATION_FIELDS, 'calibration')
            _validate_fit_record(calibration, analysis['reference_ids'], scans)
        if ((analysis['mode'] == 'nominal' and (calibration is not None or analysis['reference_ids']))
                or (analysis['mode'] == 'reference_calibrated' and
                    (calibration is None or not analysis['reference_ids']))):
            raise PublicAdapterError('Actual analysis mode and acquired reference records must agree')
        analysis_ids.add(analysis['id'])
    final = state['final']
    if final is not None:
        if type(final) is not dict:
            raise PublicAdapterError('Original final command required')
        if final.get('action') == 'abstain':
            exact(final, {'action'}, 'unary abstention')
        elif final.get('action') == 'report_fraction':
            exact(final, {'action', 'anatase_mass_fraction', 'evidence_ids'}, 'final fraction command')
            finite(final['anatase_mass_fraction'], 'final reported fraction')
            ids(final['evidence_ids'], scans, 'final evidence')
            if (not 0 <= final['anatase_mass_fraction'] <= 1 or not final['evidence_ids']
                    or not any(scans[x]['specimen'] == 'unknown' for x in final['evidence_ids'])):
                raise PublicAdapterError('Actual final fraction/evidence required')
        else:
            raise PublicAdapterError('Original final action required')
    if (state['terminated'] != (final is not None)
            or state['truncated'] != (final is None and state['decisions_used'] >= config['decision_budget'])):
        raise PublicAdapterError('Current terminal flags must match original contract')
    return scans


def _validate_fit_record(record, input_ids, scans):
    if record['input_observation_ids'] != input_ids:
        raise PublicAdapterError('Actual fit input identities required')
    expected = {name: digest(scans[name]) for name in input_ids}
    if record['input_observation_sha256'] != expected:
        raise PublicAdapterError('Actual fit input object hashes required')
    if record['uncertainty_coverage_qualified'] is not False or record['confidence_interval'] is not None:
        raise PublicAdapterError('Unqualified interval coverage cannot be promoted')
    if type(record['solver_success']) is not bool:
        raise PublicAdapterError('Explicit actual solver result required')
    integers = {'acquired_total_counts', 'local_fit_jacobian_rank', 'solver_status',
                'solver_evaluations', 'detector_bins', 'basis_rank'}
    numeric = {'offset_degree', 'fwhm_degree', 'fitted_common_gain', 'poisson_deviance',
               'anatase_mass_fraction', 'rutile_mass_fraction', 'assumed_offset_degree',
               'assumed_fwhm_degree'}
    for name in integers & set(record):
        integer(record[name], name, -1 if name == 'solver_status' else 0)
    for name in numeric & set(record):
        finite(record[name], name)
    if 'basis_condition_number' in record and record['basis_condition_number'] is not None:
        finite(record['basis_condition_number'], 'basis condition number')
    if ('identifiability_and_uncertainty_certificate' in record
            and record['identifiability_and_uncertainty_certificate'] is not False):
        raise PublicAdapterError('Unqualified identifiability cannot be promoted')
    for name in {'scope', 'fit_method'} & set(record):
        if type(record[name]) is not str:
            raise PublicAdapterError('Public fit text must be a string')


def compact_effect(effect):
    """Keep every effect/error without echoing a prior retrieved vector."""
    required = {'accepted', 'effect', 'adapter_interaction_cost', 'domain_decision_cost',
                'new_observations', 'new_independent_preparations', 'time_cost_ticks'}
    optional = {'error', 'original_domain_receipt_sha256', 'observation_id', 'analysis_id', 'result'}
    if type(effect) is not dict or not required <= set(effect) or set(effect) - required - optional:
        raise PublicAdapterError('Exact adapter effect fields required')
    if type(effect['accepted']) is not bool or type(effect['effect']) is not str:
        raise PublicAdapterError('Typed adapter effect required')
    for name in required - {'accepted', 'effect'}:
        integer(effect[name], name)
    for name in {'error', 'observation_id', 'analysis_id'} & set(effect):
        if type(effect[name]) is not str:
            raise PublicAdapterError('Typed adapter effect text required')
    if 'original_domain_receipt_sha256' in effect:
        sha(effect['original_domain_receipt_sha256'])
    result = {name:deepcopy(value) for name, value in effect.items() if name != 'result'}
    if 'result' in effect:
        row = effect['result']
        exact(row, {'scan_id', 'start_bin', 'stop_bin_exclusive', 'counts', 'edges_degree',
            'original_observation_sha256', 'original_counts_sha256', 'original_edges_degree_sha256',
            'data_revision', 'returned_existing_acquisition', 'new_observations',
            'new_independent_preparations', 'time_cost_ticks', 'domain_decision_cost',
            'returned_slice_sha256'}, 'bin-read result')
        if type(row['scan_id']) is not str or row['returned_existing_acquisition'] is not True:
            raise PublicAdapterError('Typed existing acquired read identity required')
        for name in ('start_bin', 'stop_bin_exclusive', 'data_revision', 'new_observations',
                     'new_independent_preparations', 'time_cost_ticks', 'domain_decision_cost'):
            integer(row[name], name)
        count = row['stop_bin_exclusive'] - row['start_bin']
        if (not 1 <= count <= MAX_READ_BINS or type(row['counts']) is not list
                or type(row['edges_degree']) is not list
                or len(row['counts']) != count or len(row['edges_degree']) != count + 1
                or any(row[name] != 0 for name in ('new_observations',
                    'new_independent_preparations', 'time_cost_ticks', 'domain_decision_cost'))):
            raise PublicAdapterError('Bounded existing-data slice with zero acquisition costs required')
        for value in row['counts']:
            integer(value, 'read bin count')
        for value in row['edges_degree']:
            finite(value, 'read edge')
        for name in ('original_observation_sha256', 'original_counts_sha256',
                     'original_edges_degree_sha256', 'returned_slice_sha256'):
            sha(row[name])
        if row['returned_slice_sha256'] != digest({k:v for k, v in row.items() if k != 'returned_slice_sha256'}):
            raise PublicAdapterError('Returned acquired slice digest differs')
        result['existing_bins_read'] = {name:deepcopy(row[name]) for name in
            ('scan_id', 'start_bin', 'stop_bin_exclusive', 'returned_slice_sha256')}
    return result


def projection(state, *, interaction_budget, interactions_used, last_effect=None):
    scans = validate_public_state(state)
    integer(interaction_budget, 'adapter interaction budget', 1)
    integer(interactions_used, 'adapter interactions used')
    if interactions_used > interaction_budget:
        raise PublicAdapterError('Adapter interaction budget exceeded')
    scan_rows = []
    for scan in scans.values():
        scan_rows.append({name: deepcopy(scan[name]) for name in
            ('id', 'specimen', 'window', 'exposure', 'instrument_model', 'provenance')} | dict(
                bins=len(scan['counts']), first_edge_degree=scan['edges_degree'][0],
                last_edge_degree=scan['edges_degree'][-1], total_counts=sum(scan['counts']),
                minimum_bin_count=min(scan['counts']), maximum_bin_count=max(scan['counts']),
                observation_sha256=digest(scan), counts_sha256=digest(scan['counts']),
                edges_degree_sha256=digest(scan['edges_degree']),
                raw_arrays_omitted_from_prompt=True,
                raw_arrays_access='read_scan_bins; every acquired bin remains accessible'))
    payload = dict(schema_version=VERSION, config=deepcopy(state['config']),
        data_revision=state['data_revision'], observations=scan_rows,
        analyses=deepcopy(state['analyses']),
        time_spent_ticks=state['time_spent_ticks'], acquisitions_used=state['acquisitions_used'],
        decisions_used=state['decisions_used'], final=deepcopy(state['final']),
        terminated=state['terminated'], truncated=state['truncated'],
        available_actions=deepcopy(state['available_actions']),
        adapter_tools={'read_scan_bins': dict(fields=['action', 'scan_id', 'start_bin', 'count'],
            start_bin='zero-based acquired bin index', count_minimum=1,
            count_maximum=MAX_READ_BINS, out_of_range='refused, never clipped',
            effect='Read existing acquired data only; no acquisition, fit or physical operation.')},
        adapter_budget=dict(interactions_used=interactions_used,
            interaction_budget=interaction_budget,
            interactions_remaining=interaction_budget-interactions_used,
            exhausted=interactions_used >= interaction_budget,
            accounting='Every attempted domain command or bin read costs one adapter interaction. '
                       'This does not replace or enlarge original domain/time/acquisition budgets.'),
        last_effect=None if last_effect is None else compact_effect(last_effect),
        evidence_units=state['evidence_units'],
        original_public_state_sha256=digest(state),
        private_evaluator_oracle_included=False,
        scientific_claims=dict(empirical_validation=False, uncertainty_coverage_qualified=False,
            actual_model_wire_qualified=False, domain_execution_authenticated_by_adapter=False),
        projection_scope='All acquired IDs, full actual analyses and original public settings/actions retained. '
            'Raw count/edge arrays are explicitly represented by hashes/summaries and accessible by bounded reads. '
            'Fitted calibration is public acquired-data analysis, not latent instrument truth.')
    return payload


def projection_manifest(state, payload):
    scans = validate_public_state(state)
    if payload.get('original_public_state_sha256') != digest(state):
        raise PublicAdapterError('Projection and original public-state epochs differ')
    return dict(schema_version='synthetic-xrd-public-projection-manifest-1',
        original_public_state_sha256=digest(state), projection_sha256=digest(payload),
        complete_acquired_ids=list(scans), complete_analysis_ids=[x['id'] for x in state['analyses']],
        original_scan_sha256={name:digest(scan) for name, scan in scans.items()},
        original_analysis_sha256={x['id']:digest(x) for x in state['analyses']},
        domain_action_names=list(state['available_actions']),
        omitted_public_vector_fields=['observations[*].counts', 'observations[*].edges_degree'],
        omitted_public_vectors_retrievable=True, candidate_or_acquisition_filtering=False,
        domain_receipt_and_public_state_retention_required=True,
        evidence_kind='Public representation/retrieval manifest, not source authentication or model provenance.')


def read_scan_bins(state, command):
    scans = validate_public_state(state)
    exact(command, {'action', 'scan_id', 'start_bin', 'count'}, 'bin-read command')
    if (command['action'] != 'read_scan_bins' or type(command['scan_id']) is not str
            or command['scan_id'] not in scans):
        raise PublicAdapterError('Existing acquired scan identity required')
    integer(command['start_bin'], 'read start bin')
    integer(command['count'], 'read count', 1)
    scan = scans[command['scan_id']]
    stop = command['start_bin'] + command['count']
    if command['count'] > MAX_READ_BINS or stop > len(scan['counts']):
        raise PublicAdapterError('Read range must fit existing bins and declared maximum; no clipping')
    result = dict(scan_id=scan['id'], start_bin=command['start_bin'], stop_bin_exclusive=stop,
        counts=deepcopy(scan['counts'][command['start_bin']:stop]),
        edges_degree=deepcopy(scan['edges_degree'][command['start_bin']:stop+1]),
        original_observation_sha256=digest(scan),
        original_counts_sha256=digest(scan['counts']),
        original_edges_degree_sha256=digest(scan['edges_degree']),
        data_revision=state['data_revision'], returned_existing_acquisition=True,
        new_observations=0, new_independent_preparations=0, time_cost_ticks=0,
        domain_decision_cost=0)
    result['returned_slice_sha256'] = digest(result)
    return result


def context_admission(prompt_tokens, response_tokens, capacity):
    """A future runner supplies ACTUAL tokenizer counts, never a byte estimate."""
    integer(prompt_tokens, 'actual prompt token count', 1)
    integer(response_tokens, 'reserved output token count', 1)
    integer(capacity, 'pinned model context capacity', 1)
    if prompt_tokens + response_tokens > capacity:
        raise PublicAdapterError('Actual full prompt plus output exceeds context; no silent truncation')
    return dict(prompt_tokens=prompt_tokens, reserved_output_tokens=response_tokens,
                context_capacity=capacity, headroom_tokens=capacity-prompt_tokens-response_tokens,
                actual_tokenizer_exchange_required=True, silent_truncation=False)


def bounded_projection_bytes(payload, maximum_bytes):
    """Transport bound only, explicitly not a replacement for token preflight."""
    integer(maximum_bytes, 'projection byte capacity', 1)
    body = canonical(payload)
    if len(body) > maximum_bytes:
        raise PublicAdapterError('Complete projection exceeds byte bound; no fields/history dropped')
    return body


class PublicToolAdapter:
    """Only calls backend.observe()/step(); never touches latent or evaluator data."""
    def __init__(self, backend, *, interaction_budget=None):
        state = backend.observe()
        validate_public_state(state)
        if interaction_budget is None:
            # Admission depends only on public config. This permits one complete
            # read of every maximum-size admitted acquisition plus every domain
            # decision, without promising arbitrary repeated reads are free.
            pages = math.ceil(max(x['bins'] for x in state['config']['windows'].values()) / MAX_READ_BINS)
            interaction_budget = (state['config']['decision_budget']
                                  + state['config']['acquisition_budget'] * pages)
        integer(interaction_budget, 'adapter interaction budget', 1)
        self._backend = backend
        self._budget = interaction_budget
        self._used = 0
        self._last_effect = None
        self._transcript = []
        self._history = []

    def observe(self):
        payload = projection(self._backend.observe(), interaction_budget=self._budget,
                             interactions_used=self._used, last_effect=self._last_effect)
        payload['interaction_history'] = deepcopy(self._history)
        return payload

    def public_manifest(self):
        state = self._backend.observe()
        payload = self.observe()
        return projection_manifest(state, payload)

    def step(self, command):
        before = self._backend.observe()
        validate_public_state(before)
        canonical(command)
        if before['terminated'] or before['truncated'] or self._used >= self._budget:
            return dict(accepted=False, effect='adapter_refused',
                error='Episode terminal/truncated or adapter interaction budget exhausted',
                adapter_interaction_cost=0, domain_decision_cost=0, new_observations=0,
                new_independent_preparations=0, time_cost_ticks=0, public_state=self.observe())
        self._used += 1
        is_read = type(command) is dict and command.get('action') == 'read_scan_bins'
        original_receipt = None
        if is_read:
            try:
                result = read_scan_bins(before, command)
                effect = dict(accepted=True, effect='existing_scan_bin_read',
                    adapter_interaction_cost=1, domain_decision_cost=0,
                    new_observations=0, new_independent_preparations=0,
                    time_cost_ticks=0, result=result)
            except PublicAdapterError as error:
                effect = dict(accepted=False, effect='adapter_read_refused', error=str(error),
                    adapter_interaction_cost=1, domain_decision_cost=0,
                    new_observations=0, new_independent_preparations=0, time_cost_ticks=0)
            if digest(self._backend.observe()) != digest(before):
                raise PublicAdapterError('Existing-data retrieval changed domain state')
        else:
            original_receipt = self._backend.step(deepcopy(command))
            required = {'accepted', 'effect', 'new_observations',
                'new_independent_preparations', 'time_cost_ticks', 'decision_cost', 'public_state'}
            if (type(original_receipt) is not dict or not required <= set(original_receipt)
                    or set(original_receipt) - required - {'error', 'analysis', 'observation'}):
                raise PublicAdapterError('Original complete domain receipt fields required')
            validate_public_state(original_receipt['public_state'])
            if digest(original_receipt['public_state']) != digest(self._backend.observe()):
                raise PublicAdapterError('Domain receipt does not match current public state')
            if 'observation' in original_receipt:
                scans = {x['id']:x for x in original_receipt['public_state']['observations']}
                obs = original_receipt['observation']
                if type(obs) is not dict or obs.get('id') not in scans or digest(obs) != digest(scans[obs['id']]):
                    raise PublicAdapterError('Receipt observation differs from original public acquired object')
            if 'analysis' in original_receipt:
                analyses = {x['id']:x for x in original_receipt['public_state']['analyses']}
                row = original_receipt['analysis']
                if type(row) is not dict or row.get('id') not in analyses or digest(row) != digest(analyses[row['id']]):
                    raise PublicAdapterError('Receipt analysis differs from original public analysis object')
            effect = {name:deepcopy(original_receipt[name]) for name in
                      ('accepted', 'effect', 'new_observations', 'new_independent_preparations', 'time_cost_ticks')}
            effect.update(adapter_interaction_cost=1,
                domain_decision_cost=original_receipt['decision_cost'],
                original_domain_receipt_sha256=digest(original_receipt))
            for name in ('error',):
                if name in original_receipt:
                    effect[name] = deepcopy(original_receipt[name])
            for name in ('observation', 'analysis'):
                if name in original_receipt:
                    effect[name + '_id'] = original_receipt[name]['id']
        self._last_effect = deepcopy(effect)
        self._history.append(dict(command=deepcopy(command), effect=compact_effect(effect)))
        payload = self.observe()
        entry = dict(command=deepcopy(command), before_public_state_sha256=digest(before),
            original_domain_receipt=deepcopy(original_receipt),
            response=deepcopy(effect), projected_public_state=deepcopy(payload),
            manifest=self.public_manifest())
        self._transcript.append(entry)
        return deepcopy(effect) | {'public_state':payload}

    def audit_transcript(self):
        return deepcopy(self._transcript)


def audit_public_adapter_transcript(initial_state, transcript, *, interaction_budget):
    """Exact PUBLIC representation/retrieval replay, not a physics/wire audit.

    Domain receipts here are retained inputs. The returned complete domain
    trace must ALSO pass the frozen environment's independent strict replay
    against its privately admitted case before domain execution is qualified.
    No scan, RNG draw, fit, evaluator or model service is invoked here.
    """
    validate_public_state(initial_state)
    if type(transcript) is not list:
        raise PublicAdapterError('Complete adapter transcript list required')
    before = canonical(dict(initial=initial_state, transcript=transcript))
    domain_entries = []
    for entry in transcript:
        exact(entry, {'command', 'before_public_state_sha256', 'original_domain_receipt',
                      'response', 'projected_public_state', 'manifest'}, 'adapter transcript entry')
        if entry['original_domain_receipt'] is not None:
            domain_entries.append(dict(command=deepcopy(entry['command']),
                                       receipt=deepcopy(entry['original_domain_receipt'])))

    class RetainedPublicBackend:
        def __init__(self):
            self.state = deepcopy(initial_state)
            self.index = 0

        def observe(self):
            return deepcopy(self.state)

        def step(self, command):
            if self.index >= len(domain_entries):
                raise PublicAdapterError('Missing retained original domain receipt')
            entry = domain_entries[self.index]
            if canonical(command) != canonical(entry['command']):
                raise PublicAdapterError('Original domain command order differs')
            self.index += 1
            self.state = deepcopy(entry['receipt']['public_state'])
            return deepcopy(entry['receipt'])

    backend = RetainedPublicBackend()
    tool = PublicToolAdapter(backend, interaction_budget=interaction_budget)
    for index, entry in enumerate(transcript):
        previous = len(tool.audit_transcript())
        tool.step(entry['command'])
        actual = tool.audit_transcript()
        if len(actual) != previous + 1 or canonical(actual[-1]) != canonical(entry):
            raise PublicAdapterError('Exact public adapter replay differs at interaction ' + str(index))
    if backend.index != len(domain_entries):
        raise PublicAdapterError('Not every original domain receipt was consumed')
    if before != canonical(dict(initial=initial_state, transcript=transcript)):
        raise PublicAdapterError('Public adapter audit mutated retained inputs')
    return dict(status='qualified_exact_public_projection_and_bin_retrieval_replay',
        interactions_compared=len(transcript), domain_commands_retained=len(domain_entries),
        domain_trace_sha256=digest(domain_entries), original_domain_trace=domain_entries,
        original_domain_receipts_are_unauthenticated_inputs_to_this_audit=True,
        separate_strict_domain_replay_required=True, domain_execution_qualified=False,
        actual_model_wire_qualified=False, new_acquisitions=0, new_fits=0,
        new_independent_preparations=0, empirical_validation=False,
        transcript_sha256=digest(transcript), final_public_projection_sha256=digest(tool.observe()))

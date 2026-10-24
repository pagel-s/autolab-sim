"""Configurable synthetic acquisition/decision state; truth never enters public projection."""
from copy import deepcopy
from dataclasses import asdict, dataclass
import math
import numpy as np
from acquired_analysis import AtomicModel, calibrate_reference, digest, fit_unknown


@dataclass(frozen=True)
class EpisodeTruth:
    """Evaluator/acquisition-engine input only, never a public observation."""
    anatase_mass_fraction: float
    offset_degree: float
    fwhm_degree: float
    common_gain: float
    seed: int


def default_config():
    return dict(schema_version='synthetic-xrd-acquisition-contract-1',
        phases=['anatase', 'rutile'], known_reference_mass_fractions=[.5, .5],
        windows={'broad': dict(first_degree=15., last_degree=80., bins=3250),
                 'partial': dict(first_degree=25.63, last_degree=28.3, bins=267)},
        exposures=[1., 2., 4.], time_budget_ticks=10000, acquisition_budget=8,
        decision_budget=14, cost=dict(mount_ticks=100, dwell_ticks_per_bin_exposure=1,
                                      analysis_ticks=100), declared_tick_duration_s=.05,
        fit=dict(nominal_offset_degree=0., nominal_width_degree=.12,
                 offset_bounds_degree=[-.25, .25], width_bounds_degree=[.05, .35]),
        scoring=dict(fraction_absolute_tolerance=.03),
        scope='Synthetic two-known-crystalline-phase characterization only; idealized costs/noise/atomic physics. '
              'Partial windows may clip line area; no empirical device timing, phase truth or discovery claim.')


def validate_config(config):
    expected = {'schema_version', 'phases', 'known_reference_mass_fractions', 'windows',
                'exposures', 'time_budget_ticks', 'acquisition_budget', 'decision_budget',
                'cost', 'declared_tick_duration_s', 'fit', 'scoring', 'scope'}
    if (type(config) is not dict or set(config) != expected
            or config['schema_version'] != 'synthetic-xrd-acquisition-contract-1'):
        raise ValueError('Exact versioned public configuration fields required')
    if config['phases'] != ['anatase', 'rutile']:
        raise ValueError('Only exact currently qualified atomic prototype domain is supported')
    ref = np.asarray(config['known_reference_mass_fractions'], dtype=float)
    if ref.shape != (2,) or np.any(ref < 0) or not np.isfinite(ref).all() or abs(ref.sum() - 1) > 1e-12:
        raise ValueError('Explicit known reference composition required')
    for key in ('time_budget_ticks', 'acquisition_budget', 'decision_budget'):
        if type(config[key]) is not int or config[key] <= 0:
            raise ValueError('Positive integer budgets required')
    for value in config['cost'].values():
        if type(value) is not int or value < 0:
            raise ValueError('Nonnegative integer configured costs required')
    if set(config['cost']) != {'mount_ticks', 'dwell_ticks_per_bin_exposure', 'analysis_ticks'}:
        raise ValueError('Exact cost fields required')
    if not config['windows'] or not config['exposures']:
        raise ValueError('At least one admitted acquisition setting required')
    if len(set(config['exposures'])) != len(config['exposures']):
        raise ValueError('Exposure identities must be unambiguous')
    for value in config['exposures']:
        if type(value) not in (int, float) or not math.isfinite(value) or value <= 0 or value != int(value):
            raise ValueError('Positive whole exposure quanta required for exact configured costs')
    for key, row in config['windows'].items():
        if (type(key) is not str or not key or set(row) != {'first_degree', 'last_degree', 'bins'}
                or type(row['bins']) is not int or not 2 <= row['bins'] <= 10000
                or not all(type(row[k]) in (int, float) and math.isfinite(row[k])
                           for k in ('first_degree', 'last_degree'))
                or not 0 < row['first_degree'] < row['last_degree'] < 180):
            raise ValueError('Finite declared angular window/bin count required')
    fit = config['fit']
    if set(fit) != {'nominal_offset_degree', 'nominal_width_degree', 'offset_bounds_degree', 'width_bounds_degree'}:
        raise ValueError('Exact declared fit configuration fields required')
    for nominal, bound in (('nominal_offset_degree', 'offset_bounds_degree'),
                           ('nominal_width_degree', 'width_bounds_degree')):
        values = [fit[nominal], *fit[bound]]
        if (len(values) != 3 or not all(type(x) in (int, float) and math.isfinite(x) for x in values)
                or not values[1] < values[2] or not values[1] <= values[0] <= values[2]):
            raise ValueError('Finite nominal values inside declared fit-admission ranges required')
    tolerance = config['scoring'].get('fraction_absolute_tolerance')
    if (fit['width_bounds_degree'][0] <= 0 or set(config['scoring']) != {'fraction_absolute_tolerance'}
            or type(tolerance) not in (int, float) or not math.isfinite(tolerance) or not 0 < tolerance < .5
            or type(config['declared_tick_duration_s']) not in (int, float)
            or not math.isfinite(config['declared_tick_duration_s']) or config['declared_tick_duration_s'] <= 0):
        raise ValueError('Positive linewidth and explicit finite scoring tolerance required')


class SyntheticXRDEpisode:
    def __init__(self, config, truth, *, model=None):
        validate_config(config)
        if (not isinstance(truth, EpisodeTruth) or type(truth.seed) is not int or truth.seed < 0
                or not all(type(x) in (int, float) and math.isfinite(x) for x in
                           (truth.anatase_mass_fraction, truth.offset_degree, truth.fwhm_degree, truth.common_gain))
                or not 0 <= truth.anatase_mass_fraction <= 1 or truth.common_gain <= 0
                or not config['fit']['offset_bounds_degree'][0] <= truth.offset_degree <= config['fit']['offset_bounds_degree'][1]
                or not config['fit']['width_bounds_degree'][0] <= truth.fwhm_degree <= config['fit']['width_bounds_degree'][1]):
            raise ValueError('Finite private construction inside public instrument admission required')
        self.config = deepcopy(config)
        self._truth = truth
        if model is not None and type(model) is not AtomicModel:
            raise ValueError('Only the exact frozen atomic model class is admitted')
        self._model = model if model is not None else AtomicModel()
        self._observations, self._analyses, self._cache = {}, {}, {}
        self._ticks = self._decisions = 0
        self._final = None
        self._trace = []

    def observe(self):
        return deepcopy(dict(schema_version='synthetic-xrd-public-state-1',
            config=self.config, data_revision=len(self._observations),
            observations=list(self._observations.values()), analyses=list(self._analyses.values()),
            time_spent_ticks=self._ticks, acquisitions_used=len(self._observations),
            decisions_used=self._decisions, final=self._final,
            terminated=self._final is not None,
            truncated=self._final is None and self._decisions >= self.config['decision_budget'],
            available_actions={
                'acquire': ['action', 'specimen:unknown|reference', 'window:configuredID', 'exposure:configuredValue'],
                'analyze': ['action', 'mode:nominal|reference_calibrated', 'unknown_ids:nonemptyUnique', 'reference_ids:unique'],
                'report_fraction': ['action', 'anatase_mass_fraction:[0,1]', 'evidence_ids:acquiredIncludingUnknown'],
                'abstain': ['action']},
            evidence_units='Each scan is a fresh conditional Poisson acquisition of the same synthetic specimen. '
                           'No fresh synthesis, biological repeat or independent preparation is performed.',
            private_evaluator_oracle_included=False))

    def _ids(self, value, specimen):
        if (type(value) is not list or not value or any(type(x) is not str for x in value)
                or len(value) != len(set(value)) or any(x not in self._observations for x in value)
                or any(self._observations[x]['specimen'] != specimen for x in value)):
            raise ValueError('Unique acquired ' + specimen + ' observations required')
        return [deepcopy(self._observations[x]) for x in value]

    def step(self, command):
        before = self.observe()
        if before['terminated'] or before['truncated']:
            return dict(accepted=False, effect='refused', error='Episode already terminal/truncated',
                        new_observations=0, new_independent_preparations=0, time_cost_ticks=0,
                        decision_cost=0, public_state=before)
        self._decisions += 1
        receipt = dict(accepted=False, effect='refused', new_observations=0,
                       new_independent_preparations=0, time_cost_ticks=0, decision_cost=1)
        try:
            if type(command) is not dict or type(command.get('action')) is not str:
                raise ValueError('Exact typed command mapping required')
            action = command['action']
            if action == 'acquire':
                if (set(command) != {'action', 'specimen', 'window', 'exposure'}
                        or command['specimen'] not in ('unknown', 'reference')
                        or type(command['window']) is not str or command['window'] not in self.config['windows']
                        or type(command['exposure']) not in (int, float)
                        or command['exposure'] not in self.config['exposures']):
                    raise ValueError('Exact admitted specimen/window/exposure required')
                if len(self._observations) >= self.config['acquisition_budget']:
                    raise ValueError('Acquisition resource budget exhausted')
                window = self.config['windows'][command['window']]
                exposure = float(command['exposure'])
                cost = self.config['cost']['mount_ticks'] + int(
                    window['bins'] * exposure * self.config['cost']['dwell_ticks_per_bin_exposure'])
                if self._ticks + cost > self.config['time_budget_ticks']:
                    raise ValueError('Acquisition exceeds remaining time budget')
                edges = np.linspace(window['first_degree'], window['last_degree'], window['bins'] + 1)
                weights = ([self._truth.anatase_mass_fraction, 1 - self._truth.anatase_mass_fraction]
                           if command['specimen'] == 'unknown' else self.config['known_reference_mass_fractions'])
                means = exposure * self._truth.common_gain * (
                    self._model.basis(edges, self._truth.offset_degree, self._truth.fwhm_degree) @ weights)
                # Acquisition index is monotone and never supplied by the actor;
                # refused commands/cached analyses cannot consume RNG draws.
                index = len(self._observations)
                rng = np.random.default_rng(np.random.SeedSequence([self._truth.seed, index]))
                counts = rng.poisson(means)
                identifier = f'scan-{index:03d}'
                observation = dict(id=identifier, specimen=command['specimen'], window=command['window'],
                    exposure=exposure, edges_degree=edges.tolist(), counts=counts.tolist(),
                    instrument_model='Frozen synthetic atomic forward candidate001; stable episode instrument.',
                    provenance=dict(provider_sha256=self._model.provider_sha256,
                                    acquisition_kind='fresh_synthetic_conditional_Poisson',
                                    empirical=False, independent_preparations=0))
                self._observations[identifier] = observation
                self._ticks += cost
                receipt.update(accepted=True, effect='new_acquisition', new_observations=1,
                               time_cost_ticks=cost, observation=deepcopy(observation))
            elif action == 'analyze':
                if (set(command) != {'action', 'mode', 'unknown_ids', 'reference_ids'}
                        or command['mode'] not in ('nominal', 'reference_calibrated')
                        or type(command['reference_ids']) is not list):
                    raise ValueError('Exact nominal/reference-calibrated acquired-array analysis required')
                unknown = self._ids(command['unknown_ids'], 'unknown')
                reference = []
                if command['mode'] == 'nominal':
                    if command['reference_ids']:
                        raise ValueError('Nominal analysis cannot silently consume ignored reference IDs')
                else:
                    reference = self._ids(command['reference_ids'], 'reference')
                key = digest(command)
                if key in self._cache:
                    receipt.update(accepted=True, effect='cached_analysis', analysis=deepcopy(
                        self._analyses[self._cache[key]]))
                else:
                    cost = self.config['cost']['analysis_ticks']
                    if self._ticks + cost > self.config['time_budget_ticks']:
                        raise ValueError('Analysis exceeds remaining time budget')
                    calibration = (None if not reference else calibrate_reference(
                        self._model, reference, self.config['known_reference_mass_fractions'], self.config['fit']))
                    estimate = fit_unknown(self._model, unknown, self.config['fit'], calibration)
                    identifier = f'analysis-{len(self._analyses):03d}'
                    analysis = dict(id=identifier, mode=command['mode'], data_revision=len(self._observations),
                                    calibration=calibration, estimate=estimate,
                                    unknown_ids=list(command['unknown_ids']), reference_ids=list(command['reference_ids']),
                                    new_observations=0, independent_preparations=0)
                    self._analyses[identifier] = analysis
                    self._cache[key] = identifier
                    self._ticks += cost
                    receipt.update(accepted=True, effect='new_analysis', time_cost_ticks=cost,
                                   analysis=deepcopy(analysis))
            elif action == 'report_fraction':
                if (set(command) != {'action', 'anatase_mass_fraction', 'evidence_ids'}
                        or type(command['anatase_mass_fraction']) not in (int, float)
                        or not math.isfinite(command['anatase_mass_fraction'])
                        or not 0 <= command['anatase_mass_fraction'] <= 1
                        or type(command['evidence_ids']) is not list or not command['evidence_ids']
                        or any(type(x) is not str for x in command['evidence_ids'])
                        or len(set(command['evidence_ids'])) != len(command['evidence_ids'])
                        or any(x not in self._observations for x in command['evidence_ids'])
                        or not any(self._observations[x]['specimen'] == 'unknown' for x in command['evidence_ids'])):
                    raise ValueError('Finite fraction and actual acquired unknown evidence required')
                self._final = deepcopy(command)
                receipt.update(accepted=True, effect='final_report')
            elif action == 'abstain':
                if set(command) != {'action'}:
                    raise ValueError('Unary abstention command; actor explanation must remain separate')
                self._final = dict(action='abstain')
                receipt.update(accepted=True, effect='final_abstention')
            else:
                raise ValueError('Unknown action; complete public action menu remains unchanged')
        except (ValueError, TypeError, KeyError) as error:
            receipt['error'] = str(error)
        receipt['public_state'] = self.observe()
        self._trace.append(dict(command=deepcopy(command), receipt=deepcopy(receipt)))
        return deepcopy(receipt)

    def public_trace(self):
        return deepcopy(self._trace)

    def evaluator_record(self):
        return dict(evaluator_only=True, never_agent_input=True, truth=asdict(self._truth),
                    config=deepcopy(self.config), public_trace_sha256=digest(self.public_trace()),
                    empirical=False, science_scope='Synthetic construction only; no experimental phase truth.')

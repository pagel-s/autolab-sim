"""Budgeted experimental decisions over explicit prepared-plate observations.

The independent unit is a simulated prepared plate, not a technical well or a
cached read. The endpoint provider is unvalidated; no action can certify an
empirical biological recommendation. Robot handling is assessed separately.
"""
from copy import deepcopy
import hashlib
import json
import math
from statistics import mean, stdev


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False).encode()).hexdigest()


def public_plate(raw):
    """Match the completed-device boundary without exposing evaluator sources."""
    allowed = ('job_id', 'provenance', 'preparation_id', 'formulations', 'lysate', 'units', 'limitation')
    result = {k: deepcopy(raw[k]) for k in allowed if k in raw}
    if raw.get('provenance') == 'simulated_repeat':
        result['model'] = {k: raw['model'][k] for k in ('name', 'batch_cv', 'noise_floor_cv')}
    result['formulations'] = [{k: v for k, v in row.items() if k != 'source_csv_line'} for row in result['formulations']]
    return result


def plate_summary(plate):
    """Descriptive control-normalized values; no inferred coverage guarantee."""
    forms = plate['formulations']
    def values(row):
        readings = [r['fluorescence_au'] for r in row['readings'] if r['quality'] == 'reported']
        if any(type(v) not in (int, float) or not math.isfinite(v) or v < 0 for v in readings):
            raise ValueError('Reported readings must be finite and nonnegative')
        return readings
    controls = {}
    for role in ('background', 'reference'):
        rows = [r for r in forms if r['role'] == role]
        if len(rows) != 1:
            raise ValueError('Exactly one within-preparation control per role required')
        controls[role] = values(rows[0])
    rows = []
    for form in forms:
        if form['role'] != 'formulation':
            continue
        observed = values(form)
        background, reference = controls['background'], controls['reference']
        if min(len(observed), len(background), len(reference)) < 2:
            raise ValueError('At least two reported wells per formulation and control required')
        denominator = mean(reference)-mean(background)
        if denominator <= 0:
            raise ValueError('Reference must exceed its background')
        numerator = mean(observed)-mean(background)
        va, vb, vc = (stdev(v)**2/len(v) for v in (observed, background, reference))
        variance = va/denominator**2 + (numerator-denominator)**2*vb/denominator**4 + numerator**2*vc/denominator**4
        rows.append(dict(formulation=form['id'], reported_technical_wells=len(observed),
                         source_rejected_wells=sum(r['quality'] != 'reported' for r in form['readings']),
                         normalized_mean=numerator/denominator, descriptive_mean_standard_error=math.sqrt(variance)))
    if not rows or len({r['formulation'] for r in rows}) != len(rows):
        raise ValueError('Unique candidate formulations required')
    return dict(preparation_id=plate.get('preparation_id'), provenance=plate['provenance'],
                background=dict(n=len(controls['background']), mean_au=mean(controls['background'])),
                reference=dict(n=len(controls['reference']), mean_au=mean(controls['reference'])),
                rows=sorted(rows, key=lambda r: (-r['normalized_mean'], r['formulation'])),
                uncertainty_scope='Within-plate delta-method description. Neither calibrated predictive intervals nor independent lysate-batch uncertainty.')


def preparation_analysis(plates):
    ids = [p.get('preparation_id') for p in plates]
    if not plates or any(not isinstance(v, str) or not v for v in ids) or len(set(ids)) != len(ids):
        raise ValueError('Distinct prepared-plate identities required; cached reads are not repeats')
    if any(p.get('provenance') != 'simulated_repeat' for p in plates):
        raise ValueError('Only explicitly simulated new preparations belong in this analysis')
    summaries = [plate_summary(p) for p in plates]
    groups = {r['formulation']: [] for r in summaries[0]['rows']}
    for summary in summaries:
        if set(groups) != {r['formulation'] for r in summary['rows']}:
            raise ValueError('Matched formulation sets required')
        for row in summary['rows']:
            groups[row['formulation']].append(row['normalized_mean'])
    rows = [dict(formulation=k, mean=mean(v), n_independent_simulated_preparations=len(v),
                 between_preparation_sd=stdev(v) if len(v) > 1 else None,
                 mean_standard_error=stdev(v) / math.sqrt(len(v)) if len(v) > 1 else None)
            for k, v in groups.items()]
    return dict(rows=sorted(rows, key=lambda r: (-r['mean'], r['formulation'])),
                independent_unit='simulated prepared plate; not technical well, source record or reread',
                calibrated_confidence_intervals=None, independent_lysate_batches=None,
                empirical_prediction_qualified=False,
                limitation='Unvalidated conditional endpoint surrogate. Between-preparation dispersion is descriptive; source moments and batch uncertainty are not empirically calibrated.')


class RepeatCampaign:
    """Public decision state. Preparing is an external physical transaction."""
    def __init__(self, initial, *, preparation_budget=2, action_budget=8):
        if type(preparation_budget) is not int or not 1 <= preparation_budget <= 3:
            raise ValueError('Preparation budget must be 1..3')
        if type(action_budget) is not int or not 3 <= action_budget <= 12:
            raise ValueError('Action budget must be 3..12')
        if initial.get('provenance') != 'recorded_data' or initial.get('preparation_id') is not None:
            raise ValueError('Initial observation must remain an existing recorded source plate')
        self.initial = deepcopy(initial)
        self.preparation_budget = preparation_budget
        self.action_budget = action_budget
        self.preparations = []
        self.events = []
        self.analysis = None
        self.final = None
        plate_summary(initial)

    def menu(self):
        if self.final is not None:
            return []
        return [dict(choice=0, tool='prepare_independent_plate', available=len(self.preparations) < self.preparation_budget,
                     semantics='Spend one prepared-plate unit. Robot transports a fresh simulated prepared plate through incubation, fluorescence and archive. New endpoint innovations; no fluid dispensing or empirical biology.'),
                dict(choice=1, tool='reread_cached_observation', available=True,
                     semantics='Return the latest completed device result unchanged. Costs an action and creates zero new independent preparations.'),
                dict(choice=2, tool='analyze_independent_preparations', available=bool(self.preparations),
                     semantics='Normalize each prepared plate to its own background/reference, then describe variation across distinct preparations.'),
                dict(choice=3, tool='finish_unresolved', available=True,
                     semantics='Report that no empirically trusted biological winner is established.'),
                dict(choice=4, tool='finish_provisional_simulation_ranking', available=len(self.preparations) >= 2 and self.analysis is not None,
                     semantics='Report the observed conditional simulation ranking, explicitly unvalidated and without an empirical recommendation.')]

    def observe(self):
        def compact(summary):
            result = deepcopy(summary)
            result['total_formulations'] = len(result['rows'])
            result['rows'] = result['rows'][:8]
            result['display_selection'] = 'Eight highest observed means; full observations retained in campaign evidence'
            return result
        history = [dict(index=e['index'], choice=e['choice'], tool=e['tool'], outcome=e['response']['outcome'],
                        preparation_id=e['response'].get('measurement', {}).get('preparation_id'),
                        cached=e['response'].get('cached', False)) for e in self.events]
        return dict(schema_version='biology-agent-repeat-observation-1',
                    objective='Investigate whether the source-leading formulation remains promising across independently prepared simulated plates, using matched controls and a finite preparation budget. State what the evidence cannot establish.',
                    budget=dict(preparations_remaining=self.preparation_budget-len(self.preparations),
                                actions_remaining=self.action_budget-len(self.events)),
                    existing_recorded_source_records=1, fresh_simulated_preparations=len(self.preparations),
                    source=compact(plate_summary(self.initial)), preparations=[compact(plate_summary(p)) for p in self.preparations],
                    analysis=compact(self.analysis) if self.analysis is not None else None, events=history, menu=self.menu(),
                    empirical_prediction_qualified=False,
                    model_scope='Source-conditioned endpoint model failed its existing matched-panel empirical coverage screen. Authored variability is unvalidated. No kinetics, liquid physics, temperature response or independent lysate batches.',
                    hidden_evaluation_state_available=False)

    def apply(self, choice, *, acquired=None, physical_receipt=None):
        if self.final is not None or len(self.events) >= self.action_budget:
            raise ValueError('Campaign has ended or exhausted its action budget')
        if type(choice) is not int or choice not in range(5):
            raise ValueError('Exact declared tool choice required')
        entry = self.menu()[choice]
        if not entry['available']:
            response = dict(outcome='refused', reason='Tool precondition or preparation budget not met')
        elif choice == 0:
            if acquired is None or physical_receipt is None:
                raise ValueError('A preparation requires a completed physical transaction, not an invented observation')
            if acquired.get('provenance') != 'simulated_repeat' or not isinstance(acquired.get('preparation_id'), str):
                raise ValueError('Explicit simulated prepared-plate identity required')
            if acquired['preparation_id'] in {p['preparation_id'] for p in self.preparations}:
                raise ValueError('Repeated preparation identity')
            if physical_receipt.get('physical_device_jobs_qualified') is not True:
                raise ValueError('Independent physical assessment required before release')
            plate_summary(acquired)
            if [r['id'] for r in acquired['formulations']] != [r['id'] for r in self.initial['formulations']]:
                raise ValueError('Prepared plate does not match the source candidate set')
            if any((new['role'], new['composition']) != (old['role'], old['composition'])
                   for new, old in zip(acquired['formulations'], self.initial['formulations'])):
                raise ValueError('Control roles and all recipe fields must match the initial plate')
            self.preparations.append(deepcopy(acquired))
            self.analysis = None
            response = dict(outcome='accepted', measurement=deepcopy(acquired), physical_receipt=deepcopy(physical_receipt),
                            new_simulated_preparations=1, new_empirical_experiments=0)
        elif choice == 1:
            response = dict(outcome='accepted', measurement=deepcopy((self.preparations or [self.initial])[-1]),
                            cached=True, new_simulated_preparations=0, new_empirical_experiments=0)
        elif choice == 2:
            self.analysis = preparation_analysis(self.preparations)
            response = dict(outcome='accepted', analysis=deepcopy(self.analysis))
        else:
            self.final = dict(kind='unresolved' if choice == 3 else 'provisional_simulation_ranking',
                              empirical_recommendation=None, empirical_prediction_qualified=False,
                              n_independent_simulated_preparations=len(self.preparations),
                              analysis=deepcopy(self.analysis))
            response = dict(outcome='accepted', final=deepcopy(self.final))
        self.events.append(dict(index=len(self.events), choice=choice, tool=entry['tool'], response=deepcopy(response)))
        return response

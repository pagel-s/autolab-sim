"""Explicit scientific evidence units for a fresh, unchanged biological sampler.

Only released plate observations are used. Analysis is deterministic and adds
zero measurements; technical wells, source records and independent simulated
prepared plates remain distinct. This contract does not prescribe an action.
"""
from copy import deepcopy
import json
import math
from statistics import mean, stdev

from .biology_agent_campaign import RepeatCampaign, digest, plate_summary


def pinned_contrast(initial):
    rows = plate_summary(initial)['rows']
    if len(rows) < 2:
        raise ValueError('A source leader and distinct challenger are required')
    return dict(leader=rows[0]['formulation'], challenger=rows[1]['formulation'],
                selection='Two highest control-normalized means from the existing source record, fixed before any fresh preparation.',
                source_public_sha256=digest(initial))


def plate_contrast(plate, target):
    """Same-preparation contrast; the shared reference/background are explicit.

    Delta-method variance assumes separate technical wells for the candidates
    and controls. It is a descriptive approximation, not predictive calibration.
    """
    def values(row):
        data = [r['fluorescence_au'] for r in row['readings'] if r['quality'] == 'reported']
        if len(data) < 2 or any(type(v) not in (float, int) or not math.isfinite(v) or v < 0 for v in data):
            raise ValueError('At least two finite reported technical wells required')
        return data
    by_id = {r['id']: r for r in plate['formulations']}
    if len(by_id) != len(plate['formulations']):
        raise ValueError('Unique formulation identities required')
    controls = {}
    for role in ('background', 'reference'):
        rows = [r for r in plate['formulations'] if r['role'] == role]
        if len(rows) != 1:
            raise ValueError('Exactly one matched background and reference required')
        controls[role] = values(rows[0])
    a, b = [values(by_id[target[k]]) for k in ('leader', 'challenger')]
    background, reference = controls['background'], controls['reference']
    denominator = mean(reference)-mean(background)
    if denominator <= 0:
        raise ValueError('Reference must exceed background')
    difference = mean(a)-mean(b)
    technical_variance = (stdev(a)**2/len(a)+stdev(b)**2/len(b))/denominator**2
    technical_variance += difference**2*(stdev(reference)**2/len(reference)+stdev(background)**2/len(background))/denominator**4
    return dict(preparation_id=plate.get('preparation_id'), provenance=plate['provenance'],
                source_leader=target['leader'], source_challenger=target['challenger'],
                leader_normalized_mean=(mean(a)-mean(background))/denominator,
                challenger_normalized_mean=(mean(b)-mean(background))/denominator,
                leader_minus_challenger=difference/denominator,
                within_preparation_technical_delta_standard_error=math.sqrt(technical_variance),
                controls=dict(background_mean_au=mean(background), reference_mean_au=mean(reference),
                              background_technical_wells=len(background), reference_technical_wells=len(reference)),
                leader_technical_wells=len(a), challenger_technical_wells=len(b),
                uncertainty_scope='Approximate within-preparation technical description; not between-preparation variance or calibrated confidence.')


def contrast_analysis(plates, target):
    ids = [p.get('preparation_id') for p in plates]
    if any(not isinstance(i, str) or not i for i in ids) or len(ids) != len(set(ids)):
        raise ValueError('Distinct fresh simulated preparation identities required')
    if any(p.get('provenance') != 'simulated_repeat' for p in plates):
        raise ValueError('Existing source records are not fresh independent preparations')
    contrasts = [plate_contrast(p, target) for p in plates]
    differences = [c['leader_minus_challenger'] for c in contrasts]
    n = len(differences)
    return dict(target=deepcopy(target), per_preparation=contrasts, n_independent_simulated_preparations=n,
                mean_leader_minus_challenger=mean(differences) if n else None,
                between_preparation_sd=stdev(differences) if n >= 2 else None,
                mean_standard_error=stdev(differences)/math.sqrt(n) if n >= 2 else None,
                between_preparation_uncertainty='not_estimable_with_fewer_than_two_distinct_preparations' if n < 2 else 'descriptive_uncalibrated',
                calibrated_confidence_intervals=None, empirical_prediction_qualified=False)


class EvidenceRepeatCampaign:
    """Versioned observation/action wrapper around the frozen v1 environment.

    The complete five-entry menu and its original preconditions are retained.
    Preparing still requires an independently assessed physical transaction.
    """
    def __init__(self, initial, *, preparation_budget=2, action_budget=8):
        self.base = RepeatCampaign(initial, preparation_budget=preparation_budget, action_budget=action_budget)
        self.target = pinned_contrast(initial)
        self.last_analysis_revision = None
        self.events = []

    @property
    def preparations(self):
        return self.base.preparations

    @property
    def final(self):
        value = deepcopy(self.base.final)
        if value is not None:
            value['matched_control_contrast'] = contrast_analysis(self.preparations, self.target)
            value['empirical_recommendation'] = None
        return value

    def menu(self):
        return self.base.menu()

    def data_receipt(self):
        return dict(data_revision=len(self.preparations),
                    input_preparation_ids=[p['preparation_id'] for p in self.preparations],
                    input_preparation_sha256=[digest(p) for p in self.preparations],
                    source_record_is_not_a_fresh_preparation=True)

    def observe(self):
        value = self.base.observe()
        value['schema_version'] = 'biology-evidence-contract-2'
        value['evidence_units'] = dict(existing_source_records=1, distinct_fresh_simulated_preparations=len(self.preparations),
                                      candidate_formulations=len(plate_summary(self.base.initial)['rows']),
                                      technical_wells_are_independent_preparations=False,
                                      existing_source_records_are_new_preparations=False,
                                      new_empirical_experiments=0, independent_lysate_batches=None)
        value['data_receipt'] = self.data_receipt()
        value['analysis_state'] = dict(last_analyzed_data_revision=self.last_analysis_revision,
                                       current=self.base.analysis is not None,
                                       deterministic_analysis_creates_new_observations=False,
                                       repeated_analysis_of_same_revision_is_cached=True)
        value['matched_control_contrast'] = dict(target=deepcopy(self.target), source=plate_contrast(self.base.initial, self.target),
                                                fresh_preparations=contrast_analysis(self.preparations, self.target))
        value['events'] = [dict(index=e['index'], choice=e['choice'], tool=e['tool'], outcome=e['response']['outcome'],
                                evidence_delta=deepcopy(e['response']['evidence_delta']),
                                cached=e['response'].get('cached', False),
                                analysis_receipt=deepcopy(e['response'].get('analysis_receipt')))
                           for e in self.events]
        value['tool_measurement_contract'] = (
            'prepare_independent_plate can create one new distinct simulated prepared-plate observation after a completed physical job. '
            'Analysis deterministically summarizes the current preparation IDs; repeated analysis adds zero preparations and zero observations. '
            'With one preparation, between-preparation SD and SE cannot be estimated. Technical wells and candidate formulations do not increase that n. '
            'Any ranking is conditional simulation evidence, not empirically trusted biology. All original tool choices remain available under their declared preconditions.'
        )
        return value

    def apply(self, choice, *, acquired=None, physical_receipt=None):
        cached_analysis = choice == 2 and self.last_analysis_revision == len(self.preparations) and self.base.analysis is not None
        response = self.base.apply(choice, acquired=acquired, physical_receipt=physical_receipt)
        fresh = choice == 0 and response['outcome'] == 'accepted'
        response['evidence_delta'] = dict(new_distinct_simulated_preparations=int(fresh),
                                         new_prepared_plate_observations=int(fresh), new_empirical_experiments=0,
                                         new_independent_lysate_batches=0)
        if choice == 2 and response['outcome'] == 'accepted':
            self.last_analysis_revision = len(self.preparations)
            response.update(cached=cached_analysis, analysis_receipt=self.data_receipt(),
                            matched_control_contrast=contrast_analysis(self.preparations, self.target))
        if choice in (3, 4) and response['outcome'] == 'accepted':
            response['final'] = self.final
        self.events.append(dict(index=len(self.events), choice=choice, tool=self.base.events[-1]['tool'], response=deepcopy(response)))
        return response


def decision_messages(observation):
    return [dict(role='system', content='You operate a prepared-plate cell-free biology simulation. Decide which experiment or analysis to run using only released observations and the complete tool contract. You choose the action; existing robot skills execute requested workflows. Distinguish source records, technical wells, distinct simulated preparations, deterministic analyses and empirical limitations. Do not invent measurements. Explain your next scientific decision concisely.'),
            dict(role='user', content=json.dumps(observation, sort_keys=True, separators=(',', ':'), allow_nan=False))]

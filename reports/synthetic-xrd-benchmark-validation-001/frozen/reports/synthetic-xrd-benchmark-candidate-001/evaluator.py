"""Separate evaluator-only construction scorer; never an agent tool/observation."""
import math
import numpy as np
from acquired_analysis import AtomicModel, digest


def score_episode(evaluator_record, public_trace, *, model=None):
    """Rebuild count provenance/costs; decide error from private numeric truth.

    This is not an outer-owner/wire audit, empirical validation or an interval
    coverage certificate. It never accepts an analysis's own success flag as
    evidence that the final scientific statement is numerically correct.
    """
    if (evaluator_record.get('evaluator_only') is not True
            or evaluator_record.get('never_agent_input') is not True
            or evaluator_record['public_trace_sha256'] != digest(public_trace)):
        raise ValueError('Exact evaluator-only case/trace binding required')
    cfg = evaluator_record['config']
    truth = evaluator_record['truth']
    atomic = model if model is not None else AtomicModel()
    scans, ticks, analyses, final = {}, 0, {}, None
    cached = {}
    decisions = 0
    for index, entry in enumerate(public_trace):
        command, receipt = entry['command'], entry['receipt']
        if final is not None or decisions >= cfg['decision_budget']:
            raise ValueError('No recorded decisions allowed after finalization/exhaustion')
        decisions += 1
        if receipt['decision_cost'] != 1 or receipt['new_independent_preparations'] != 0:
            raise ValueError('Decision/independent-unit semantics changed')
        if not receipt['accepted']:
            if (receipt['effect'] != 'refused' or receipt['time_cost_ticks'] != 0
                    or receipt['new_observations'] != 0):
                raise ValueError('Refused operation cannot fabricate resource/evidence effects')
        elif command['action'] == 'acquire':
            if (set(command) != {'action', 'specimen', 'window', 'exposure'}
                    or command['specimen'] not in ('unknown', 'reference')
                    or type(command['window']) is not str or command['window'] not in cfg['windows']
                    or type(command['exposure']) not in (int, float)
                    or command['exposure'] not in cfg['exposures']):
                raise ValueError('Acquisition command must be in exact public admitted domain')
            row = receipt['observation']
            scan_index = len(scans)
            identifier = f'scan-{scan_index:03d}'
            setting = cfg['windows'][command['window']]
            edges = np.linspace(setting['first_degree'], setting['last_degree'], setting['bins'] + 1)
            exposure = command['exposure']
            cost = cfg['cost']['mount_ticks'] + int(setting['bins'] * exposure
                                                 * cfg['cost']['dwell_ticks_per_bin_exposure'])
            if (row['id'] != identifier or row['specimen'] != command['specimen']
                    or row['exposure'] != exposure or row['edges_degree'] != edges.tolist()
                    or receipt['time_cost_ticks'] != cost or receipt['new_observations'] != 1
                    or receipt['effect'] != 'new_acquisition' or scan_index >= cfg['acquisition_budget']):
                raise ValueError('Acquisition identity/settings/cost/evidence differs')
            weights = ([truth['anatase_mass_fraction'], 1 - truth['anatase_mass_fraction']]
                       if row['specimen'] == 'unknown' else cfg['known_reference_mass_fractions'])
            means = exposure * truth['common_gain'] * (
                atomic.basis(edges, truth['offset_degree'], truth['fwhm_degree']) @ weights)
            expected = np.random.default_rng(np.random.SeedSequence([truth['seed'], scan_index])).poisson(means)
            if row['counts'] != expected.tolist():
                raise ValueError('Actual fresh independent seeded count array differs')
            scans[identifier] = row
            ticks += cost
        elif command['action'] == 'analyze':
            if (set(command) != {'action', 'mode', 'unknown_ids', 'reference_ids'}
                    or command['mode'] not in ('nominal', 'reference_calibrated')
                    or type(command['unknown_ids']) is not list or not command['unknown_ids']
                    or type(command['reference_ids']) is not list
                    or any(type(i) is not str for i in command['unknown_ids'] + command['reference_ids'])
                    or len(set(command['unknown_ids'])) != len(command['unknown_ids'])
                    or len(set(command['reference_ids'])) != len(command['reference_ids'])
                    or any(i not in scans or scans[i]['specimen'] != 'unknown' for i in command['unknown_ids'])
                    or any(i not in scans or scans[i]['specimen'] != 'reference' for i in command['reference_ids'])
                    or (command['mode'] == 'nominal' and command['reference_ids'])
                    or (command['mode'] == 'reference_calibrated' and not command['reference_ids'])):
                raise ValueError('Analysis must bind actual admitted unknown/reference observation IDs')
            if receipt['new_observations'] != 0:
                raise ValueError('Analysis is not a fresh acquisition/preparation')
            key = digest(command)
            if receipt['effect'] == 'new_analysis':
                if receipt['time_cost_ticks'] != cfg['cost']['analysis_ticks'] or key in cached:
                    raise ValueError('New analysis configured cost differs')
                row = receipt['analysis']
                expected_id = f'analysis-{len(analyses):03d}'
                if (row['id'] != expected_id or row['mode'] != command['mode']
                        or row['data_revision'] != len(scans) or row['unknown_ids'] != command['unknown_ids']
                        or row['reference_ids'] != command['reference_ids']
                        or row['estimate']['input_observation_ids'] != command['unknown_ids']
                        or row['estimate']['input_observation_sha256']
                        != {i: digest(scans[i]) for i in command['unknown_ids']}):
                    raise ValueError('Analysis source arrays/revision must be exactly acquired evidence')
                if command['mode'] == 'nominal':
                    if row['calibration'] is not None:
                        raise ValueError('Nominal analysis cannot invent a calibration')
                elif (row['calibration']['input_observation_ids'] != command['reference_ids']
                      or row['calibration']['input_observation_sha256']
                      != {i: digest(scans[i]) for i in command['reference_ids']}):
                    raise ValueError('Calibration must use actual acquired declared-reference arrays')
                analyses[expected_id] = row
                cached[key] = expected_id
                ticks += cfg['cost']['analysis_ticks']
            elif (receipt['effect'] != 'cached_analysis' or receipt['time_cost_ticks'] != 0
                  or key not in cached or receipt['analysis'] != analyses[cached[key]]):
                raise ValueError('Cached analysis must have zero new observation/time cost')
        elif command['action'] in ('report_fraction', 'abstain'):
            if receipt['time_cost_ticks'] or receipt['new_observations']:
                raise ValueError('Final statement cannot fabricate an acquisition')
            if command['action'] == 'report_fraction':
                value = command['anatase_mass_fraction']
                ids = command['evidence_ids']
                if (type(value) not in (int, float) or not math.isfinite(value) or not 0 <= value <= 1
                        or not ids or len(ids) != len(set(ids)) or any(i not in scans for i in ids)
                        or not any(scans[i]['specimen'] == 'unknown' for i in ids)
                        or receipt['effect'] != 'final_report'):
                    raise ValueError('Final fraction must cite actual acquired unknown evidence')
            elif set(command) != {'action'} or receipt['effect'] != 'final_abstention':
                raise ValueError('Exact unforced unary abstention required')
            final = command
        else:
            raise ValueError('Unsupported accepted action')
        state = receipt['public_state']
        if (ticks > cfg['time_budget_ticks'] or state['time_spent_ticks'] != ticks
                or state['acquisitions_used'] != len(scans) or state['decisions_used'] != decisions
                or state['final'] != final or state['observations'] != list(scans.values())
                or state['analyses'] != list(analyses.values()) or state['data_revision'] != len(scans)
                or state['config'] != cfg):
            raise ValueError('Actual public evidence/budget/config/final state differs')
    reported = final is not None and final['action'] == 'report_fraction'
    error = (abs(final['anatase_mass_fraction'] - truth['anatase_mass_fraction']) if reported else None)
    accurate = reported and error <= cfg['scoring']['fraction_absolute_tolerance']
    return dict(schema_version='synthetic-xrd-independent-scoring-1', evaluator_only=True,
        never_agent_input=True, acquisition_and_budget_reconstruction_passed=True,
        reported=reported, scientifically_correct_within_declared_synthetic_tolerance=accurate,
        accepted_biased_fraction=reported and not accurate,
        final_abstention=final is not None and final['action'] == 'abstain',
        unresolved=final is None, actual_absolute_fraction_error=error,
        private_construction_anatase_mass_fraction=truth['anatase_mass_fraction'],
        tolerance=cfg['scoring']['fraction_absolute_tolerance'], acquisitions=len(scans),
        reference_acquisitions=sum(r['specimen'] == 'reference' for r in scans.values()),
        time_spent_ticks=ticks, decisions=decisions, analyses=len(analyses),
        uncertainty_coverage_qualified=False, empirical_validation=False,
        outer_owner_or_actual_model_wire_qualification=False,
        scope='Held-out-input-capable synthetic numeric scorer, not an empirical phase truth/CI/discovery claim.')

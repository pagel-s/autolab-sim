"""Empirical residual intervals for finite published-material acquisition.

A source-separated random-panel assessment is not a guarantee for adaptively
selected experiments. The profile never contains assessment outcomes, candidate
truths or an instruction to select a particular candidate.
"""
from copy import deepcopy
import hashlib
import json
import math
from pathlib import Path


PROFILE_SCOPE = ('Residual scaling fitted on separate published campaign panels. '
    'Random-panel assessment does not qualify coverage for adaptive selection, '
    'new materials, new apparatus or independent laboratory batches.')


def residual_quantile(scores, alpha):
    if (not isinstance(scores, list) or not scores or type(alpha) not in (int, float)
            or not math.isfinite(alpha) or not 0 < alpha < 1
            or any(type(v) not in (int, float) or not math.isfinite(v) or v < 0 for v in scores)):
        raise ValueError('Finite nonnegative calibration residuals and alpha in (0,1) required')
    rank = math.ceil((len(scores) + 1) * (1 - alpha))
    # The finite-sample quantile is unbounded when there are too few examples.
    # Do not silently cap at the largest observed residual.
    return dict(n=len(scores), rank=rank, multiplier=sorted(scores)[rank-1] if rank <= len(scores) else None)


def interval(mean_log1p, std_log1p, multiplier, minimum_std):
    if (any(type(v) not in (int, float) or not math.isfinite(v) for v in (mean_log1p, std_log1p, minimum_std))
            or std_log1p < 0 or minimum_std <= 0
            or multiplier is not None and (type(multiplier) not in (int, float) or not math.isfinite(multiplier) or multiplier < 0)):
        raise ValueError('Finite log-space prediction and nonnegative residual multiplier required')
    if multiplier is None:
        return dict(lower_J_per_kg=0., upper_J_per_kg=None, unbounded_above=True)
    radius = multiplier * max(std_log1p, minimum_std)
    lo = max(0., math.expm1(max(-745., mean_log1p - radius)))
    try: hi = max(0., math.expm1(mean_log1p + radius))
    except OverflowError: hi = None
    return dict(lower_J_per_kg=lo, upper_J_per_kg=hi, unbounded_above=hi is None)


class ResidualUncertainty:
    """Optional public acquisition annotation; does not change candidate selection."""
    def __init__(self, profile):
        profile = deepcopy(profile)
        fields = {'schema_version', 'scope', 'parameters_sha256', 'design_sha256',
                  'calibration_campaign', 'excluded_evaluation_campaign', 'panel_size',
                  'alpha', 'minimum_std_log1p', 'quantiles', 'selection_policy',
                  'adaptive_coverage_qualified', 'physical_validation'}
        if (not isinstance(profile, dict) or set(profile) != fields
                or profile['schema_version'] != 'materials-residual-profile-1'
                or profile['scope'] != PROFILE_SCOPE or profile['selection_policy'] != 'random_order_without_replacement'
                or type(profile['calibration_campaign']) is not int or profile['calibration_campaign'] not in (1, 2, 3)
                or type(profile['excluded_evaluation_campaign']) is not int or profile['excluded_evaluation_campaign'] not in (1, 2, 3)
                or profile['calibration_campaign'] == profile['excluded_evaluation_campaign']
                or profile['adaptive_coverage_qualified'] is not False or profile['physical_validation'] is not False
                or type(profile['panel_size']) is not int or profile['panel_size'] < 3
                or type(profile['alpha']) not in (int, float) or not 0 < profile['alpha'] < 1
                or type(profile['minimum_std_log1p']) not in (int, float)
                or not math.isfinite(profile['minimum_std_log1p']) or profile['minimum_std_log1p'] <= 0
                or not isinstance(profile['quantiles'], dict) or not profile['quantiles']):
            raise ValueError('Explicit bounded random-panel residual profile required')
        for field in ('parameters_sha256', 'design_sha256'):
            value = profile[field]
            if not isinstance(value, str) or len(value) != 64 or any(v not in '0123456789abcdef' for v in value):
                raise ValueError('Exact source and frozen design digests required')
        for key, row in profile['quantiles'].items():
            if (not isinstance(key, str) or not key.isdecimal() or str(int(key)) != key
                    or not 2 <= int(key) < profile['panel_size'] or set(row) != {'n', 'rank', 'multiplier'}
                    or type(row['n']) is not int or row['n'] < 1
                    or row['rank'] != math.ceil((row['n'] + 1) * (1-profile['alpha']))
                    or (row['multiplier'] is None) != (row['rank'] > row['n'])
                    or row['multiplier'] is not None and (type(row['multiplier']) not in (int, float)
                        or not math.isfinite(row['multiplier']) or row['multiplier'] < 0)):
                raise ValueError('Finite-sample residual order statistic is incomplete or inconsistent')
        self.profile = profile
        self.sha256 = hashlib.sha256(json.dumps(profile, sort_keys=True, separators=(',', ':'), allow_nan=False).encode()).hexdigest()

    @classmethod
    def load(cls, path):
        return cls(json.loads(Path(path).read_text()))

    def annotate(self, proposal, *, observation_count, candidate_count, source_campaign):
        result = deepcopy(proposal)
        if (type(observation_count) is not int or observation_count < 0 or type(candidate_count) is not int
                or candidate_count <= observation_count or type(source_campaign) is not int):
            raise ValueError('Actual count of completed public measurements required')
        supported = (source_campaign == self.profile['excluded_evaluation_campaign']
            and candidate_count == self.profile['panel_size'] and str(observation_count) in self.profile['quantiles'])
        context = dict(profile_sha256=self.sha256, nominal_coverage=1-self.profile['alpha'],
            status='available' if supported else 'outside_assessed_context', scope=PROFILE_SCOPE,
            adaptive_coverage_qualified=False, physical_validation=False,
            calibration_campaign=self.profile['calibration_campaign'],
            excluded_evaluation_campaign=self.profile['excluded_evaluation_campaign'],
            observation_count=observation_count, candidate_count=candidate_count, source_campaign=source_campaign)
        if supported:
            q = self.profile['quantiles'][str(observation_count)]
            context.update(calibration_examples=q['n'], residual_multiplier=q['multiplier'])
            for row in result['predictions']:
                if not row['tested']:
                    row['empirical_residual_interval'] = interval(row['mean_log1p_score'], row['std_log1p_score'],
                        q['multiplier'], self.profile['minimum_std_log1p'])
        result['uncertainty_assessment'] = context
        return result

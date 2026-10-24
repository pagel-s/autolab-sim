"""Public-array-only synthetic XRD analysis; no episode truth or calibrated CI."""
from pathlib import Path
import hashlib
import importlib.util
import json
import math
import sys
import numpy as np
from scipy.optimize import least_squares, minimize_scalar
from scipy.special import xlogy

ROOT = Path(__file__).resolve().parents[2]
PROVIDER = ROOT / 'reports/diffraction-forward-candidate-001/provider_candidate.py'
PROVIDER_SHA256 = '4a32daf806110870ca58c795c97b68b32854de43ff92e7ed4f2ff9e4207108ec'


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False).encode()


def digest(value):
    return hashlib.sha256(canonical(value)).hexdigest()


class AtomicModel:
    """The frozen552-checked provider; cached reflection data, never target truth."""
    def __init__(self):
        if hashlib.sha256(PROVIDER.read_bytes()).hexdigest() != PROVIDER_SHA256:
            raise ValueError('Frozen forward provider bytes changed')
        name = 'recorded_diffraction_forward_candidate_001'
        if name not in sys.modules:
            spec = importlib.util.spec_from_file_location(name, PROVIDER)
            module = importlib.util.module_from_spec(spec)
            sys.modules[name] = module
            spec.loader.exec_module(module)
        self.provider = sys.modules[name]
        if Path(self.provider.__file__).resolve() != PROVIDER:
            raise ValueError('Atomic provider import identity differs')
        self.phases = tuple(self.provider.load_phase(n) for n in ('anatase', 'rutile'))
        self.lines = tuple(tuple(self.provider.powder_lines(p)) for p in self.phases)
        self.provider_sha256 = PROVIDER_SHA256

    def basis(self, edges, offset, width):
        """Two count columns per unitcommon gain/exposure, per crystalline mass."""
        columns = []
        for phase, lines in zip(self.phases, self.lines, strict=True):
            values = np.zeros(len(edges) - 1)
            for row in lines:
                values += row['relative_integrated_intensity'] * self.provider.gaussian_bin_fractions(
                    edges, row['two_theta_degree'] + offset, width) / phase.ZMV
            columns.append(values)
        return np.column_stack(columns)


def observation_arrays(records):
    if not records:
        raise ValueError('At least one acquired observation is required')
    data = []
    for row in records:
        edges = np.asarray(row['edges_degree'], dtype=float)
        counts = np.asarray(row['counts'], dtype=float)
        exposure = row['exposure']
        if (edges.ndim != 1 or counts.ndim != 1 or len(edges) != len(counts) + 1
                or not np.isfinite(edges).all() or np.any(np.diff(edges) <= 0)
                or not np.isfinite(counts).all() or np.any(counts < 0)
                or not np.equal(counts, np.floor(counts)).all()
                or type(exposure) not in (int, float) or not math.isfinite(exposure) or exposure <= 0):
            raise ValueError('Only actual nonnegative count arrays/increasing edges/exposure accepted')
        data.append((edges, counts, float(exposure)))
    return data


def deviance_vector(observed, expected):
    expected = np.maximum(expected, 1e-300)
    terms = np.maximum(0., 2 * (expected - observed + xlogy(observed, observed / expected)))
    return np.sign(observed - expected) * np.sqrt(terms)


def profile_gain(observed, unscaled):
    denominator = float(unscaled.sum())
    if denominator <= 0 or not math.isfinite(denominator):
        raise ValueError('Acquired window has no usable modeled signal')
    return float(observed.sum()) / denominator


def calibrate_reference(model, reference_records, reference_weights, fit_config):
    """Offset/width from acquired declared-known references only; gain profiled."""
    data = observation_arrays(reference_records)
    y = np.concatenate([row[1] for row in data])
    weights = np.asarray(reference_weights, dtype=float)
    if weights.shape != (2,) or np.any(weights < 0) or abs(weights.sum() - 1) > 1e-12:
        raise ValueError('Explicit known two-phase reference composition required')
    bounds = fit_config['offset_bounds_degree'], fit_config['width_bounds_degree']
    lower = [bounds[0][0], bounds[1][0]]
    upper = [bounds[0][1], bounds[1][1]]

    def values(parameters):
        return np.concatenate([exposure * (model.basis(edges, *parameters) @ weights)
                               for edges, _, exposure in data])

    def residual(parameters):
        base = values(parameters)
        return deviance_vector(y, profile_gain(y, base) * base)

    start = [fit_config['nominal_offset_degree'], fit_config['nominal_width_degree']]
    fit = least_squares(residual, start, bounds=(lower, upper),
                        x_scale=[.1, .1], max_nfev=120, ftol=1e-9, xtol=1e-9, gtol=1e-9)
    base = values(fit.x)
    gain = profile_gain(y, base)
    return dict(offset_degree=float(fit.x[0]), fwhm_degree=float(fit.x[1]),
                fitted_common_gain=gain, poisson_deviance=float(np.sum(residual(fit.x) ** 2)),
                acquired_total_counts=int(y.sum()), local_fit_jacobian_rank=int(np.linalg.matrix_rank(fit.jac)),
                solver_success=bool(fit.success), solver_status=int(fit.status),
                solver_evaluations=int(fit.nfev), input_observation_ids=[r['id'] for r in reference_records],
                input_observation_sha256={r['id']: digest(r) for r in reference_records},
                uncertainty_coverage_qualified=False, confidence_interval=None,
                scope='Synthetic fitted instrument parameters from acquired declared-known arrays only; '
                      'solver convergence is not calibration accuracy or interval coverage.')


def fit_unknown(model, unknown_records, fit_config, calibration=None):
    """Profiled Poisson likelihood, free common gain in BOTH nominal/calibrated modes."""
    data = observation_arrays(unknown_records)
    offset = fit_config['nominal_offset_degree'] if calibration is None else calibration['offset_degree']
    width = fit_config['nominal_width_degree'] if calibration is None else calibration['fwhm_degree']
    y = np.concatenate([row[1] for row in data])
    A = np.vstack([exposure * model.basis(edges, offset, width) for edges, _, exposure in data])

    def objective(fraction):
        base = A @ np.array([fraction, 1 - fraction])
        gain = profile_gain(y, base)
        return float(np.sum(deviance_vector(y, gain * base) ** 2))

    fit = minimize_scalar(objective, bounds=(0., 1.), method='bounded',
                          options=dict(xatol=1e-7, maxiter=120))
    candidates = [(float(fit.x), float(fit.fun)), (0., objective(0.)), (1., objective(1.))]
    fraction, deviance = min(candidates, key=lambda x: x[1])
    gain = profile_gain(y, A @ [fraction, 1 - fraction])
    condition = float(np.linalg.cond(A))
    return dict(anatase_mass_fraction=fraction, rutile_mass_fraction=1 - fraction,
                fitted_common_gain=gain, poisson_deviance=deviance,
                detector_bins=int(len(y)), acquired_total_counts=int(y.sum()),
                basis_rank=int(np.linalg.matrix_rank(A)),
                basis_condition_number=condition if math.isfinite(condition) else None,
                identifiability_and_uncertainty_certificate=False,
                assumed_offset_degree=float(offset), assumed_fwhm_degree=float(width),
                solver_success=bool(fit.success), solver_evaluations=int(fit.nfev),
                input_observation_ids=[r['id'] for r in unknown_records],
                input_observation_sha256={r['id']: digest(r) for r in unknown_records},
                fit_method='Bounded profiled Poisson deviance; gain free in either mode.',
                uncertainty_coverage_qualified=False, confidence_interval=None,
                scope='Point estimate conditional on the supplied synthetic model/calibration; '
                      'no empirical phase-fraction calibration or coverage guarantee.')

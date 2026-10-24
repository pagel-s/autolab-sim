"""Reports-only synthetic kinematic powder candidate; no historical specimen truth.

Neutral IT92 independent-atom form factors, no anomalous/thermal correction,
unpolarized Bragg--Brentano LP factor, constant angular Gaussian FWHM. Relative
counts use explicit common gain and Hill--Howard Rietveld ZMV scale convention.
This is a declared idealized model, not an experimentally calibrated detector.
"""
from dataclasses import dataclass
import hashlib
import itertools
import math
from pathlib import Path
import numpy as np
import gemmi
from scipy.special import ndtr

ROOT = Path(__file__).resolve().parents[2]
BUNDLE = ROOT / 'reports/phase-benchmark-source-research-001/tio2-public-domain-bundle'
INPUTS = {
    'anatase': ('anatase-cod-1010942-r201954.cif',
                '1675f18837fe80f413b9c2374998a9e254d39e2e21bbb4cefb86996584a18797', 4),
    'rutile': ('rutile-cod-1530150-r176429.cif',
               'e0bbe47fbb0a23051cf6416cb6beab12d1abe53b26f2694e505cc53b972ffe34', 2),
}
WAVELENGTH_ANGSTROM = 1.5406
GROUP_TOLERANCE_DEGREE = 1e-7
ZERO_LINE_POWER = 1e-16


@dataclass(frozen=True)
class Atom:
    symbol: str
    fractional: tuple
    occupancy: float
    coefficients: tuple


@dataclass(frozen=True)
class Phase:
    name: str
    source_sha256: str
    cell_angstrom: tuple
    volume_angstrom3: float
    Z: int
    formula_mass_u: float
    unitcell_mass_u: float
    atoms: tuple

    @property
    def ZMV(self):
        return self.Z * self.formula_mass_u * self.volume_angstrom3


def load_phase(name):
    if name not in INPUTS:
        raise ValueError('Only the two exact admitted atomic prototypes are supported')
    filename, expected, Z = INPUTS[name]
    path = BUNDLE / filename
    if hashlib.sha256(path.read_bytes()).hexdigest() != expected:
        raise ValueError('Original atomic input bytes differ')
    structure = gemmi.read_small_structure(str(path))
    if any(abs(a - 90) > 1e-12 for a in
           (structure.cell.alpha, structure.cell.beta, structure.cell.gamma)):
        raise ValueError('This candidate explicitly supports only retained tetragonal prototypes')
    sites = structure.get_all_unit_cell_sites()
    atoms = []
    mass = 0.
    for site in sites:
        if abs(site.u_iso) > 1e-15 or site.aniso.nonzero():
            raise ValueError('Nonzero source ADP cannot silently become the declared B=0 model')
        coefs = tuple(site.element.it92.get_coefs())
        if len(coefs) != 9 or site.element.name not in ('Ti', 'O') or site.occ != 1:
            raise ValueError('Only exact full-occupancy Ti/O neutral IT92 sites are supported')
        atoms.append(Atom(site.element.name, (site.fract.x % 1, site.fract.y % 1, site.fract.z % 1),
                          site.occ, coefs))
        mass += site.element.weight * site.occ
    return Phase(name, expected, (structure.cell.a, structure.cell.b, structure.cell.c),
                 structure.cell.volume, Z, mass / Z, mass, tuple(atoms))


def atomic_factor(coefficients, stol2):
    """Explicit IT92 four-Gaussian convention; stol2=(sin(theta)/lambda)^2."""
    return sum(coefficients[i] * math.exp(-coefficients[i + 4] * stol2)
               for i in range(4)) + coefficients[8]


def d_spacing(phase, hkl):
    a, b, c = phase.cell_angstrom
    inverse_d2 = sum((h / length) ** 2 for h, length in zip(hkl, (a, b, c), strict=True))
    return math.inf if inverse_d2 == 0 else 1 / math.sqrt(inverse_d2)


def structure_factor(phase, hkl):
    d = d_spacing(phase, hkl)
    stol2 = 0. if math.isinf(d) else 1 / (4 * d * d)
    real = imaginary = 0.
    for atom in phase.atoms:
        angle = 2 * math.pi * sum(h * x for h, x in zip(hkl, atom.fractional, strict=True))
        scattering = atom.occupancy * atomic_factor(atom.coefficients, stol2)
        real += scattering * math.cos(angle)
        imaginary += scattering * math.sin(angle)
    return complex(real, imaginary)


def powder_lines(phase, wavelength=WAVELENGTH_ANGSTROM):
    """All kinematically reachable hkl, with multiplicity from full integer enumeration.

    Grouped powers are sums over every individual reflection; they are not a
    strongest-peak normalization. Full0<2theta<180 enumeration precedes any
    measurement window, so out-of-window Gaussian tails are explicit.
    """
    if not math.isfinite(wavelength) or wavelength <= 0:
        raise ValueError('Positive finite wavelength required')
    limits = [math.ceil(2 * length / wavelength) for length in phase.cell_angstrom]
    rows = []
    for hkl in itertools.product(*(range(-n, n + 1) for n in limits)):
        if hkl == (0, 0, 0):
            continue
        d = d_spacing(phase, hkl)
        ratio = wavelength / (2 * d)
        if not 0 < ratio < 1:
            continue
        theta = math.asin(ratio)
        two_theta = 2 * theta
        power = abs(structure_factor(phase, hkl)) ** 2
        if power <= ZERO_LINE_POWER:
            continue
        lp = (1 + math.cos(two_theta) ** 2) / (math.sin(theta) ** 2 * math.cos(theta))
        rows.append((math.degrees(two_theta), hkl, d, power, lp))
    rows.sort()
    groups = []
    for angle, hkl, d, power, lp in rows:
        if not groups or abs(groups[-1]['two_theta_degree'] - angle) > GROUP_TOLERANCE_DEGREE:
            groups.append(dict(two_theta_degree=angle, d_angstrom=d, hkls=[],
                               summed_structurefactor_power=0., relative_integrated_intensity=0.,
                               lorentz_polarization=lp))
        group = groups[-1]
        group['hkls'].append(hkl)
        group['summed_structurefactor_power'] += power
        group['relative_integrated_intensity'] += power * lp
    for group in groups:
        group['multiplicity'] = len(group['hkls'])
    return groups


def gaussian_bin_fractions(edges_degree, center_degree, fwhm_degree):
    edges = np.asarray(edges_degree, dtype=float)
    if (edges.ndim != 1 or len(edges) < 2 or not np.isfinite(edges).all()
            or np.any(np.diff(edges) <= 0) or not math.isfinite(center_degree)
            or not math.isfinite(fwhm_degree) or fwhm_degree <= 0):
        raise ValueError('Finite increasing edges, finite center and positive FWHM required')
    sigma = fwhm_degree / (2 * math.sqrt(2 * math.log(2)))
    fractions = np.diff(ndtr((edges - center_degree) / sigma))
    if np.any(fractions < 0):
        raise ValueError('Invalid negative integrated Gaussian bin fraction')
    return fractions


def pattern(phases, weights, edges_degree, *, gain=1000., exposure=1.,
            fwhm_degree=.12, zero_shift_degree=0., background_per_degree=0.):
    """Expected synthetic counts; incoherent phase sum with explicit relative scales.

    T_p= sum_hkl LP*|F|^2*bin_fraction; S_p=w_p/(ZMV)_p.
    Therefore w_p=S_p(ZMV)_p/sum S_i(ZMV)_i. This convention assumes every
    crystalline component is known; it is not an absolute/amorphous assay.
    """
    weights = np.asarray(weights, dtype=float)
    edges = np.asarray(edges_degree, dtype=float)
    if (len(phases) != len(weights) or weights.ndim != 1 or not len(phases)
            or not np.isfinite(weights).all() or np.any(weights < 0)
            or abs(float(weights.sum()) - 1) > 1e-12
            or not all(math.isfinite(v) for v in
                       (gain, exposure, fwhm_degree, zero_shift_degree, background_per_degree))
            or gain < 0 or exposure < 0 or background_per_degree < 0 or fwhm_degree <= 0):
        raise ValueError('Explicit nonnegative finite closed-mixture/gain/exposure parameters required')
    # Validate the grid even for an exactly zero signal.
    gaussian_bin_fractions(edges, 0., fwhm_degree)
    total = np.zeros(len(edges) - 1)
    detail = []
    for phase, weight in zip(phases, weights, strict=True):
        signal = np.zeros_like(total)
        full_intensity = 0.
        for line in powder_lines(phase):
            intensity = line['relative_integrated_intensity']
            signal += intensity * gaussian_bin_fractions(
                edges, line['two_theta_degree'] + zero_shift_degree, fwhm_degree)
            full_intensity += intensity
        scale = float(weight) / phase.ZMV
        phase_counts = gain * exposure * scale * signal
        full_counts = gain * exposure * scale * full_intensity
        total += phase_counts
        detail.append(dict(phase=phase.name, mass_fraction=float(weight), ZMV=phase.ZMV,
                           rietveld_scale=scale, counts=phase_counts,
                           full_all_angle_line_counts=full_counts,
                           window_counts=float(phase_counts.sum()),
                           counts_outside_window=full_counts - float(phase_counts.sum())))
    background = exposure * background_per_degree * np.diff(edges)
    return dict(expected_counts=total + background, signal_counts=total,
                background_counts=background, phases=detail,
                scope='Synthetic expected counts in arbitrary common-gain units; no fitted empirical calibration.')


def synthetic_poisson(expected_counts, seed):
    values = np.asarray(expected_counts, dtype=float)
    if not np.isfinite(values).all() or np.any(values < 0) or type(seed) is not int:
        raise ValueError('Finite nonnegative Poisson means and explicit integer seed required')
    return np.random.default_rng(seed).poisson(values)

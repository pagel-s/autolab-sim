"""One bounded isolated-CPU diagnostic of the reports-only forward candidate."""
from pathlib import Path
from datetime import datetime, timezone
import hashlib
import itertools
import json
import math
import os
import sys
import time

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
CHECKS = []


def save(name, value):
    (HERE / name).write_text(json.dumps(value, indent=2, allow_nan=False) + '\n')


def check(name, value, **detail):
    CHECKS.append(dict(name=name, passed=bool(value), **detail))


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    plan = json.loads((HERE / 'plan.json').read_text())
    for name, expected in plan['input_sha256'].items():
        if digest(ROOT / name) != expected:
            raise ValueError('Predeclared candidate input/source changed: ' + name)
    raw = Path('/proc/self/stat').read_text()
    fields = raw.rsplit(')', 1)[1].split()
    save('ready.json', dict(pid=os.getpid(), start_ticks=int(fields[19]), argv=sys.argv,
                           executable=sys.executable, source_and_input_pins=plan['input_sha256']))
    deadline = time.monotonic() + 60
    while not (HERE / 'continue-after-host-observation').exists():
        if time.monotonic() > deadline:
            raise TimeoutError('Independent actual host-generation observation was not released')
        time.sleep(.1)
    import importlib.metadata as metadata
    import numpy as np
    import gemmi
    from scipy.special import ndtr
    from pymatgen.io.cif import CifParser
    from pymatgen.analysis.diffraction.xrd import XRDCalculator
    # -I intentionally excludes cwd; import exactly the frozen reports source.
    sys.path.insert(0, str(HERE))
    import provider_candidate as candidate
    check('isolated_exact_runtime', sys.prefix == str(ROOT / '.cache/diffraction-physics-001/venv'))
    check('pinned_Gemmi_and_pymatgen', gemmi.__version__ == '0.7.5'
          and metadata.version('pymatgen') == '2026.10.24')
    check('neutral_IT92_default_no_global_change', gemmi.IT92_get_ignore_charge() is True)
    phases = [candidate.load_phase(name) for name in ('anatase', 'rutile')]
    phase_details = []
    all_hkls = 0
    for phase in phases:
        filename = candidate.INPUTS[phase.name][0]
        original = gemmi.read_small_structure(str(candidate.BUNDLE / filename))
        # Built-in independently sums symmetry mates, requiring crystallographic
        # occupancy at special positions. Direct candidate sums expanded sites.
        original.change_occupancies_to_crystallographic()
        oracle = gemmi.StructureFactorCalculatorX(original.cell)
        F_relative = intensity_relative = coefficient_relative = F_absolute = 0.
        failed_amplitudes = []
        extinct = 0
        for hkl in itertools.product(range(-4, 5), repeat=3):
            ours = candidate.structure_factor(phase, hkl)
            reference = oracle.calculate_sf_from_small_structure(original, hkl)
            difference = abs(ours - reference)
            allowed = max(1e-5, 1e-6 * abs(reference))
            if difference > allowed:
                failed_amplitudes.append(dict(hkl=hkl, direct=[ours.real, ours.imag],
                                              builtin=[reference.real, reference.imag],
                                              absolute_error=difference, predeclared_limit=allowed))
            F_absolute = max(F_absolute, difference)
            if abs(reference) > 1e-4:
                F_relative = max(F_relative, difference / abs(reference))
                intensity_relative = max(intensity_relative,
                                         abs(abs(ours) ** 2 - abs(reference) ** 2) / abs(reference) ** 2)
            if hkl != (0, 0, 0) and gemmi.find_spacegroup_by_name(original.spacegroup_hm).operations().is_systematically_absent(hkl):
                extinct += 1
                check(phase.name + '_spacegroup_extinction_' + str(hkl), abs(ours) < 1e-8)
            all_hkls += 1
        check(phase.name + '_independent_direct_vs_builtin_complex_F_and_power',
              not failed_amplitudes and intensity_relative < 1e-5,
              maximum_absolute_F_error=F_absolute, maximum_relative_F_error=F_relative,
              maximum_relative_intensity_error=intensity_relative,
              failed_hkl_count=len(failed_amplitudes))
        for symbol in ('Ti', 'O'):
            element = gemmi.Element(symbol)
            coefs = tuple(element.it92.get_coefs())
            for stol2 in (0., .01, .1, .25, .4):
                direct = candidate.atomic_factor(coefs, stol2)
                builtin = element.it92.calculate_sf(stol2)
                coefficient_relative = max(coefficient_relative, abs(direct - builtin) / abs(builtin))
        check(phase.name + '_explicit_table_convention_matches_API', coefficient_relative < 2e-6,
              maximum_relative_difference=coefficient_relative)
        lines = candidate.powder_lines(phase)
        angle_error = d_error = power_error = 0.
        for line in lines:
            reference_power = sum(abs(oracle.calculate_sf_from_small_structure(original, hkl)) ** 2
                                  for hkl in line['hkls'])
            power_error = max(power_error, abs(reference_power - line['summed_structurefactor_power'])
                              / max(reference_power, 1e-12))
            for hkl in line['hkls']:
                d = original.cell.calculate_d(hkl)
                angle = math.degrees(2 * math.asin(candidate.WAVELENGTH_ANGSTROM / (2 * d)))
                angle_error = max(angle_error, abs(angle - line['two_theta_degree']))
                d_error = max(d_error, abs(d - line['d_angstrom']))
        check(phase.name + '_powder_multiplicity_and_integrated_power', power_error < 1e-5,
              maximum_relative_power_error=power_error)
        check(phase.name + '_all_enumerated_geometry_uses_independent_lattice',
              angle_error < 1e-6 and d_error < 1e-8,
              maximum_angle_error_degree=angle_error, maximum_d_error_angstrom=d_error)
        # Same exact atomic inputs, independent library geometry. Pymatgen uses
        # a different form-factor parameterization; no claim of equal tables.
        structure = CifParser(str(candidate.BUNDLE / filename), frac_tolerance=0).parse_structures(
            primitive=False, symmetrized=False, on_error='raise')[0]
        pattern = XRDCalculator(wavelength=candidate.WAVELENGTH_ANGSTROM,
                                symprec=0).get_pattern(structure, scaled=False,
                                                     two_theta_range=(15, 80))
        peak_error = max(min(abs(float(x) - row['two_theta_degree']) for row in lines)
                         for x in pattern.x)
        check(phase.name + '_pymatgen_selected_peak_geometry_only', peak_error < 1e-6,
              maximum_angle_error_degree=peak_error)
        api_pattern = [(float(x), float(y)) for x, y in zip(pattern.x, pattern.y, strict=True)]
        independent_mass = float(structure.composition.weight)
        check(phase.name + '_unitcell_mass_formula_bookkeeping',
              abs(phase.Z * phase.formula_mass_u - phase.unitcell_mass_u) < 1e-12
              and abs(independent_mass / phase.unitcell_mass_u - 1) < 1e-4,
              Gemmi_unitcell_mass_u=phase.unitcell_mass_u,
              pymatgen_atomic_weight_convention_unitcell_mass_u=independent_mass)
        phase_details.append(dict(phase=phase.name, source_sha256=phase.source_sha256,
                                  formula_mass_u=phase.formula_mass_u, Z=phase.Z,
                                  volume_angstrom3=phase.volume_angstrom3, ZMV=phase.ZMV,
                                  expanded_atoms=len(phase.atoms), all_angle_line_count=len(lines),
                                  multiplicities_sum=sum(l['multiplicity'] for l in lines),
                                  systematic_extinctions=extinct, lines=lines,
                                  failed_amplitude_details=failed_amplitudes,
                                  pymatgen_alternative_parameterization_raw_pattern=api_pattern,
                                  pymatgen_intensity_equivalence_asserted=False))
    check('fixed1458_hkl_amplitude_comparisons', all_hkls == 1458)
    edges = np.linspace(15., 80., 3251)
    pure_a = candidate.pattern(phases, [1., 0.], edges)
    pure_r = candidate.pattern(phases, [0., 1.], edges)
    mixture = candidate.pattern(phases, [.35, .65], edges)
    check('incoherent_phase_intensity_sum_not_amplitude_sum', np.allclose(
        mixture['signal_counts'], .35 * pure_a['signal_counts'] + .65 * pure_r['signal_counts'],
        rtol=1e-12, atol=1e-12))
    for weights in ([0., 1.], [.1, .9], [.35, .65], [.5, .5], [.7, .3], [1., 0.]):
        scales = [w / phase.ZMV for w, phase in zip(weights, phases, strict=True)]
        independent = [s * p.Z * p.formula_mass_u * p.volume_angstrom3
                       for s, p in zip(scales, phases, strict=True)]
        independent = np.asarray(independent) / sum(independent)
        check('HillHoward_ZMV_roundtrip_' + str(weights),
              np.allclose(independent, weights, rtol=0, atol=1e-15))
    equal_mass_scale_ratio = (1 / phases[0].ZMV) / (1 / phases[1].ZMV)
    volume_atomcount_ratio = (phases[1].unitcell_mass_u * phases[1].volume_angstrom3
                             / (phases[0].unitcell_mass_u * phases[0].volume_angstrom3))
    check('equal_mass_is_NOT_equal_Rietveld_scale',
          abs(equal_mass_scale_ratio - volume_atomcount_ratio) < 1e-15
          and abs(equal_mass_scale_ratio - 1) > .5)
    twice = candidate.pattern(phases, [.35, .65], edges, exposure=2.)
    check('exposure_linear_with_no_perphase_normalization', np.allclose(
        twice['expected_counts'], 2 * mixture['expected_counts'], rtol=1e-13, atol=1e-12))
    coarse = candidate.pattern(phases, [.35, .65], edges[::2])
    check('integrated_bin_refinement_conserves_counts', np.allclose(
        coarse['expected_counts'], mixture['expected_counts'].reshape(-1, 2).sum(axis=1),
        rtol=1e-11, atol=1e-10))
    wide = candidate.pattern(phases, [.35, .65], np.linspace(-100., 280., 3801))
    check('explicit_window_loss_not_silently_renormalized',
          all(p['counts_outside_window'] > 0 for p in mixture['phases'])
          and all(abs(p['window_counts'] + p['counts_outside_window']
                      - p['full_all_angle_line_counts']) < 1e-9 for p in mixture['phases'])
          and abs(sum(p['full_all_angle_line_counts'] for p in wide['phases'])
                  - float(wide['signal_counts'].sum())) < 1e-8)
    cdf_edges = np.array([24.9, 24.96, 25., 25.03, 25.2])
    sigma = .12 / (2 * math.sqrt(2 * math.log(2)))
    independent_cdf = np.array([.5 * (1 + math.erf((x - 25.) / (math.sqrt(2) * sigma)))
                                for x in cdf_edges])
    check('finite_bin_kernel_vs_independent_erf', np.allclose(
        candidate.gaussian_bin_fractions(cdf_edges, 25., .12), np.diff(independent_cdf),
        rtol=0, atol=2e-15))
    background = candidate.pattern(phases, [.35, .65], edges, background_per_degree=12.)
    check('background_is_exposure_and_bin_width_rate_not_peak_renormalization', np.allclose(
        background['expected_counts'] - mixture['expected_counts'], 12 * np.diff(edges),
        rtol=1e-10, atol=1e-11))
    shifted = candidate.pattern(phases, [.35, .65], edges, zero_shift_degree=.08)
    broadened = candidate.pattern(phases, [.35, .65], edges, fwhm_degree=.3)
    check('declared_zero_and_width_change_observation_not_source_composition',
          not np.allclose(shifted['expected_counts'], mixture['expected_counts'])
          and not np.allclose(broadened['expected_counts'], mixture['expected_counts'])
          and [p['mass_fraction'] for p in shifted['phases']] == [.35, .65])
    draw = candidate.synthetic_poisson(mixture['expected_counts'], 20261024)
    check('explicit_seed_reproduces_synthetic_Poisson_draw_not_new_experiment', np.array_equal(
        draw, candidate.synthetic_poisson(mixture['expected_counts'], 20261024)))
    invalid = [dict(weights=[-.1, 1.1]), dict(weights=[.3, .3]),
               dict(weights=[float('nan'), 0.]), dict(weights=[.35, .65], fwhm_degree=0),
               dict(weights=[.35, .65], exposure=-1), dict(weights=[.35, .65], gain=float('inf'))]
    for index, kwargs in enumerate(invalid):
        try:
            candidate.pattern(phases, edges_degree=edges, **kwargs)
        except ValueError:
            rejected = True
        else:
            rejected = False
        check('invalid_physical_or_acquisition_parameters_rejected_' + str(index), rejected)
    for index, bad in enumerate(([1., 1.], [2., 1.], [1., float('nan')])):
        try:
            candidate.gaussian_bin_fractions(bad, 1., .1)
        except ValueError:
            rejected = True
        else:
            rejected = False
        check('invalid_detector_edges_rejected_' + str(index), rejected)
    np.savez_compressed(HERE / 'synthetic-observation.npz', edges_degree=edges,
                        expected_counts=mixture['expected_counts'], synthetic_counts=draw,
                        anatase_pure=pure_a['expected_counts'], rutile_pure=pure_r['expected_counts'],
                        shifted_counts=shifted['expected_counts'], broadened_counts=broadened['expected_counts'])
    for name, expected in plan['input_sha256'].items():
        check('final_input_currentness_' + name, digest(ROOT / name) == expected)
    check('no_SDK_model_GPU_framework_import', not any(n.startswith(
        ('torch', 'warp', 'newton', 'isaaclab', 'cupy')) for n in sys.modules))
    passed = bool(CHECKS) and all(c['passed'] for c in CHECKS)
    result = dict(status='passed_bounded_synthetic_forward_candidate' if passed else 'failed',
                  checks=CHECKS, utc=datetime.now(timezone.utc).isoformat(),
                  phases=phase_details, amplitude_hkls=all_hkls,
                  declared_equal_mass_anatase_rutile_scale_ratio=equal_mass_scale_ratio,
                  acquisition=dict(wavelength_angstrom=candidate.WAVELENGTH_ANGSTROM,
                                   angular_edges=[15., 80.], bins=3250, fwhm_degree=.12,
                                   gain=1000., exposure=1., known_construction_mass_fractions=[.35, .65],
                                   synthetic_Poisson_seed=20261024),
                  mixture_window_counts=[{k: v for k, v in p.items() if k != 'counts'}
                                         for p in mixture['phases']],
                  artifact_sha256={'synthetic-observation.npz': digest(HERE / 'synthetic-observation.npz')},
                  cross_tool_intensity_scope='Direct expanded-cell sum vs Gemmi asymmetric/symmetry sum: '
                      'independent algorithms, SHARED exact neutralIT92 coefficient table. '
                      'Pymatgen uses a different scattering parameterization and only validates geometry here.',
                  empirical_phase_accuracy_qualified=False, phase_benchmark_implemented=False,
                  mass_fraction_experimental_calibration=False, historical_PG_AIF_structure_truth=False,
                  unknown_amorphous_fraction_supported=False, actor_decision_or_discovery=False,
                  SDK_steps=0, model_calls=0, GPU_used=False, figures_or_videos=False)
    save('diagnostic.json', result)
    print(json.dumps(dict(status=result['status'], checks=len(CHECKS),
                          failed=[c['name'] for c in CHECKS if not c['passed']])), flush=True)
    return 0 if passed else 1


try:
    raise SystemExit(main())
except BaseException as error:
    if not isinstance(error, SystemExit) or error.code not in (0, None):
        save('failure.json', dict(error=repr(error), checks=CHECKS,
                                  SDK_steps=0, model_calls=0, GPU_used=False))
    raise

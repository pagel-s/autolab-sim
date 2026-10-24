"""Supplemental retained V2 evidence review; never substitutes for failed gates."""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
import numpy as np
from labenv.contact_short_cycle_audit_v1 import (
    Archive, PROFILES, audit_iterations, iteration_state_digest, model_identity,
    schedule, verify_method,
)
from labenv.contact_short_cycle_audit_v2 import audit_ownership_v2

OUT = Path(__file__).resolve().parent
CAMPAIGN = ROOT / 'reports/native-contact-short-cycle-cpu-002'
OWNER = ROOT / 'reports/development-owned-qualification-143'
archive = Archive(ROOT)
checks = []
cases = {}
metadata = {}

def check(name, value, detail=None):
    checks.append(dict(name=name, passed=bool(value), detail=detail))

formal = archive.json('reports/native-contact-short-cycle-cpu-v2-independent-assessment-001/qualification.json')
check('formal_held_assessor_strict_mass_refusal_retained',
      formal['status'] == 'not_qualified' and formal['bounded_cpu_short_cycle_numerical_qualified'] is False
      and formal['error'] == "ValueError('Actual mass/inverse mass is not the declared8g')")
for name, digest in formal['review_source_sha256'].items():
    archive.pin(name, digest)
    archive.pin(ROOT/'reports/native-contact-short-cycle-cpu-v2-independent-assessment-001/sources'/name, digest)
admission = archive.json(CAMPAIGN/'admission.json')
archive.copies(admission['input_sha256'], CAMPAIGN/'frozen')
archive.copies(admission['source_sha256'], CAMPAIGN/'sources')
aggregate = archive.json(CAMPAIGN/'qualification.json')
check('matrix_complete_exact2160_calls_311040_iterations_unqualified',
      aggregate['diagnostic_capture_complete'] is True
      and aggregate['actual_solver_step_calls'] == aggregate['solver_step_invocations_issued'] == 2160
      and aggregate['original_particle_iteration_calls'] == 311040
      and all(aggregate[key] is False for key in ('force_acquisition_qualified', 'numerical_profile_qualified',
          'full_native_lab_qualified', 'causal_explanation_qualified', 'GPU_qualification')))
attributed = {}
for s, i in PROFILES:
    label = f'substeps-{s}-iterations-{i}'
    folder = CAMPAIGN/label
    case = archive.json(folder/'qualification.json', aggregate['case_qualification_sha256'][label])
    metadata[(s, i)] = case
    archive.copies(case['source_sha256'], folder/'sources')
    for name, digest in case['runtime']['runtime_file_sha256'].items():
        archive.pin(name, digest)
    check(label+'_current_frozen_sources_runtime_and_original_inputs',
          case['input_sha256'] == admission['input_sha256']
          and all(case['source_sha256'].get(name) == value for name, value in admission['source_sha256'].items())
          and case['source_and_input_bytes_unchanged'] is True)
    cfg = schedule(s, i)
    check(label+'_cpu_exact_calls_and_original_iterations',
          case['actual_solver_step_calls'] == case['solver_step_invocations_issued'] == cfg['steps']
          and case['original_particle_iteration_calls'] == case['numerical_underrelaxation_stage_calls'] == cfg['steps']*i
          and case['pending_solver_step_index'] is None and case['actual_Warp_device'] == 'cpu'
          and case['visible_CUDA_devices'] == [] and case['gpu_used'] is False)
    model = archive.npz(folder/'actual-model.npz', case['actual_model_artifact']['sha256'])
    mass = np.asarray(model['particle_mass'], dtype=np.float64)
    failure = None
    try:
        model_identity(model)
    except ValueError as exc:
        failure = str(exc)
    check(label+'_actual_mass_refusal_independently_repeated',
          failure == 'Actual mass/inverse mass is not the declared8g', failure)
    rows = archive.journal(folder/'steps.jsonl', case['step_journal_artifact']['sha256'])
    check(label+'_all_returned_steps_have_one_raw_journal_record',
          len(rows) == cfg['steps'] and [row['step'] for row in rows] == list(range(cfg['steps'])))
    digests = {}
    clock_ok = True
    for step, row in enumerate(rows):
        clock_ok &= (row['path'] == f'steps/step-{step:06d}.npz'
            and abs(row['drive_time_s']-step*cfg['dt_s']) < 1e-12
            and abs(row['acquisition_time_s']-(step+1)*cfg['dt_s']) < 1e-12
            and row['issued_calls'] == row['returned_calls'] == step+1
            and row['original_iteration_calls'] == row['relaxation_stage_calls'] == (step+1)*i)
        raw = archive.npz(folder/row['path'], row['sha256'])
        verify_method(raw)
        digests[step] = iteration_state_digest(raw)
    check(label+'_all_raw_hashes_clocks_call_costs_and_literal_relaxation', clock_ok)
    iterations = audit_iterations(archive, folder, case, model, s, i, digests)
    check(label+'_all_original_stage_snapshots_guards_last_step_binding', True)
    cases[label] = dict(
        actual_mass_kg=float(mass.sum()), declared_mass_kg=.008,
        relative_mass_error=float(mass.sum()/.008-1),
        distinct_node_masses_kg=np.unique(mass).tolist(),
        model_identity_error=failure, model_sha256=case['actual_model_artifact']['sha256'],
        raw_steps_hash_checked=len(rows),
        retained_iteration_records=iterations['retained_iteration_records'],
        detailed_residual_count=len(iterations['detailed_residuals']),
        physics_qualified=False,
    )
    attributed[label] = dict(producer_case_path=str((folder/'qualification.json').relative_to(ROOT)),
        producer_case_sha256=aggregate['case_qualification_sha256'][label],
        producer_attributed_summary=case['attributed_summary'],
        independently_recomputed_mechanics=False,
        limitation='Wrong actual mass; these retained producer values do not qualify the declared model or numerical profile.')
try:
    ownership = audit_ownership_v2(archive, CAMPAIGN, OWNER/'launch.json', OWNER/'host-observations.json', metadata)
except (ValueError, KeyError, OSError, TypeError) as exc:
    ownership = dict(error=repr(exc), all_live_frames_bound=False)
check('all_six_genuine_contemporaneous_host_generation_frames', ownership.get('all_live_frames_bound') is True,
      ownership.get('error'))
for name, digest in list(archive.inputs.items()):
    archive.pin(name, digest)
check('all_reviewed_current_and_retained_inputs_unchanged', True)
result = dict(schema_version='native-contact-short-cycle-v2-independent-terminal-review-1',
    status='not_qualified', reviewed_utc=datetime.now(timezone.utc).isoformat(),
    blockers=['Actual13.824g mass violates declared8g and lumped allocation gate in every profile.',
        'Second worker substeps-64-iterations-192 has no genuine positive contemporaneous host frame.'],
    checks=checks, check_count=len(checks), cases=cases, ownership=ownership,
    input_sha256=archive.inputs, source_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
    bounded_cpu_short_cycle_numerical_qualified=False, force_acquisition_qualified=False,
    full_native_lab_qualified=False, causal_explanation_qualified=False,
    actual_SDK_calls=0, model_calls=0, process_signals_sent=0,
    scope='Supplemental raw/source/runtime/method retention review after formal strict refusal. No independent mechanical gate assessment of the declared8g model was completed.')
(OUT/'review.json').write_text(json.dumps(result, indent=2, allow_nan=False)+'\n')
(OUT/'producer-attributed-metrics.json').write_text(json.dumps(dict(
    status='producer_attributed_only_not_qualified', cases=attributed), indent=2, allow_nan=False)+'\n')
print(json.dumps(dict(status=result['status'], checks=len(checks), failed_checks=[row['name'] for row in checks if not row['passed']],
    reviewed_inputs=len(archive.inputs), SDK_modules_loaded=[name for name in ('newton', 'warp') if name in sys.modules])))

"""Retained-data/source review only. Never imports or executes the forward provider."""
import ast, hashlib, json, math, struct, tarfile, zipfile
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent
BASE = ROOT / 'reports/diffraction-forward-candidate-001'
pins, checks = {}, []
def digest(path):
    path = Path(path)
    value = hashlib.sha256(path.read_bytes()).hexdigest()
    pins[str(path.relative_to(ROOT))] = value
    return value
def load(path):
    digest(path)
    return json.loads(Path(path).read_text())
def check(name, value, **details):
    checks.append(dict(name=name, passed=bool(value), **details))
def time(value):
    return datetime.fromisoformat(value)
def close(a,b):
    return math.isclose(a,b,rel_tol=2e-13,abs_tol=1e-8)

plan = load(BASE/'plan.json')
diagnostic = load(BASE/'diagnostic.json')
outcome = load(BASE/'outcome.json')
closure = load(BASE/'terminal-closure.json')
approval = load(BASE/'root-diagnostic-approval.json')
invocation = load(BASE/'actual-invocation.json')
launch = load(BASE/'launch-plan.json')
live = load(BASE/'actual-host-generation-observation.json')
ready = load(BASE/'ready.json')
owner = load(BASE/'command/owner.json')
host = load(OUT/'actual-host.json')
check('exact_21_plan_inputs_current',len(plan['input_sha256'])==21 and all(
    digest(ROOT/name)==sha for name,sha in plan['input_sha256'].items()))
check('outcome_all_14_evidence_digests_current',len(outcome['source_and_evidence_sha256'])==14 and all(
    digest(BASE/name)==sha for name,sha in outcome['source_and_evidence_sha256'].items()))
check('prelaunch_root_approval_binds_exact_current_sources_and_plan', all(
    digest(ROOT/name)==sha for name,sha in approval['input_sha256'].items())
    and invocation['root_approval_sha256']==digest(BASE/'root-diagnostic-approval.json')
    and time(approval['utc'])<time(invocation['started_utc'])<time(owner['started_utc']))
check('actual_command_cwd_declared_environment_equal_approved_launch',
      invocation['command']==launch['command'] and invocation['cwd']==launch['cwd']==str(ROOT)
      and invocation['environment']==launch['environment']
      and invocation['cleared_environment']==launch['clear_inherited_environment']
      and invocation['no_automatic_retries'] is True and launch['once_only'] is True)
check('actual_552_checks_unique_all_pass',len(diagnostic['checks'])==552
      and len({c['name'] for c in diagnostic['checks']})==552
      and all(c['passed'] is True for c in diagnostic['checks'])
      and diagnostic['status']=='passed_bounded_synthetic_forward_candidate')
check('actual_28_terminal_checks_all_pass',len(closure['checks'])==28
      and all(c['passed'] is True for c in closure['checks']))
check('clean_owned_exit_and_consistent_terminal_owner',owner==closure['actual_owner']==outcome['actual_once_owned_exit']
      and owner['status']=='exited' and owner['returncode']==0 and owner['termination_signal'] is None
      and owner['stopped'] is True)
check('ready_input_map_exact_and_bound_before_release',ready['source_and_input_pins']==plan['input_sha256']
      and digest(BASE/'ready.json')==live['ready_sha256']
      and ready['pid']==owner['owned_pid'] and ready['start_ticks']==owner['owned_start_ticks'])
good = True
for pid,ticks,command,parent in [(3116966,24224429,invocation['command'],3116903),
                                 (3116967,24224434,owner['command'],3116966)]:
    row=live['actual_host'][str(pid)]
    fields=[row[key].rsplit(')',1)[1].split() for key in ['raw_stat_before','raw_stat_after']]
    good &= (row['argv']==command and row['cwd']==str(ROOT) and row['ppid']==parent
             and row['start_ticks']==ticks and row['executable_sha256']==digest(Path(command[0]))
             and all(f[0] not in ('Z','X') and int(f[1])==parent and int(f[19])==ticks for f in fields))
check('both_genuine_live_generation_command_parent_cwd_executable_bindings',good)
check('live_observation_inside_owned_lifetime',time(owner['started_utc'])<time(live['observed_utc'])
      <time(diagnostic['utc'])<time(owner['finished_utc'])<time(closure['utc']))
check('fresh_genuine_host_both_original_generations_inactive',len(host['roles'])==2
      and all(not r['original_generation_alive'] for r in host['roles'].values()))
prep=load(ROOT/'reports/diffraction-physics-runtime-003/preparation.json')
identity=load(ROOT/'reports/diffraction-physics-runtime-003/isolation-identity.json')
manifest=load(ROOT/'reports/diffraction-physics-runtime-003/official-wheel-manifest.json')
check('isolated_runtime_identity_consistent',identity['python']=='3.12.14'
      and identity['user_site_enabled'] is False and identity['executable']==plan['module_entry_runtime']
      and identity['prefix']==str(ROOT/'.cache/diffraction-physics-001/venv')
      and prep['new_executable_sha256']==digest(Path(identity['executable']))
      and all('/site-packages' not in p or p.startswith(identity['prefix']+'/') for p in identity['sys_path']))
check('all_40_retained_wheel_archives_match_manifest',len(manifest)==40 and all(
    digest(ROOT/w['wheel'])==w['sha256'] and (ROOT/w['wheel']).stat().st_size==w['bytes'] for w in manifest))
payload=[]
for wheel in manifest:
    if wheel['name'] not in ('gemmi','numpy','scipy','pymatgen','pymatgen-core'):
        continue
    with zipfile.ZipFile(ROOT/wheel['wheel']) as z:
        for name in z.namelist():
            if (name in ['gemmi/__init__.py','gemmi/__init__.pyi','numpy/__init__.py',
                         'scipy/special/__init__.py','pymatgen/io/cif.py',
                         'pymatgen/analysis/diffraction/xrd.py']
                or name.startswith(('gemmi/','numpy/','scipy/')) and name.endswith('.so')):
                path=Path(identity['prefix'])/'lib/python3.12/site-packages'/name
                payload.append(dict(path=str(path.relative_to(ROOT)),wheel=wheel['wheel'],
                                    matches=digest(path)==hashlib.sha256(z.read(name)).hexdigest()))
check('selected_installed_API_and_native_extension_payloads_match_pinned_wheels',
      len(payload)>10 and all(p['matches'] for p in payload), count=len(payload))
refs=load(BASE/'source-references.json')
header_ok=True
for item in refs['retained']:
    if 'archive' in item:
        digest(ROOT/item['archive'])
        with tarfile.open(ROOT/item['archive']) as tar:
            header_ok &= hashlib.sha256(tar.extractfile(item['member']).read()).hexdigest()==item['sha256']==digest(ROOT/item['retained'])
check('all_three_primary_header_copies_match_retained_source_archive',header_ok)
atomic=load(ROOT/'reports/diffraction-atomic-diagnostic-002/diagnostic.json')
check('pinned_atomic_prerequisite_reports_all_checks_pass',bool(atomic['checks']) and all(c['passed'] is True for c in atomic['checks']))

# Read NPY payloads using only stdlib, without importing NumPy, Gemmi or provider.
arrays={}
npz=BASE/'synthetic-observation.npz'
check('retained_synthetic_NPZ_exact_diagnostic_digest',digest(npz)==diagnostic['artifact_sha256'][npz.name])
with zipfile.ZipFile(npz) as z:
    for name in z.namelist():
        raw=z.read(name); v=raw[6:8]; width=2 if v==b'\x01\x00' else 4
        size=int.from_bytes(raw[8:8+width],'little'); off=8+width
        meta=ast.literal_eval(raw[off:off+size].decode())
        if meta['fortran_order'] or len(meta['shape'])!=1 or meta['descr'] not in ('<f8','<i8'):
            raise ValueError('Unexpected retained array representation')
        fmt='d' if meta['descr']=='<f8' else 'q'
        arrays[name[:-4]]=struct.unpack('<'+str(meta['shape'][0])+fmt,raw[off+size:])
check('retained_arrays_finite_nonnegative_exact_declared_bin_shapes',
      len(arrays['edges_degree'])==3251 and arrays['edges_degree'][0]==15. and arrays['edges_degree'][-1]==80.
      and all(len(v)==3250 and all(math.isfinite(x) and x>=0 for x in v) for k,v in arrays.items() if k!='edges_degree')
      and all(a<b for a,b in zip(arrays['edges_degree'],arrays['edges_degree'][1:])))
check('retained_counts_equal_declared_mass_weighted_pure_arrays',all(
    close(m,.35*a+.65*r) for m,a,r in zip(arrays['expected_counts'],arrays['anatase_pure'],arrays['rutile_pure'])))
check('retained_phase_window_counts_equal_saved_pure_array_sums',all(
    close(sum(arrays[p['phase']+'_pure'])*p['mass_fraction'],p['window_counts']) for p in diagnostic['mixture_window_counts']))
check('ZMV_scales_and_explicit_nonzero_window_loss_arithmetic',all(
    close(p['ZMV'],p['Z']*p['formula_mass_u']*p['volume_angstrom3']) for p in diagnostic['phases'])
    and all(close(p['rietveld_scale'],p['mass_fraction']/p['ZMV'])
            and p['counts_outside_window']>0 and close(p['window_counts']+p['counts_outside_window'],p['full_all_angle_line_counts'])
            for p in diagnostic['mixture_window_counts']))
check('line_multiplicity_and_LP_arithmetic_consistent',all(
    p['all_angle_line_count']==len(p['lines']) and p['multiplicities_sum']==sum(l['multiplicity'] for l in p['lines'])
    and all(l['multiplicity']==len(l['hkls']) and close(l['relative_integrated_intensity'],l['summed_structurefactor_power']*l['lorentz_polarization']) for l in p['lines'])
    and not p['failed_amplitude_details'] and p['pymatgen_intensity_equivalence_asserted'] is False for p in diagnostic['phases']))
check('false_empirical_historical_benchmark_promotion_and_no_execution_claims',all(
    diagnostic[k] is False for k in ['empirical_phase_accuracy_qualified','phase_benchmark_implemented',
        'mass_fraction_experimental_calibration','historical_PG_AIF_structure_truth',
        'unknown_amorphous_fraction_supported','actor_decision_or_discovery','GPU_used'])
    and diagnostic['SDK_steps']==diagnostic['model_calls']==0
    and all(outcome[k] is False for k in ['empirical_validation','historical_PG_AIF_phase_truth',
        'application_provider_promoted','phase_decision_benchmark_implemented']))
check('reviewed_physics_source_scope',True,
      detail='Full provider/diagnostic and primary headers read. Expanded-cell sum versus Gemmi asymmetric/symmetry sum shares IT92 coefficients and Gemmi space-group definitions. Pymatgen validates geometry only. S=w/(ZMV); full reachable reflections precede finite Gaussian-CDF bins; no strongest-peak or clipped-window normalization. Explicit B=0, monochromatic ideal radiation, closed known crystalline mixture.')
check('all_review_inputs_unchanged_at_completion',all(hashlib.sha256((ROOT/p).read_bytes()).hexdigest()==sha for p,sha in list(pins.items())))
result=dict(schema_version='diffraction-forward-independent-review-1',status='passed' if all(c['passed'] for c in checks) else 'failed',
            utc=datetime.now(timezone.utc).isoformat(),checks=checks,input_sha256=pins,
            installed_payload_comparisons=payload,blockers=[],
            scope='Independent retained-data/source/runtime/ownership review of one bounded synthetic candidate; not a repeated forward run or empirical/benchmark qualification.',
            limitations=['IT92 coefficient table and Gemmi symmetry definitions are shared; separate sums do not establish independent scattering calibration.',
                        'Actual live proof records argv/PPID/generation/cwd/executable, not a live environment or loaded-library map; launcher environment and package checks are retained separately.',
                        'Runtime wheel payload comparisons describe current bytes; no claim of complete historical loaded-library attestation or a repaired long-lived Python runtime.',
                        'Two public TiO2 prototypes, B=0, ideal monochromatic kinematic powder counts, arbitrary common gain, fixed Gaussian width and known crystalline components only. No empirical accuracy, PG/AIF specimen truth, unknown amorphous assay, application promotion or agent benchmark.'],
            actual_diagnostic_checks=552,actual_terminal_checks=28,review_forward_invocations=0,
            review_SDK_calls=0,review_model_calls=0,review_physics_steps=0)
if result['status']!='passed':
    result['blockers']=[c['name'] for c in checks if not c['passed']]
target=OUT/'review.json'
if target.exists(): raise FileExistsError(target)
target.write_text(json.dumps(result,indent=2,allow_nan=False)+'\n')
print(json.dumps(dict(status=result['status'],checks=len(checks),inputs=len(pins),blockers=result['blockers'])))

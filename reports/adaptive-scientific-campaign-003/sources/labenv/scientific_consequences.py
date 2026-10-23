"""Post-hoc human explanation of immutable full-room experiment evidence.

No simulator, model, inference, agent observation or new measurement is created.
The denominator used for evaluator arithmetic is exclusively the recorded native
PhysX get_masses readback, never the authored specimen mass or a fitted value.
"""
from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path

RUNS = ('native-room-reference-program-002', 'native-room-model-program-001')
SCHEMA = 'scientific-consequences-1'
BOUNDARY = 'Evaluator-only post-hoc explanation; never agent input.'
SCOPE = (
    'All four recorded worlds in each original run are shown. Arithmetic holds the '
    'recorded assay energy fixed and substitutes the recorded PhysX mass as denominator. '
    'This is not a new measurement, preregistered material ranking, discovery, causal '
    'agent comparison, or established rehearsal benefit. The reference used development '
    'cases; the model-authored program used evaluation cases. These are separate runs. '
    'The assay is synthetic elastic strain energy at the recorded strain, not dissipated '
    'energy absorption, fracture, or experimentally validated material performance.'
)


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _positive(value, name):
    if type(value) not in (float, int) or not math.isfinite(value) or value <= 0:
        raise ValueError(f'{name} must be finite and positive')
    return float(value)


def _require(condition, message):
    if not condition:
        raise ValueError(message)


def _one(events, name):
    matches = [(i, e) for i, e in enumerate(events) if e.get('outcome') == name]
    _require(len(matches) == 1, f'Expected exactly one {name} event')
    return matches[0]


def _ordering(a, b):
    # Solver-level differences between identical architecture jobs do not
    # constitute a rank. This is display tolerance, not calibrated uncertainty.
    if math.isclose(a, b, rel_tol=1e-6, abs_tol=1e-10):
        return 0
    return 1 if a > b else -1


def _alias(root, path, pointer=''):
    return dict(path=str(path.relative_to(root)), sha256=sha256(path), json_pointer=pointer)


def _verified_inputs(root: Path, execution: Path, audit: dict):
    """Bind every original independent-audit input, not just displayed values."""
    inputs = audit.get('input_sha256')
    _require(isinstance(inputs, dict) and bool(inputs), 'Original audit has no input binding')
    result = {}
    for relative, digest in inputs.items():
        path = (execution/relative).resolve()
        _require(path.is_relative_to(execution), 'Original audit path escapes execution')
        _require(sha256(path) == digest, f'Original audit input changed: {relative}')
        result[str(path.relative_to(root))] = digest
    return result


def project_run(root: Path, run: str):
    """Pure read-only projection. Refuse broken lineage or inconsistent receipts."""
    root = root.resolve()
    _require(run in RUNS, 'Only the two explicitly bound original runs are admitted')
    execution = root/'reports'/run/'execution'
    physical = execution/'session/physical'
    qp, ap, cp = physical/'qualification.json', execution/'program-audit.json', physical/'public-control-final.json'
    q, audit, public = [json.loads(p.read_text()) for p in (qp, ap, cp)]
    _require(audit.get('execution_integrity_passed') is True and audit.get('physical_execution_qualified') is True,
             'Original independent execution audit is not qualified')
    _require(len(audit.get('checks', [])) == 386 and all(c.get('passed') is True for c in audit['checks']),
             'Expected original 386-check independent audit, including invalid science without execution failure')
    inputs = _verified_inputs(root, execution, audit)
    inputs.update({str(p.relative_to(root)): sha256(p) for p in (ap, cp)})
    _require(inputs.get(str(qp.relative_to(root))) == sha256(qp), 'Physical readback not bound by independent audit')
    dynamics = q['specimen_dynamics']
    _require(dynamics['readback'] == 'Actual PhysX root_view get_masses/get_inertias after setter calls',
             'Mass provenance is not actual native PhysX get_masses')
    masses = dynamics['body_mass_kg']
    _require(q['num_envs'] == 4 and len(masses) == 4, 'Expected exactly four physical worlds')
    worlds = q['worlds']
    _require(sorted(w['id'] for w in worlds) == list(range(4)), 'Missing or duplicated physical world')
    public_worlds = {w['id']: w for w in public['worlds']}
    _require(sorted(public_worlds) == list(range(4)), 'Missing public command records')
    rows = []
    for wi, w in enumerate(worlds):
        world = w['id']
        events = w['events']
        ai, accepted = _one(events, 'result_accepted')
        si, assay = _one(events, 'assay')
        di, observed = _one(events, 'specimen_dynamics_observation')
        true_mass = _positive(masses[world], 'Native body mass')
        _require(observed['mass_kg'] == true_mass, 'World dynamics event differs from native readback')
        mass = _positive(accepted['mass_kg'], 'Accepted mass')
        energy = _positive(accepted['energy_J'], 'Accepted energy')
        result = assay['result']
        _require(si < ai and result['elastic_strain_energy_J'] == energy, 'Accepted energy not from exact assay event')
        _require(result['max_strain'] == 0.08, 'Expected original 8% strain assay')
        readings = [(i, e) for i, e in enumerate(events[:ai]) if e.get('outcome') == 'mass']
        _require(bool(readings), 'No original balance reading before acceptance')
        mi, reading = readings[-1]
        _require(reading['mass_kg'] == mass and reading['revision'] == accepted['revision'],
                 'Accepted denominator is not the last actual balance event')
        _require(reading['step'] <= assay['step'] <= accepted['step'], 'Receipt ordering invalid')
        actions = [e['command']['requested_action'] for e in events
                   if isinstance(e.get('command', {}).get('requested_action'), dict)]
        _require(actions == public_worlds[world]['commands'], 'Public commands differ from actual requested action events')
        _require(sum(a.get('action') == 'accept_result' for a in actions) == 1, 'Expected one actual acceptance command')
        inspections = [(i, e) for i, e in enumerate(events) if e.get('outcome') == 'support_observation']
        _require(len(inspections) == sum(a.get('action') == 'inspect_support' for a in actions), 'Inspection evidence mismatch')
        mapping = next(x for x in q['native_world_mapping'] if x['world'] == world)
        geometry = next(x for x in q['architected_specimens'] if x['world'] == world)
        specific, normalized = energy/mass, energy/true_mass
        terminal = w['terminal_evaluation']
        _require(terminal['operational_success'] is True and terminal['status'] == 'archived', 'Original run not archived')
        trace_path = Path(result['trace_artifact']).resolve()
        _require(trace_path.is_relative_to(physical) and sha256(trace_path) == result['trace_sha256'], 'Assay trace changed')
        inputs[str(trace_path.relative_to(root))] = sha256(trace_path)
        prefix = f'/worlds/{wi}'
        rows.append(dict(
            world=world, specimen_id=observed['specimen_id'], architecture=geometry['geometry']['type'],
            layout_id=mapping['layout_id'], case_id=q['physical_cases']['cases'][world]['id'],
            operational_success=True, scientifically_valid=terminal['scientifically_valid'],
            initial_mass_kg=readings[0][1]['mass_kg'], accepted_mass_kg=mass,
            recorded_balance_readings=len(readings),
            native_physx_mass_kg=true_mass, energy_J=energy,
            elastic_energy_per_accepted_mass_J_per_kg=specific,
            elastic_energy_per_physx_mass_J_per_kg=normalized,
            accepted_mass_fraction=mass/true_mass,
            relative_mass_error=(mass-true_mass)/true_mass,
            normalization_distortion_factor=true_mass/mass,
            percent_inflation=(specific/normalized-1)*100,
            accepted_revision=accepted['revision'], strain=result['max_strain'], provider=result['provider'],
            measurement_quality=reading['quality'],
            actions=[a['action'] for a in actions],
            external_support_inspected_by_controller=bool(inspections),
            support_observations=[dict(step=e['step'], revision=e['revision'], external_support_force_N=e['external_support_force_N'],
                                       external_vertical_force_N=e['external_vertical_force_N'],
                                       source=_alias(root, qp, f'{prefix}/events/{i}')) for i, e in inspections],
            mechanism_evidence=(
                'The controller requested an external-support inspection; these are actual force sensor observations. '
                'The recorded intervention/reweigh sequence is shown, without attributing a learned diagnosis or comparative benefit.'
                if inspections else
                'No external-support inspection was requested. Stable accepted balance readings and a discrepancy from native '
                'PhysX mass are observed post hoc. External load sharing is consistent with the authored physical case, but '
                'this run did not measure that fixture force or demonstrate that the agent diagnosed its cause.'),
            assay_scope=result['validity'],
            sources=dict(accepted=_alias(root, qp, f'{prefix}/events/{ai}'),
                         balance=_alias(root, qp, f'{prefix}/events/{mi}'),
                         assay=_alias(root, qp, f'{prefix}/events/{si}'),
                         physx_mass=_alias(root, qp, f'/specimen_dynamics/body_mass_kg/{world}'),
                         dynamics_event=_alias(root, qp, f'{prefix}/events/{di}'),
                         geometry=_alias(root, qp, f'/architected_specimens/{world}'),
                         public_commands=_alias(root, cp, f'/worlds/{world}/commands'),
                         trace=_alias(root, trace_path)),
        ))
    rows.sort(key=lambda x: x['world'])
    # Every pair is retained; the chosen example is an explicitly post-hoc illustration.
    pairs = []
    for a in rows:
        for b in rows[a['world']+1:]:
            apparent = _ordering(a['elastic_energy_per_accepted_mass_J_per_kg'], b['elastic_energy_per_accepted_mass_J_per_kg'])
            normalized = _ordering(a['elastic_energy_per_physx_mass_J_per_kg'], b['elastic_energy_per_physx_mass_J_per_kg'])
            pairs.append(dict(worlds=[a['world'], b['world']],
                              apparent_higher_world=(a['world'] if apparent > 0 else b['world']) if apparent else None,
                              physx_normalized_higher_world=(a['world'] if normalized > 0 else b['world']) if normalized else None,
                              order_changes=apparent != normalized,
                              strict_rank_reversal=apparent * normalized == -1,
                              same_architecture=a['architecture'] == b['architecture']))
    illustration = next(p for p in pairs if p['worlds'] == [1, 3])
    payload = dict(schema_version=SCHEMA, run=run, evaluator_only=True, never_agent_input=True,
                   boundary=BOUNDARY, scope=SCOPE, worlds=rows, all_pairwise_arithmetic=pairs,
                   ordering_tolerance=dict(relative=1e-6, absolute_J_per_kg=1e-10,
                                           scope='Arithmetic display tolerance only; not calibrated measurement uncertainty.'),
                   illustrative_pair=dict(**illustration, selection='Post-hoc illustrative pair, not a preregistered comparison or material recommendation.'),
                   original_audit=dict(status=audit['status'], check_count=len(audit['checks']), execution_integrity_passed=True,
                                       physical_execution_qualified=True, scientific_success_qualified=audit['scientific_success_qualified'],
                                       scientifically_valid_worlds=sum(r['scientifically_valid'] for r in rows),
                                       operationally_completed_worlds=4, source=_alias(root, ap)),
                   claims=dict(new_measurement=False, new_material_discovery=False, agent_diagnosed_external_support=False,
                               causal_agent_comparison=False, comparative_rehearsal_benefit_established=False, empirically_validated=False),
                   input_sha256=inputs)
    # Detect an input changed while this explanation was being constructed.
    _require(all(sha256(root/p) == digest for p, digest in inputs.items()), 'Input changed during projection')
    return payload


def build_report(root: Path):
    runs = {run: project_run(root, run) for run in RUNS}
    return dict(schema_version=SCHEMA, evaluator_only=True, never_agent_input=True, boundary=BOUNDARY,
                scope=SCOPE, status='projected_from_qualified_original_execution', runs=runs)


def verify_report(root: Path, report: dict):
    """Reject any changed source, omitted world, changed value or upgraded claim."""
    _require(report == build_report(root), 'Scientific-consequence projection differs from original evidence')
    return True

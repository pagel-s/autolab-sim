"""Typed views of actual public evidence; no planning, ranking or hidden scores."""

def count(value, name):
    if type(value) is not int or value < 0:
        raise ValueError('Nonnegative observed integer required: '+name)
    return value


def lineage(observation):
    """Project only source identifiers actually present in a released observation."""
    if type(observation) is not dict:
        return []
    groups = (list(observation.values()) if {'background', 'reference'}.issubset(observation)
              else [observation])
    result = []
    for group in groups:
        if type(group) is not dict or not isinstance(group.get('source_sha256'), str):
            continue
        projected = {key: group[key] for key in (
            'recipe_id', 'role', 'source_member', 'source_sha256', 'source_csv_line',
            'candidate_wells') if key in group}
        for key, value in projected.items():
            if key == 'source_csv_line':
                count(value, key)
            elif key == 'candidate_wells':
                if type(value) is not list or any(type(v) is not str for v in value):
                    raise ValueError('Recorded well identifiers required')
            elif type(value) is not str:
                raise ValueError('Recorded source identifier must be a string')
        result.append(projected)
    return result


def receipt_effect(receipt):
    """A completed call is distinct from an accepted request and new evidence."""
    if receipt is None:
        return dict(schema_version='public-receipt-effect-1', kind='pending',
            outcome=None, cached=None, new_acquisitions=None, new_preparations=None,
            new_empirical_experiments=None, source_groups=[])
    if type(receipt) is not dict or not isinstance(receipt.get('outcome'), str):
        raise ValueError('Actual typed public outcome required')
    outcome = receipt['outcome']
    cached = receipt.get('cached')
    if cached is not None and type(cached) is not bool:
        raise ValueError('Observed cached flag must be a boolean')
    counts = {key: count(receipt[key], key) if key in receipt else None for key in (
        'new_acquisitions', 'new_preparations', 'new_empirical_experiments')}
    if cached is True and any(v not in (None, 0) for v in counts.values()):
        raise ValueError('Cached response cannot create new evidence or preparations')
    if outcome.startswith('refused_'):
        kind = 'refused'
        if any(v not in (None, 0) for v in counts.values()):
            raise ValueError('Refused operation cannot create evidence')
    elif outcome == 'accepted':
        all_known_zero = all(value == 0 for value in counts.values())
        kind = ('cached' if cached is True and all_known_zero else
                'cached_unknown_effect' if cached is True else
                'new_evidence' if any(v and v > 0 for v in counts.values()) else
                'accepted_no_new_evidence' if all_known_zero else 'accepted_unknown_effect')
    else:
        kind = 'other_observed_outcome'
    return dict(schema_version='public-receipt-effect-1', kind=kind, outcome=outcome,
        cached=cached, source_groups=lineage(receipt.get('observation')), **counts)


def cfps_state_view(public):
    """Whitelist the actor's recorded observation, never its requested command."""
    if type(public) is not dict or public.get('schema_version') != 'cfps-lysate-transfer-1':
        raise ValueError('Released CFPS public-state schema required')
    if not {'conditioning_context', 'target_contexts', 'acquired_target_observations',
            'conditioning_observations', 'evidence_units', 'budget', 'doi',
            'source_revision'}.issubset(public):
        raise ValueError('Complete released CFPS public-state fields required')
    conditioning, targets = public['conditioning_context'], public['target_contexts']
    if (not isinstance(conditioning, str) or type(targets) is not list or not targets
            or any(not isinstance(t, str) for t in targets)
            or len(set(targets)) != len(targets) or conditioning in targets):
        raise ValueError('Distinct recorded conditioning and target contexts required')
    acquired = public['acquired_target_observations']
    if type(acquired) is not dict or set(acquired) != set(targets):
        raise ValueError('Exact observed target membership required')
    rows = []
    def row(context, role, value):
        if type(value) is not dict or type(value.get('recipes')) is not dict:
            raise ValueError('Observed context controls and recipe mapping required')
        controls, recipes = value['controls'], value['recipes']
        if controls is not None and type(controls) is not dict:
            raise ValueError('Controls are a recorded mapping or not acquired')
        if controls is not None and not set(controls).issubset({'background', 'reference'}):
            raise ValueError('Unknown source control role')
        if controls is not None and any(type(group) is not dict or group.get('role') != role
                or type(group.get('source_sha256')) is not str or not group['source_sha256']
                for role, group in controls.items()):
            raise ValueError('Actual identified source control groups required')
        if any(type(r) is not str or not r.startswith('recipe-') or type(v) is not dict
                or v.get('recipe_id') != r for r, v in recipes.items()):
            raise ValueError('Recorded recipe identifiers required')
        present = [] if controls is None else [k for k in ('background', 'reference') if k in controls]
        state = 'not_acquired' if controls is None else 'available' if len(present) == 2 else 'partial'
        return dict(context=context, role=role, controls=state, control_roles=present,
            recipe_count=len(recipes), recipe_ids=sorted(recipes),
            source_groups=lineage(controls)+[g for r in recipes.values() for g in lineage(r)])
    rows.append(row(conditioning, 'conditioning', public['conditioning_observations']))
    rows.extend(row(target, 'acquired_target', acquired[target]) for target in targets)
    units = public['evidence_units']
    result_units = {}
    for name in ('fresh_simulated_preparations', 'new_empirical_experiments',
            'released_target_reported_reaction_well_values', 'released_target_source_groups',
            'released_target_rejected_source_values'):
        result_units[name] = count(units[name], name)
    replicates = units['independent_lysate_replicates']
    result_units['independent_lysate_replicates'] = None if replicates is None else count(replicates, 'independent_lysate_replicates')
    budget = public['budget']
    projected_budget = {k: count(budget[k], k) for k in ('limit', 'spent', 'remaining')}
    if projected_budget['spent']+projected_budget['remaining'] != projected_budget['limit'] or not isinstance(budget['unit'], str):
        raise ValueError('Consistent observed resource accounting required')
    projected_budget['unit'] = budget['unit']
    if type(public['doi']) is not str or type(public['source_revision']) is not str:
        raise ValueError('Public source DOI and revision must be strings')
    return dict(schema_version='cfps-public-evidence-state-1', contexts=rows,
        budget=projected_budget, evidence_units=result_units,
        doi=public['doi'], source_revision=public['source_revision'],
        provider='historical_source', measurement_units='fluorescence arbitrary units',
        advice=None, rankings=None)

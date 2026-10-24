"""Finite, blinded acquisition of historical CFPS expression observations.

This is recorded-data transfer evaluation. No fresh reaction, kinetic response,
protein function, independent lysate replicate or calibrated uncertainty is
generated. Actor projections never include unacquired target-source readings.
"""
from collections import Counter
from copy import deepcopy
import csv
import hashlib
import io
import json
import math
from pathlib import Path
from statistics import mean

from .biology_repeat_validation import FEATURES, composition_key, read_panel

REVISION = '52816965250802a9243183ee391da7c09f08f069'
DOI = '10.1038/s41467-020-15798-5'
SOURCES = {
    'AB': ('data_AB', '9f3044d7dd49f1be9d8e7e261dbe2b8a411c79fbcbc69ecd5af9684df1ddfa8f'),
    'PS': ('data_PS', 'b9dc38dc37f042bdb94349b2a5e45dbf65610e1b72e5c0423b57dca1539d8218'),
    'DH5': ('data_DH5_alpha', 'd5674fbe1fa70f70383a7ef164f5a7d72668d427a411676b3d682f56812b760e'),
}


def _digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False).encode()).hexdigest()


def _id(key):
    return 'recipe-' + _digest(list(key))[:24]


class TransferSources:
    """Evaluator-owned pinned data; do not give this object to an actor."""
    def __init__(self, source_root):
        root = Path(source_root)
        self.panels = {}
        self.provenance = {}
        self.exclusions = []
        roles = None
        for context, (folder, expected) in SOURCES.items():
            member = f'controls_analysis_plates/{folder}/raw_data/{context}_everything.csv'
            raw = (root / member).read_bytes()
            parsed = read_panel(raw, expected)
            originals = list(csv.DictReader(io.StringIO(raw.decode())))
            rows = [r for r in parsed if not r.get('exclusion')]
            if context == 'AB':
                roles = {}
                for role, wells in [('background', {'A6', 'A12', 'A18'}), ('reference', {'P3', 'P10', 'P17'})]:
                    matches = [r for r in rows if set(r['candidate_wells']) == wells]
                    if len(matches) != 1:
                        raise ValueError('Unique source control identities required')
                    roles[role] = tuple(matches[0]['composition'])
            counts = Counter(tuple(r['composition']) for r in rows)
            panel = {}
            for row in parsed:
                if row.get('exclusion'):
                    self.exclusions.append(dict(context=context, **deepcopy(row)))
                    continue
                key = tuple(row['composition'])
                if counts[key] != 1:
                    self.exclusions.append(dict(context=context, source_csv_line=row['line'], reason='multiple_source_groups_for_exact_recipe'))
                    continue
                if len(row['reported']) < 2:
                    self.exclusions.append(dict(context=context, source_csv_line=row['line'], reason='fewer_than_two_reported_reaction_wells'))
                    continue
                record = originals[row['line']-2]
                if composition_key(record) != key:
                    raise ValueError('Original recipe signature changed')
                role = next((name for name, signature in roles.items() if signature == key), 'formulation')
                ambiguous = row['ambiguous_well_mapping']
                panel[key] = dict(recipe_id=_id(key), role=role,
                    composition={name: record[name] for name in FEATURES}, source_csv_line=row['line'],
                    source_sha256=expected, source_member=member,
                    mapping_status='ambiguous_after_source_outlier_reordering' if ambiguous else 'source_column_mapping',
                    candidate_wells=list(row['candidate_wells']),
                    readings=[dict(well=None if ambiguous else well,
                                   fluorescence_au=None if value == -1 else value,
                                   quality='source_rejected' if value == -1 else 'reported')
                              for well, value in zip(row['candidate_wells'], row['raw_readings'])])
            for role, signature in roles.items():
                if signature not in panel or panel[signature]['role'] != role:
                    raise ValueError('Every context requires the exact matched control recipe')
            self.panels[context] = panel
            self.provenance[context] = dict(member=member, sha256=expected)
        shared = set.intersection(*(set(p) for p in self.panels.values()))
        self.recipes = {_id(k): k for k in sorted(shared) if k not in roles.values()}
        if len(self.recipes) != 111:
            raise ValueError('Pinned predeclared shared candidate set changed')
        self.roles = roles
        self.manifest_sha256 = _digest(dict(revision=REVISION, sources=self.provenance,
                                           candidate_ids=sorted(self.recipes), exclusions=self.exclusions))

    def row(self, context, recipe):
        return deepcopy(self.panels[context][self.recipes[recipe]])

    def controls(self, context):
        return {role: deepcopy(self.panels[context][key]) for role, key in self.roles.items()}


def reported_mean(row):
    values = [r['fluorescence_au'] for r in row['readings'] if r['quality'] == 'reported']
    if len(values) < 2 or any(type(v) not in (int, float) or not math.isfinite(v) or v < 0 for v in values):
        raise ValueError('At least two finite reported reaction-well values required')
    return mean(values)


def normalized(row, controls):
    background, reference = [reported_mean(controls[role]) for role in ('background', 'reference')]
    if reference <= background:
        raise ValueError('Reference must exceed matched background')
    return (reported_mean(row)-background)/(reference-background)


class LysateTransferCampaign:
    """Actor-facing actions project only acquired target data, never oracle scores.

    The host must restrict actor tools to observe/apply. Python private fields
    and a public historical dataset are not a filesystem/security sandbox.
    """
    def __init__(self, sources, *, acquisition_budget=8, conditioning='AB', targets=('PS', 'DH5')):
        if type(acquisition_budget) is not int or not 1 <= acquisition_budget <= 1000:
            raise ValueError('Explicit positive finite acquisition budget required')
        if conditioning not in SOURCES or len(targets) != 2 or len(set(targets)) != 2 or set(targets) != set(SOURCES)-{conditioning}:
            raise ValueError('Distinct conditioning and two target contexts required')
        self._sources = sources
        self.conditioning, self.targets = conditioning, tuple(targets)
        self.budget = acquisition_budget
        self.acquired = {c: dict(controls=None, recipes={}) for c in self.targets}
        self.events = []
        self.spent = 0
        self.final = None

    def observe(self):
        source = self._sources
        released = [row for a in self.acquired.values() for row in
                    ([*a['controls'].values()] if a['controls'] is not None else [])+list(a['recipes'].values())]
        return dict(schema_version='cfps-lysate-transfer-1', doi=DOI, source_revision=REVISION,
            objective='Recommend a shared recipe with high worst-context matched-reference-normalized expression in the two declared historical target contexts, or abstain.',
            conditioning_context=self.conditioning, target_contexts=list(self.targets),
            candidate_recipes=[dict(recipe_id=r, composition=source.row(self.conditioning, r)['composition']) for r in sorted(source.recipes)],
            conditioning_observations=dict(controls=source.controls(self.conditioning),
                recipes={r: source.row(self.conditioning, r) for r in sorted(source.recipes)}),
            acquired_target_observations=deepcopy(self.acquired),
            budget=dict(limit=self.budget, spent=self.spent, remaining=self.budget-self.spent,
                        unit='one new historical recipe group or matched-control pair in one target context'),
            evidence_units=dict(new_empirical_experiments=0, fresh_simulated_preparations=0,
                independent_lysate_replicates=None, source_contexts=len(SOURCES),
                released_target_source_groups=len(released),
                released_target_reported_reaction_well_values=sum(r['quality'] == 'reported' for row in released for r in row['readings']),
                released_target_rejected_source_values=sum(r['quality'] == 'source_rejected' for row in released for r in row['readings']),
                repeated_analysis_adds_observations=False, cached_source_acquisition_adds_observations=False),
            action_contract=dict(acquire_controls='context; one acquisition for the existing matched background/reference pair',
                acquire_recipe='context, recipe_id; one acquisition of existing reported reaction wells',
                analyze='deterministic acquired-data summary; zero acquisition cost',
                recommend='recipe_id; requires its acquired data and controls in both targets',
                abstain='nonempty reason; no recipe recommendation'),
            events=deepcopy(self.events), final=deepcopy(self.final),
            scope='Recorded-data transfer evaluation; source encoding strings retained without inferred concentration units. No new measurement, physical execution, protein function, calibrated uncertainty or biological discovery is established. Local-reference ratios are not absolute protein output comparisons between contexts.')

    def analyze(self):
        rows = []
        for recipe in sorted(self._sources.recipes):
            values = {c: normalized(a['recipes'][recipe], a['controls'])
                      for c, a in self.acquired.items() if a['controls'] is not None and recipe in a['recipes']}
            if values:
                rows.append(dict(recipe_id=recipe, acquired_context_values=values,
                    all_targets_observed=len(values) == len(self.targets),
                    worst_target_normalized_mean=min(values.values()) if len(values) == len(self.targets) else None))
        return dict(rows=rows, new_observations=0, new_preparations=0, calibrated_confidence=None,
                    independent_reaction_wells_are_independent_lysate_preparations=False)

    def apply(self, action):
        if self.final is not None:
            raise ValueError('No actions after finalization')
        if not isinstance(action, dict) or 'action' not in action:
            raise ValueError('Explicit action object required')
        name = action['action']
        fields = {'acquire_controls': {'action','context'}, 'acquire_recipe': {'action','context','recipe_id'},
                  'analyze': {'action'}, 'recommend': {'action','recipe_id'}, 'abstain': {'action','reason'}}
        if name not in fields or set(action) != fields[name]:
            raise ValueError('Complete exact action fields required')
        response = dict(outcome='accepted', new_acquisitions=0, new_empirical_experiments=0, new_preparations=0)
        if name.startswith('acquire_'):
            context = action['context']
            if context not in self.targets:
                raise ValueError('Only declared target contexts can be acquired')
            target = self.acquired[context]
            recipe = action.get('recipe_id')
            if name == 'acquire_recipe' and recipe not in self._sources.recipes:
                raise ValueError('Unknown or excluded recipe')
            cached = target['controls'] is not None if name == 'acquire_controls' else recipe in target['recipes']
            response['cached'] = cached
            if not cached:
                if self.spent >= self.budget:
                    response['outcome'] = 'refused_budget_exhausted'
                else:
                    if name == 'acquire_controls': target['controls'] = self._sources.controls(context)
                    else: target['recipes'][recipe] = self._sources.row(context, recipe)
                    self.spent += 1
                    response['new_acquisitions'] = 1
            if response['outcome'] == 'accepted':
                response['observation'] = deepcopy(target['controls'] if name == 'acquire_controls' else target['recipes'][recipe])
        elif name == 'analyze':
            response['analysis'] = self.analyze()
        elif name == 'recommend':
            recipe = action['recipe_id']
            if recipe not in self._sources.recipes:
                raise ValueError('Unknown or excluded recipe')
            values = {c: normalized(a['recipes'][recipe], a['controls']) for c, a in self.acquired.items()
                      if a['controls'] is not None and recipe in a['recipes']}
            if len(values) != len(self.targets):
                response['outcome'] = 'refused_unacquired_evidence'
            else:
                self.final = dict(kind='recommendation', recipe_id=recipe, target_normalized_means=values,
                                  worst_target_normalized_mean=min(values.values()),
                                  empirical_recommendation_qualified=False, calibrated_uncertainty_qualified=False)
                response['final'] = deepcopy(self.final)
        else:
            if not isinstance(action['reason'], str) or not action['reason'].strip() or len(action['reason']) > 2000:
                raise ValueError('Bounded explicit abstention reason required')
            self.final = dict(kind='abstention', reason=action['reason'])
            response['final'] = deepcopy(self.final)
        self.events.append(dict(index=len(self.events), action=deepcopy(action), response=deepcopy(response)))
        return response

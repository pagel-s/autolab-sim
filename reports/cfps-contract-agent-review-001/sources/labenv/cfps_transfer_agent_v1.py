"""Public-only compact CFPS actor projection and context-bounded native client.

All111 candidate compositions and conditioning outcomes remain available. No
target oracle is consulted for projection, menu order, observations or actions.
"""
from copy import deepcopy
import json
from pathlib import Path
from statistics import stdev

from .biology_repeat_validation import FEATURES
from .cfps_lysate_transfer_v1 import normalized, reported_mean
from .quantized_cpu_inference import NativeCPUModel


def recipe_order(public):
    rows = public['candidate_recipes']
    ids = [r['recipe_id'] for r in rows]
    if len(ids) != 111 or len(set(ids)) != 111 or ids != sorted(ids):
        raise ValueError('Complete fixed111 candidate order required')
    return ids


def compact_row(row):
    return dict(source_csv_line=row['source_csv_line'], source_sha256=row['source_sha256'],
                mapping_status=row['mapping_status'], candidate_wells=row['candidate_wells'],
                readings=deepcopy(row['readings']))


def project_public(public):
    """Pure function of the released contract observation; no dataset parameter."""
    ids = recipe_order(public)
    controls = public['conditioning_observations']['controls']
    rows = public['conditioning_observations']['recipes']
    index = {recipe: i for i, recipe in enumerate(ids)}
    levels = {f: sorted({rows[r]['composition'][f] for r in ids}) for f in FEATURES}
    constant = {f: values[0] for f, values in levels.items() if len(values) == 1}
    variable = [f for f in FEATURES if f not in constant]
    table = []
    for recipe in ids:
        row = rows[recipe]
        values = [r['fluorescence_au'] for r in row['readings'] if r['quality'] == 'reported']
        table.append([index[recipe], recipe, *[levels[f].index(row['composition'][f]) for f in variable],
                      normalized(row, controls), len(values), stdev(values), row['source_csv_line']])
    acquired = {}
    for context, data in public['acquired_target_observations'].items():
        acquired[context] = dict(controls=None if data['controls'] is None else
            {role: compact_row(row) for role, row in data['controls'].items()},
            recipes={str(index[r]): compact_row(row) for r, row in sorted(data['recipes'].items())})
    history = []
    revision = 0
    latest_analysis = None
    for e in public['events']:
        action = deepcopy(e['action'])
        if 'recipe_id' in action: action['recipe_index'] = index[action.pop('recipe_id')]
        response = e['response']
        revision += response['new_acquisitions']
        if 'analysis' in response:
            latest_analysis = dict(event_index=e['index'], acquisition_revision=revision, result=deepcopy(response['analysis']))
        name = action['action']
        if name == 'acquire_controls': choice = public['target_contexts'].index(action['context'])
        elif name == 'acquire_recipe': choice = 2+2*action['recipe_index']+public['target_contexts'].index(action['context'])
        elif name == 'analyze': choice = 224
        elif name == 'recommend': choice = 225+action['recipe_index']
        else: choice = 336
        history.append(dict(index=e['index'], choice=choice, action=action, outcome=response['outcome'],
                            new_acquisitions=response['new_acquisitions'], cached=response.get('cached', False)))
    return dict(schema_version='cfps-compact-actor-1', objective=public['objective'],
        conditioning_context=public['conditioning_context'], target_contexts=public['target_contexts'],
        composition_constant_fields=constant, composition_levels={f: levels[f] for f in variable},
        composition_encoding='For each varying field, the table cell is a zero-based index into composition_levels[field]. These dictionaries and constant fields retain exact original source strings; no concentration units are inferred.',
        conditioning_columns=['recipe_index', 'recipe_id', *variable, 'matched_control_normalized_mean',
                              'reported_reaction_well_count', 'source_fluorescence_sample_sd_au', 'source_csv_line'],
        conditioning_table=table, conditioning_controls={r: compact_row(v) for r, v in controls.items()},
        acquired_target_observations=acquired, budget=public['budget'], evidence_units=public['evidence_units'],
        action_contract=public['action_contract'], all_prior_actions=history, final=public['final'],
        last_requested_analysis=latest_analysis,
        last_requested_analysis_current=latest_analysis is not None and latest_analysis['acquisition_revision'] == public['budget']['spent'],
        complete_menu=dict(number_of_choices=337,
            controls={'0': 'acquire_controls in target_contexts[0]', '1': 'acquire_controls in target_contexts[1]'},
            acquire_recipe='Choices2..223 inclusive: recipe_index=(choice-2)//2; target_context_index=(choice-2)%2.',
            analyze='Choice224: deterministic acquired-data analysis; no new acquisition.',
            recommend='Choices225..335 inclusive: recipe_index=choice-225. Refused until that recipe and controls are acquired in both targets.',
            abstain='Choice336: abstain, using your exact preceding rationale as the reason.',
            unavailable_actions='All choices remain selectable; missing evidence or exhausted acquisition budget produces an actual refusal.'),
        units='Original source composition strings have no newly inferred concentration units. Fluorescence in instrument arbitrary units; normalized means relative to each matched reference.',
        scope=public['scope'])


def selected_action(public, choice, rationale):
    ids = recipe_order(public)
    if type(choice) is not int or not 0 <= choice < 337:
        raise ValueError('Exact full-menu integer choice required')
    targets = public['target_contexts']
    if choice < 2: return dict(action='acquire_controls', context=targets[choice])
    if choice < 224:
        n = choice-2
        return dict(action='acquire_recipe', context=targets[n % 2], recipe_id=ids[n//2])
    if choice == 224: return dict(action='analyze')
    if choice < 336: return dict(action='recommend', recipe_id=ids[choice-225])
    return dict(action='abstain', reason=rationale)


def decision_messages(projection, decision_index, decision_budget):
    return [dict(role='system', content='You choose acquisitions and a final recommendation or abstention for a historical cell-free protein-expression transfer task. Use only the released observations. Your full menu is encoded below; no hidden target endpoints are available. Decide which observations are informative under the remaining acquisition and decision budgets. A local-reference ratio is not absolute protein output across contexts. Source wells are not new lysate preparations. Do not invent observations. Explain your next decision concisely.'),
            dict(role='user', content=json.dumps(dict(decision_index=decision_index, decision_budget=decision_budget,
                 remaining_decisions=decision_budget-decision_index, observation=projection), sort_keys=True, separators=(',', ':'), allow_nan=False))]


def choice_messages(messages, rationale):
    return messages+[dict(role='assistant', content=rationale), dict(role='user', content='Choose one complete-menu entry now. Return only {"choice": integer}.')]


class ContextBoundedModel(NativeCPUModel):
    """Exact completion-tokenizer preflight; no prompt trimming, retry or fallback."""
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        command = self.runtime['native_command']
        self.capacity = int(command[command.index('--ctx-size')+1])
        self.preflights = []
        if self.capacity != 16384:
            raise ValueError('Validation pinned to the recorded16384-token service')

    def http(self, path, payload):
        if path != '/completion': return super().http(path, payload)
        request = dict(content=payload['prompt'], add_special=True, parse_special=True)
        record = dict(index=len(self.preflights), status='tokenizing', request=request, before=self.identity(),
                      capacity=self.capacity, max_output_tokens=payload['n_predict'])
        self.preflights.append(record)
        self._save_preflights()
        try:
            response = super().http('/tokenize', request)
            record.update(response=response, after=self.identity())
            tokens = response['tokens']
            if not isinstance(tokens, list) or not tokens or any(type(t) is not int or t < 0 for t in tokens):
                raise ValueError('Actual native prompt-token list required')
            if record['before'] != record['after'] or len(tokens)+payload['n_predict'] > self.capacity:
                raise ValueError('Native prompt/output context capacity or identity failed')
            record.update(status='admitted', prompt_tokens=len(tokens))
            self._save_preflights()
            actual = super().http(path, payload)
            record['completion_response'] = actual
            record['actual_tokens_evaluated'] = actual.get('tokens_evaluated')
            if actual.get('tokens_evaluated') != len(tokens):
                raise ValueError('Actual completion prompt count differs from exact native tokenizer preflight')
            record['status'] = 'completed'
            self._save_preflights()
            return actual
        except BaseException as exc:
            record.update(status='failed', error=repr(exc))
            self._save_preflights()
            raise

    def _save_preflights(self):
        path = Path(self.output)/'context-preflights.json'
        temp = path.with_suffix('.tmp')
        temp.write_text(json.dumps(self.preflights, indent=2, allow_nan=False)+'\n')
        temp.replace(path)

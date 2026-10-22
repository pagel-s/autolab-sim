"""LLM experiment selection from public geometry, measurements and GP estimates.

The laboratory's bounded reference skills perform handling and analysis. The
model chooses the next unconsumed specimen; grammar assistance supplies no
scientific recommendation, result, retry or fallback.
"""
from copy import deepcopy
import json
from pathlib import Path
import time

from .materials_acquisition import propose
from .model_choice import parse_model_choice


class MaterialsScientist:
    def __init__(self, model, revision, output):
        if not revision:
            raise ValueError('Explicit model revision label required')
        self.model, self.revision, self.output = model, revision, Path(output)
        self.trace = []

    def save(self):
        calls = [call for row in self.trace for call in row['calls']]
        costs = dict(calls=len(calls), wall_seconds=sum(c.get('seconds', 0.) for c in calls))
        for key in ('input_tokens', 'output_tokens'):
            values = [c.get('inference', {}).get(key) for c in calls]
            costs[key] = sum(values) if all(type(v) is int for v in values) else None
        report = dict(model_revision=self.revision, decisions=self.trace, costs=costs,
            scope=__doc__, prediction_scope='Fixed GP estimates are not calibrated confidence bounds.')
        temp = self.output.with_suffix('.tmp')
        temp.write_text(json.dumps(report, indent=2) + '\n')
        temp.replace(self.output)

    def select(self, candidates, released_scores, remaining,*,pending_candidates=()):
        if type(remaining) is not int or remaining <= 0:
            raise ValueError('Positive remaining experimental budget required')
        # Reconstruct exact public fields; accidental upstream private fields
        # never reach the model or acquisition tool.
        public = [dict(id=c['id'], geometry={k: c['geometry'][k] for k in ('n', 'theta', 'r', 't')},
                       tested=c['tested']) for c in candidates]
        pending=list(pending_candidates)
        if len(set(pending))!=len(pending) or set(pending)-{c['id'] for c in public if not c['tested']} or set(pending)&set(released_scores):raise ValueError('Pending specimens must be distinct, available and unmeasured')
        reference = propose(public, released_scores)
        choices = sorted(c['id'] for c in public if not c['tested'] and c['id'] not in released_scores and c['id'] not in pending)
        if not choices:raise ValueError('No unreserved candidates remain')
        # Rotate numbering without looking at outcomes or reference recommendation.
        offset = len(self.trace) % len(choices)
        choices = choices[offset:] + choices[:offset]
        context = dict(goal='Recommend the tested structure with maximum measured absorbed energy per mass (J/kg).',
            remaining_experiment_budget=remaining, public_geometry_units=dict(n='dimensionless', theta='degrees', r='mm', t='mm'),
            candidates=public, completed_retrieved_scores_J_per_kg=dict(released_scores),
            predictions=reference['predictions'], prediction_method=reference['method'],
            model_scope='A fixed RBF GP models standardized log1p(J/kg) from public geometry and completed measurements. Its posterior is not empirically calibrated. No prediction is provided before two observations.',
            resource_scope='Each selected specimen consumes one test. Tested specimens are consumed. The operator executes physical handling, weighing, published-curve retrieval and analysis. Your role is choosing experiments, not robot control.',
            source_scope='Finite published experimental library, not new experiments or a constitutive simulation. Unseen outcomes and the true optimum are unavailable.',
            previous_decisions=[dict(candidate=r.get('candidate'),rationale=r.get('rationale')) for r in self.trace],
            choices=dict(enumerate(choices)))
        if pending:
            context['pending_selected_candidates']=pending
            context['batch_scope']='These selected specimens await physical execution. They have no released result and supply no GP observation. Choose another available specimen for the same batch.'
        messages = [dict(role='system', content='You are a materials scientist choosing budgeted experiments. Balance promising predictions and useful exploration. Use only the supplied public evidence.'),
                    dict(role='user', content=json.dumps(context))]
        row = dict(public_context=deepcopy(context), calls=[], status='requesting')
        self.trace.append(row)
        self.save()

        def infer(prompt, **settings):
            call = dict(messages=deepcopy(prompt), settings=settings, status='requesting')
            row['calls'].append(call)
            self.save()
            start = time.monotonic()
            try:
                response = self.model.infer(prompt, **settings)
                call.update(status='completed', inference=response)
                return response
            except BaseException as exc:
                call.update(status='failed', error=repr(exc))
                raise
            finally:
                call['seconds'] = time.monotonic() - start
                self.save()

        try:
            explanation = infer(messages + [dict(role='user', content='In at most two sentences, explain the next experiment you choose and its budget/exploration tradeoff. This is a public decision explanation.')], max_tokens=192)
            row['rationale'] = explanation['text']
            messages += [dict(role='assistant', content=explanation['text']),
                         dict(role='user', content='Select your next experiment from the numbered choices. Return only {"choice": <integer>}. No candidate will be substituted for your selection.')]
            response = infer(messages, max_tokens=64, allowed_outputs=[json.dumps(dict(choice=i)) for i in range(len(choices))])
            selected = parse_model_choice(response['text'], range(len(choices)))
            if set(selected) != {'choice'}:
                raise ValueError('A specimen choice may contain only choice')
            candidate = choices[selected['choice']]
            row.update(candidate=candidate, status='selected')
            self.save()
            return dict(candidate=candidate, method='actual LLM selection with public GP estimates',
                observations_used=len(released_scores), predictions=reference['predictions'], rationale=row['rationale'])
        except BaseException as exc:
            row.update(status='failed', error=repr(exc))
            self.save()
            raise

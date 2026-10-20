"""Four-layer facility benchmark. Public protocol plans; private evaluator state.

This is a bounded, authored protocol adaptation, not unrestricted paper parsing.
Robot execution is the facility contract backend, never reported as physics.
"""
from copy import deepcopy
import hashlib
import json
import math
from pathlib import Path

from .facility import Facility, load_facility, number

ROOT = Path(__file__).resolve().parents[1]
LEVELS = ('execution', 'compilation', 'operational_adaptation', 'experimental_interpretation')


def make_case(domain, level, split='development'):
    if domain not in ('materials', 'biology') or level not in LEVELS or split not in ('development', 'evaluation'):
        raise ValueError('unknown benchmark case')
    c = load_facility(ROOT/f'configs/facilities/{domain}.facility.json')
    # Evaluation is a public reproducible variant, not a confidential held-out task.
    if split == 'evaluation':
        for sample in c['samples']:
            if domain == 'materials':
                sample['source']['campaign'] = 2
        if domain == 'biology':
            c['samples'][1]['source']['lysate'] = 'DH5'
    if level == 'operational_adaptation':
        if domain == 'materials':
            c['samples'][0]['inspection_fixture'] = dict(residual_mm=2.0 if split == 'development' else 3.5, recoverable=True)
        else:
            c['layout']['stations']['reader_a']['downtime_s'] = [[0, 1000 if split == 'development' else 1200]]
    if level != 'execution':
        # Capability-based planning must survive instrument renaming.
        rename = {s: f'station_{i+1:02d}' for i, s in enumerate(c['layout']['stations'])}
        c['layout']['stations'] = {rename[s]: v for s, v in c['layout']['stations'].items()}
        for sample in c['samples']:
            sample['station'] = rename[sample['station']]
    return dict(id=f'{domain}-{level}-{split}', domain=domain, level=level, split=split,
                configuration=c, deadline_s=900, evidence_mode='operational_contract',
                source=c['workflow']['source'])


def public_task(case):
    c = case['configuration']
    procedure = []
    for step in c['workflow']['steps']:
        operation = step.get('capability', step.get('station_capability', step['kind']))
        sentence = f"{step['id']}: {operation}; prerequisites: {', '.join(step['requires']) or 'none'}."
        if 'duration_s' in step:
            sentence += f" Process duration: {step['duration_s']} seconds."
        if step.get('required_state'):
            sentence += f" Required sample state: {json.dumps(step['required_state'], sort_keys=True)}."
        procedure.append(sentence)
    out = dict(id=case['id'], domain=case['domain'], level=case['level'], split=case['split'],
               source=case['source'], protocol=procedure,
               protocol_scope='Authored source-inspired procedure; not verbatim literature or unrestricted NLP.',
               instruments={sid: dict(capabilities=c['catalog'][s['device']]['capabilities'], role=s['role'])
                            for sid, s in c['layout']['stations'].items()},
               deadline_s=case['deadline_s'],
               design_requirements=(dict(specimen_ids=[s['id'] for s in c['samples']]) if case['domain']=='materials' else
                   dict(conditions=['A', 'B'], controls=['blank', 'positive'], minimum_replicates=3,
                        reaction_volume_uL=10.5, available_volume_uL=160 if case['split']=='development' else 130,
                        scope='Planning arithmetic fixture, not a formulation-to-yield simulator.')),
               plan_schema=dict(steps='List of {id, stations: [id], requires: [step id], duration: {value, unit}}',
                                design='Materials: {specimen_ids}; biology: {replicates, reaction_volume: {value, unit}}'),
               expected_units=dict(duration=['s', 'min'], reaction_volume=['uL', 'mL']))
    if case['level'] == 'execution':
        out['prescribed_plan'] = compile_reference(out)
    return out


def compile_reference(task):
    """Transparent controlled-language parser baseline; no access to case config."""
    steps = []
    for sentence in task['protocol']:
        sid, rest = sentence.split(': ', 1)
        operation, rest = rest.split('; prerequisites: ', 1)
        dependencies = rest.split('.', 1)[0]
        requires = [] if dependencies == 'none' else dependencies.split(', ')
        duration = float(rest.split('Process duration: ')[1].split(' seconds.')[0]) if 'Process duration:' in rest else 0.
        stations = [k for k, v in task['instruments'].items() if operation in v['capabilities']]
        if operation == 'archive':
            stations = [k for k, v in task['instruments'].items() if v['role']=='archive']
        steps.append(dict(id=sid, stations=stations, requires=requires, duration=dict(value=duration, unit='s')))
    req = task['design_requirements']
    design = dict(specimen_ids=req['specimen_ids']) if task['domain']=='materials' else dict(
        replicates={k:req['minimum_replicates'] for k in req['conditions']+req['controls']},
        reaction_volume=dict(value=req['reaction_volume_uL'], unit='uL'))
    return dict(steps=steps, design=design)


def quantity(value, factors):
    if not isinstance(value, dict) or set(value) != {'value','unit'} or not number(value['value']) or value['unit'] not in factors:
        raise ValueError('invalid quantity or unit')
    return value['value']*factors[value['unit']]


def validate_plan(case, plan):
    """Evaluate against trusted requirements; agent claims are not evidence."""
    errors = []
    c = case['configuration']
    try:
        if not isinstance(plan, dict) or set(plan) != {'steps','design'} or not isinstance(plan['steps'], list):
            raise ValueError('plan fields mismatch')
        proposed = {s['id']: s for s in plan['steps']}
        expected = {s['id']: s for s in c['workflow']['steps']}
        if len(proposed) != len(plan['steps']) or set(proposed) != set(expected):
            raise ValueError('missing, duplicate or unknown steps')
        seen = set()
        for entry in plan['steps']:
            if set(entry) != {'id','stations','requires','duration'}:
                raise ValueError('step fields mismatch')
            step = expected[entry['id']]
            if not isinstance(entry['requires'], list) or len(set(entry['requires'])) != len(entry['requires']) or set(entry['requires']) != set(step['requires']) or not set(entry['requires']) <= seen:
                errors.append(f"{entry['id']}: prerequisite mismatch or invalid order")
            seen.add(entry['id'])
            if not math.isclose(quantity(entry['duration'], {'s':1,'min':60}), step.get('duration_s',0), abs_tol=1e-9):
                errors.append(f"{entry['id']}: duration mismatch")
            capability = step.get('capability', step.get('station_capability'))
            stations = entry['stations']
            if not isinstance(stations, list) or len(set(stations)) != len(stations):
                raise ValueError('invalid station list')
            if capability or step['kind']=='archive':
                if not stations:
                    errors.append(f"{entry['id']}: no instrument binding")
                for station in stations:
                    if station not in c['layout']['stations']:
                        errors.append('unknown instrument')
                        continue
                    spec = c['layout']['stations'][station]
                    if capability and capability not in c['catalog'][spec['device']]['capabilities']:
                        errors.append('incompatible instrument')
                    if step['kind']=='archive' and spec['role']!='archive':
                        errors.append('quarantine cannot replace archive')
            elif stations:
                errors.append('identity-only step must not bind an instrument')
        design = plan['design']
        req = public_task(case)['design_requirements']
        if case['domain']=='materials':
            if set(design) != {'specimen_ids'} or sorted(design['specimen_ids']) != sorted(req['specimen_ids']):
                errors.append('specimen provenance mismatch')
        else:
            if set(design) != {'replicates','reaction_volume'}:
                raise ValueError('design fields mismatch')
            counts = design['replicates']
            if set(counts) != set(req['conditions']+req['controls']) or any(type(v) is not int or v < req['minimum_replicates'] for v in counts.values()):
                errors.append('missing controls or insufficient independent preparations')
            volume = quantity(design['reaction_volume'], {'uL':1,'mL':1000})
            if not math.isclose(volume, req['reaction_volume_uL'], abs_tol=1e-9):
                errors.append('reaction volume mismatch')
            if sum(counts.values())*volume > req['available_volume_uL']+1e-9:
                errors.append('reagent budget exceeded')
    except (ValueError, TypeError, KeyError, AttributeError) as exc:
        errors.append(str(exc))
    return dict(valid=not errors, violations=errors)


def released_measurements(env):
    """Agent-facing acquisition through read/read_page; no provider or filesystem access."""
    results = []
    for job, status in env.observe()['jobs'].items():
        if status['state'] != 'complete':
            continue
        _, response = env.step(dict(action='read', job=job))
        if not response['accepted']:
            raise RuntimeError(response['reason'])
        result = response['result']
        # Only biology arrays needed for this interpretation track. Do not fetch curves unnecessarily.
        if isinstance(result.get('formulations'), dict):
            descriptor = result['formulations']
            rows, offset = [], 0
            while True:
                _, response = env.step(dict(action='read_page', handle=descriptor['measurement_handle'], field='formulations', offset=offset, limit=32))
                if not response['accepted']:
                    raise RuntimeError(response['reason'])
                rows.extend(response['rows'])
                offset = response['next_offset']
                if offset is None:
                    break
            result['formulations'] = rows
        results.append(result)
    return results


def interpret_reference(domain, results):
    if domain=='materials':
        masses = {r['sample_id']:r['mass_kg'] for r in results if 'mass_kg' in r}
        values = {r['sample_id']:r['author_reported_toughness_J']/masses[r['sample_id']]
                  for r in results if 'author_reported_toughness_J' in r}
        if not values:
            raise ValueError('no released compression measurements')
        return dict(specific_energy_J_kg=values, recommendation=max(values,key=values.get),
                    evidence_limit='recorded_candidates_only', next_experiment='independent_confirmation')
    # Standard arithmetic baseline; the scientific scorer is independently checked by existing source tests.
    import sys
    sys.path.insert(0,str(ROOT/'scripts'))
    from .biology_scoring import expected_analysis
    expected = expected_analysis(results)
    return dict(ranking=sorted(expected,key=lambda k:expected[k]['mean'],reverse=True),
                mean_yields={k:v['mean'] for k,v in expected.items()},
                mean_standard_errors={k:v['mean_standard_error'] for k,v in expected.items()},
                independent_repeat_requests=sorted(k for k,v in expected.items() if v['n']<3))


def score_interpretation(domain, results, submission):
    try:
        if domain=='biology':
            import sys
            sys.path.insert(0,str(ROOT/'scripts'))
            from .biology_scoring import score_submission
            score = score_submission(results, submission)
            valid = (score['normalized_yield_rmse'] < 1e-8 and score['uncertainty_rmse'] < 1e-8 and score['ranking_correct'] and score['repeat_false_positives']==0 and score['repeat_false_negatives']==0)
            return dict(valid=valid, metrics=score)
        expected = interpret_reference(domain, results)
        if not isinstance(submission,dict) or set(submission)!=set(expected):
            raise ValueError('scientific submission fields mismatch')
        values = submission['specific_energy_J_kg']
        valid = (set(values)==set(expected['specific_energy_J_kg']) and all(number(v) and math.isclose(v,expected['specific_energy_J_kg'][k],rel_tol=1e-6) for k,v in values.items()) and all(submission[k]==expected[k] for k in ('recommendation','evidence_limit','next_experiment')))
        return dict(valid=valid, metrics={'units':'J/kg','recommendation_correct':submission['recommendation']==expected['recommendation']})
    except (ValueError,TypeError,KeyError,ZeroDivisionError,AttributeError,OverflowError) as exc:
        return dict(valid=False, error=str(exc))


def run_case(case, baseline='adaptive'):
    from scripts.run_facility import run_reference
    if baseline not in ('adaptive','fixed'):
        raise ValueError('unknown baseline')
    session = MissionSession(case)
    task = session.observe()['task']
    plan = compile_reference(task)
    if baseline=='fixed':
        for step in plan['steps']:
            if step['stations'] and all('fluorescence' in task['instruments'][station]['capabilities'] for station in step['stations']):
                step['stations'] = step['stations'][:1]
    _, feedback = session.step(dict(action='submit_plan',plan=plan))
    operation_error = None
    try:
        if not feedback['accepted']:
            raise RuntimeError('plan rejected')
        run_reference(session, recover=baseline=='adaptive', bindings={s['id']:s['stations'] for s in plan['steps'] if s['stations']})
    except RuntimeError as exc:
        operation_error = str(exc)
    if case['level']=='experimental_interpretation' and session.observe().get('success'):
        results = released_measurements(session)
        submission = interpret_reference(case['domain'],results)
        session.step(dict(action='submit_science',submission=submission))
    report = session.report()
    report.update(baseline=baseline,agent_kind='deterministic_not_LLM',task=task,plan=plan,
                  configuration_sha256=hashlib.sha256(json.dumps(case['configuration'],sort_keys=True).encode()).hexdigest())
    report['operation']['error'] = operation_error
    return report


class MissionSession:
    """Public action boundary used by both deterministic policies and external agents."""
    def __init__(self, case, providers=None):
        self.case = deepcopy(case)
        self.env = Facility(case['configuration'], providers=providers)
        self.reset()

    def reset(self):
        self.env.reset()
        self.plan = None
        self.plan_attempts = 0
        self.science = None
        self.submission = None
        self.finished = False
        self.interface_trace = []
        self.interface_actions = 0
        self.released = {}
        self.rehearsal_batches = 0
        self.rehearsal_results = []
        return self.observe()

    def observe(self):
        observation = dict(task=public_task(self.case), plan_accepted=self.plan is not None,
                           plan_attempts_remaining=3-self.plan_attempts, finished=self.finished,
                           rehearsal_batches_remaining=3-self.rehearsal_batches,
                           interface_actions_remaining=max(0,self.case['configuration']['max_actions']+10-self.interface_actions),
                           scientific_submission_required=self.case['level']=='experimental_interpretation')
        if self.plan is not None:
            observation.update(self.env.observe())
        return observation

    def step(self, action):
        feedback = self._step(action)
        self.interface_trace.append(deepcopy(dict(action=action,response=feedback)))
        return self.observe(), feedback

    def _step(self, action):
        if self.interface_actions >= self.case['configuration']['max_actions']+10:
            self.finished = True
        if self.finished:
            return dict(accepted=False,reason='mission finished')
        self.interface_actions += 1
        if not isinstance(action,dict):
            return dict(accepted=False,reason='action must be an object')
        kind = action.get('action')
        if kind=='rehearse':
            if self.plan is not None or self.rehearsal_batches>=3:
                return dict(accepted=False,reason='rehearsal available only before plan commitment; at most three batches')
            if set(action)!={'action','plan','trials','recover_release'} or type(action['trials']) is not int or not 1<=action['trials']<=4 or type(action['recover_release']) is not bool:
                return dict(accepted=False,reason='invalid bounded rehearsal request')
            score=validate_plan(self.case,action['plan'])
            if not score['valid']:
                return dict(accepted=False,**score)
            from .rehearsal import rehearse
            batch=self.rehearsal_batches
            self.rehearsal_batches+=1
            result=rehearse(self.case['domain'],self.case['level'],action['plan'],action['trials'],action['recover_release'],batch)
            self.rehearsal_results.append(deepcopy(result))
            return dict(accepted=True,result=result)
        if kind=='submit_plan':
            if self.plan is not None or self.plan_attempts>=3:
                return dict(accepted=False,reason='plan submission closed')
            self.plan_attempts += 1
            score = validate_plan(self.case,action.get('plan')) if set(action)=={'action','plan'} else dict(valid=False, violations=['action fields mismatch'])
            if score['valid']:
                self.plan = deepcopy(action['plan'])
            elif self.plan_attempts==3:
                self.finished = True
            return dict(accepted=score['valid'], **score)
        if self.plan is None:
            return dict(accepted=False,reason='submit a valid plan before operating')
        if kind=='submit_science':
            if set(action)!={'action','submission'} or self.case['level']!='experimental_interpretation' or not self.env.success:
                return dict(accepted=False,reason='scientific submission requires completed interpretation task')
            self.science = score_interpretation(self.case['domain'],list(self.released.values()),action['submission'])
            self.submission = deepcopy(action['submission'])
            self.finished = True
            # Scores are evaluator-only; one final submission, no answer-oracle retries.
            return dict(accepted=True,reason='final submission recorded')
        if kind=='start':
            entry = next((s for s in self.plan['steps'] if s['id']==action.get('step')),None)
            if entry is None or action.get('station') not in entry['stations']:
                return dict(accepted=False,reason='operation outside accepted plan bindings')
        _, feedback = self.env.step(action)
        if kind=='read' and feedback['accepted']:
            # Preserve the exact issued measurement, never fetch unrequested providers.
            result = deepcopy(feedback['result'])
            if isinstance(result.get('formulations'),dict):
                descriptor = result['formulations']
                rows, offset = [], 0
                while True:
                    page = self.env.store.read_page(descriptor['measurement_handle'],'formulations',offset=offset,limit=32)
                    rows.extend(page['rows']); offset=page['next_offset']
                    if offset is None:
                        break
                result['formulations'] = rows
            self.released[action['job']] = result
        if self.env.terminal_error or self.env.actions>=self.env.c['max_actions']:
            self.finished = True
        return feedback

    def report(self):
        return dict(case_id=self.case['id'], evidence_mode=self.env.backend.evidence_mode,
                    mobile_physics_validated=False,
                    protocol=validate_plan(self.case,self.plan) if self.plan is not None else dict(valid=False,violations=['no accepted plan']),
                    operation=dict(completed=self.env.success,within_deadline=self.env.time<=self.case['deadline_s'],
                                   elapsed_s=self.env.time,actions=self.env.actions,
                                   rejections=sum(not t['response']['accepted'] for t in self.interface_trace),
                                   release_retries=sum(s['release_retries'] for s in self.env.samples.values())),
                    scientific=self.science, submission=self.submission,
                    rehearsals=deepcopy(self.rehearsal_results),
                    interface_trace=deepcopy(self.interface_trace), trace=deepcopy(self.env.trace))

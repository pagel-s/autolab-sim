"""Exact typed-command replay audit, separate from scientist/model-wire success."""
import hashlib
import importlib
import json
import math
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
FROZEN = ROOT / 'reports/synthetic-xrd-benchmark-candidate-001'


class StrictReplayError(ValueError):
    pass


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False).encode()


def digest(value):
    return hashlib.sha256(canonical(value)).hexdigest()


def decode_json(raw):
    """Wire admission rejects duplicate names/nonfinite constants before projection."""
    def pairs(items):
        result = {}
        for key, value in items:
            if key in result:
                raise StrictReplayError('Duplicate JSON member: ' + key)
            result[key] = value
        return result
    def constant(value):
        raise StrictReplayError('Nonfinite JSON constant: ' + value)
    def floating(value):
        parsed = float(value)
        if not math.isfinite(parsed):
            raise StrictReplayError('Nonfinite JSON floating-point overflow: ' + value)
        return parsed
    # Keep the standard parse_int path and its interpreter digit limit intact.
    return json.loads(raw, object_pairs_hook=pairs, parse_constant=constant, parse_float=floating)


def verify_frozen_sources():
    plan = decode_json((HERE / 'plan.json').read_bytes())
    for name, expected in plan['frozen_input_sha256'].items():
        if hashlib.sha256((ROOT / name).read_bytes()).hexdigest() != expected:
            raise StrictReplayError('Frozen source/input bytes changed: ' + name)
    return plan


def frozen_modules():
    """Import only exact admitted001 module identities, never replacement mocks."""
    plan = verify_frozen_sources()
    if (sys.prefix != str(ROOT / '.cache/diffraction-physics-001/venv')
            or hashlib.sha256(Path(sys.executable).read_bytes()).hexdigest() != plan['runtime_sha256']):
        raise StrictReplayError('Exact admitted isolated CPU interpreter/prefix required')
    sys.path.insert(0, str(FROZEN))
    modules = {}
    try:
        for name in ('acquired_analysis', 'environment', 'evaluator'):
            module = importlib.import_module(name)
            source = FROZEN / (name + '.py')
            if (Path(module.__file__).resolve() != source
                    or hashlib.sha256(source.read_bytes()).hexdigest()
                    != plan['frozen_input_sha256'][str(source.relative_to(ROOT))]):
                raise StrictReplayError('Imported module identity differs: ' + name)
            modules[name] = module
    finally:
        sys.path.pop(0)
    return modules


def audit_trajectory(private_record, trace, expected_numeric_score=None, *, model=None):
    """Recompute saved receipts EXACTLY; replay draws/fits are audit work only.

    Numeric scorer remains independent and can fail science despite intact
    execution. This does not authenticate model messages, explanation or host
    lifecycle; eventual real-model wire qualification is an additional domain.
    """
    modules = frozen_modules()
    before = canonical(dict(private=private_record, trace=trace, score=expected_numeric_score))
    if (type(private_record) is not dict or type(trace) is not list
            or private_record.get('evaluator_only') is not True
            or private_record.get('never_agent_input') is not True
            or private_record.get('public_trace_sha256') != digest(trace)):
        raise StrictReplayError('Exact evaluator-only private-case/public-trace binding required')
    env = modules['environment'].SyntheticXRDEpisode(
        private_record['config'], modules['environment'].EpisodeTruth(**private_record['truth']), model=model)
    compared = []
    for index, entry in enumerate(trace):
        if type(entry) is not dict or set(entry) != {'command', 'receipt'}:
            raise StrictReplayError('Exact original command/receipt envelope required')
        # The source environment processes malformed commands as refusals. We
        # compare the complete refused receipt too, not just accepted commands.
        actual = env.step(entry['command'])
        expected_bytes, actual_bytes = canonical(entry['receipt']), canonical(actual)
        if expected_bytes != actual_bytes:
            raise StrictReplayError('Complete canonical receipt/state differs at decision ' + str(index))
        compared.append(dict(decision=index,
            command_sha256=digest(entry['command']), receipt_sha256=hashlib.sha256(actual_bytes).hexdigest(),
            accepted=actual['accepted'], effect=actual['effect']))
    if canonical(env.public_trace()) != canonical(trace):
        raise StrictReplayError('Complete emitted trace differs (including postterminal/exhaustion entries)')
    if canonical(env.evaluator_record()) != canonical(private_record):
        raise StrictReplayError('Complete evaluator source/config/trace projection differs')
    score = modules['evaluator'].score_episode(private_record, trace, model=model)
    if expected_numeric_score is not None and canonical(score) != canonical(expected_numeric_score):
        raise StrictReplayError('Original independent numeric score differs')
    after = canonical(dict(private=private_record, trace=trace, score=expected_numeric_score))
    if before != after:
        raise StrictReplayError('Audit mutated its saved input objects')
    verify_frozen_sources()
    return dict(status='qualified_exact_typed_receipt_replay',
        complete_canonical_receipts_and_states_equal=True,
        decisions_compared=len(compared), comparisons=compared,
        original_trace_sha256=digest(trace), numeric_score=score,
        replayed_saved_acquisitions=sum(r['effect'] == 'new_acquisition' for r in compared),
        replayed_fits_are_audit_work=True,
        new_agent_observations=0, new_experimental_acquisitions=0, new_independent_preparations=0,
        model_messages_or_explanations_examined=False, actual_model_wire_qualified=False,
        scientific_accuracy_inferred_from_replay_pass=False,
        empirical_validation=False, uncertainty_coverage_qualified=False,
        scope='Deterministic audit of saved synthetic commands under exact001 source/stack; '
              'does not authenticate an LLM, increase episode data, or turn a wrong conclusion into success.')

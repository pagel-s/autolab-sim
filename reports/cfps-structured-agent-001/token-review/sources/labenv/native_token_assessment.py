"""Independent token/text consistency using an exact pinned native tokenizer.

Token IDs are range-checked before detokenization. Actual generated token IDs
must decode to the native reply and agent text, with only the explicitly recorded
EOS token removed. This is not a proof that a model chose a sound experiment.
"""
from copy import deepcopy
import math
from .quantized_cpu_inference import validate_reply


def ids_in_vocabulary(tokens, vocabulary_size):
    return (type(vocabulary_size) is int and vocabulary_size > 0 and isinstance(tokens, list) and bool(tokens)
            and all(type(v) is int and 0 <= v < vocabulary_size for v in tokens))


def assess_text(row, decoded, *, vocabulary_size, eos_id, eos_text):
    checks = []
    def check(name, value):
        checks.append(dict(name=name, passed=bool(value)))
    response = row['native_response']
    validate_reply(row['native_request'], response)
    tokens = response['tokens']
    check('bounded_actual_generated_token_ids', ids_in_vocabulary(tokens, vocabulary_size))
    check('actual_reply_and_agent_text_identical', response['content'] == row['inference']['text'])
    check('complete_decoded_native_text', isinstance(decoded, str))
    check('one_known_EOS_at_the_actual_stop_boundary', type(eos_id) is int and 0 <= eos_id < vocabulary_size
          and isinstance(eos_text, str) and bool(eos_text) and eos_id not in tokens[:-1]
          and ((tokens[-1] == eos_id and response.get('stop_type') == 'eos')
               or (tokens[-1] != eos_id and response.get('stop_type') == 'limit')))
    expected = response['content']+(eos_text if tokens[-1] == eos_id else '')
    check('decoded_generated_ids_equal_exact_recorded_text_and_EOS', decoded == expected)
    return dict(status='passed' if all(c['passed'] for c in checks) else 'failed',
                token_text_integrity_passed=all(c['passed'] for c in checks), checks=checks,
                expected_decoded_text=expected, decoded_text=decoded,
                scientific_success_qualified=False, model_generation_authentication_qualified=False,
                scope='Consistency of recorded IDs/text under the pinned live tokenizer; not cryptographic authentication of generation or scientific correctness.')


def mutation_rows(row, vocabulary_size, eos_id):
    """Changes require re-decoding; changing only the stored text also fails."""
    result = []
    bad = deepcopy(row)
    bad['native_response']['tokens'][0] = vocabulary_size+1
    result.append(('out_of_vocabulary_token', bad))
    bad = deepcopy(row)
    original = bad['native_response']['tokens'][0]
    replacement = (original+1) % vocabulary_size
    if replacement == eos_id:
        replacement = (replacement+1) % vocabulary_size
    bad['native_response']['tokens'][0] = replacement
    result.append(('substituted_valid_vocabulary_token', bad))
    bad = deepcopy(row)
    bad['native_response']['content'] = 'changed-text:'+bad['native_response']['content']
    bad['inference']['text'] = bad['native_response']['content']
    result.append(('changed_native_and_agent_text', bad))
    return result

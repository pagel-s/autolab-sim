"""Independent full-byte token/text checks for unchanged structured native wires."""
from .cfps_structured_actor_v1 import validate_native_response
from .native_token_assessment import ids_in_vocabulary


def assess_text(row, decoded, *, vocabulary_size, eos_id, eos_text):
    response, request = row['native_response'], row['native_request']
    validate_native_response(request, response)
    if row['settings'] != dict(max_tokens=request['n_predict'], response_schema=request['json_schema']):
        raise ValueError('Structured settings do not match the original native schema')
    tokens = response['tokens']
    checks = []
    def check(name, value):
        checks.append(dict(name=name, passed=bool(value)))
    check('bounded_actual_generated_token_ids', ids_in_vocabulary(tokens, vocabulary_size))
    check('actual_full_structured_reply_and_agent_text_identical', response['content'] == row['inference']['text'])
    check('complete_decoded_native_text', type(decoded) is str)
    check('one_known_EOS_at_actual_stop_boundary', type(eos_id) is int and 0 <= eos_id < vocabulary_size
        and type(eos_text) is str and bool(eos_text) and eos_id not in tokens[:-1]
        and ((tokens[-1] == eos_id and response.get('stop_type') == 'eos')
             or (tokens[-1] != eos_id and response.get('stop_type') == 'limit')))
    expected = response['content']+(eos_text if tokens[-1] == eos_id else '')
    check('full_explanation_command_bytes_and_EOS_decode_exactly', decoded == expected)
    passed = all(c['passed'] for c in checks)
    return dict(status='passed' if passed else 'failed', token_text_integrity_passed=passed,
        checks=checks, expected_decoded_text=expected, decoded_text=decoded,
        scientific_success_qualified=False, model_generation_authentication_qualified=False,
        scope='Complete unchanged structured-wire IDs/text consistency under the pinned live tokenizer; not scientific correctness or cryptographic generation authentication.')

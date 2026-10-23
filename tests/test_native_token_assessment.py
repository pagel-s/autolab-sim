import unittest
from copy import deepcopy
from labenv.native_token_assessment import assess_text, ids_in_vocabulary, mutation_rows


class NativeTokenAssessmentTests(unittest.TestCase):
    def row(self):
        return dict(native_request=dict(n_predict=4), native_response=dict(content='Hi', tokens=[1, 2],
                    tokens_predicted=2, tokens_evaluated=3, stop_type='eos'), inference=dict(text='Hi'))

    def test_exact_known_EOS_boundary_and_limit_are_separate(self):
        row = self.row()
        self.assertTrue(assess_text(row, 'Hi<eos>', vocabulary_size=10, eos_id=2, eos_text='<eos>')['token_text_integrity_passed'])
        row['native_response'].update(tokens=[1, 3], stop_type='limit')
        self.assertTrue(assess_text(row, 'Hi', vocabulary_size=10, eos_id=2, eos_text='<eos>')['token_text_integrity_passed'])
        self.assertFalse(assess_text(row, 'Hi<eos>', vocabulary_size=10, eos_id=2, eos_text='<eos>')['token_text_integrity_passed'])

    def test_valid_ID_substitution_and_changed_agent_text_are_rejected(self):
        row = self.row()
        self.assertFalse(assess_text(row, 'Xi<eos>', vocabulary_size=10, eos_id=2, eos_text='<eos>')['token_text_integrity_passed'])
        row['inference']['text'] = 'Xi'
        self.assertFalse(assess_text(row, 'Hi<eos>', vocabulary_size=10, eos_id=2, eos_text='<eos>')['token_text_integrity_passed'])

    def test_invalid_IDs_are_rejected_before_native_request(self):
        for tokens in ([True], [-1], [10], [99999999], [], [1.0]):
            self.assertFalse(ids_in_vocabulary(tokens, 10))
        self.assertTrue(ids_in_vocabulary([0, 9], 10))
        mutations = dict(mutation_rows(self.row(), 10, 2))
        self.assertFalse(ids_in_vocabulary(mutations['out_of_vocabulary_token']['native_response']['tokens'], 10))
        self.assertTrue(ids_in_vocabulary(mutations['substituted_valid_vocabulary_token']['native_response']['tokens'], 10))


if __name__ == '__main__':
    unittest.main()

import unittest
from labenv.model_choice import parse_model_choice,selected_command
class ModelChoiceTests(unittest.TestCase):
    def test_auxiliary_action_must_agree(self):
        choices=[dict(action='accept'),dict(action='repair')]
        value=parse_model_choice('{"choice":1,"action":"repair"}',range(2))
        self.assertEqual(selected_command(value,choices),choices[1])
        with self.assertRaises(ValueError):selected_command(dict(choice=1,action='accept'),choices)
    def test_no_inferred_or_coerced_choice(self):
        for raw in ['{"action":"repair"}','{"choice":true}','{"choice":"1"}','{"choice":2}','{"choice":1,"reason":"x"}','{"choice":1.0}']:
            with self.assertRaises(ValueError):parse_model_choice(raw,range(2))

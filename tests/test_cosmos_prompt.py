import unittest
from labenv.cosmos_prompt import messages_for_cosmos


class CosmosPromptTests(unittest.TestCase):
    def test_spatial_description_is_not_forced_to_return_a_nonexistent_menu_choice(self):
        output=messages_for_cosmos([dict(type='text',text='Describe visible placement in two sentences.')],[],True,choice_request=False)
        instruction=output[1]['content'][-1]['text']
        self.assertIn('</think>',instruction);self.assertNotIn('JSON',instruction);self.assertNotIn('allowed integer',instruction)
    def test_media_precedes_all_task_text_and_reasoning_is_explicit(self):
        images=[dict(type='image',image='own frozen camera')]
        text=[dict(type='text',text='unchanged public observation and complete menu')]
        output=messages_for_cosmos(text,images,True)
        self.assertEqual(output[0],dict(role='system',content='You are a helpful assistant.'))
        self.assertEqual(output[1]['content'][:2],[images[0],text[0]])
        self.assertIn('<think>',output[1]['content'][-1]['text'])
        self.assertNotIn('withdraw',str(output));self.assertNotIn('true_mass',str(output))
        self.assertEqual(len(text),1);self.assertEqual(len(images),1)
    def test_nonreasoning_payload_does_not_add_a_thinking_instruction(self):
        output=messages_for_cosmos([dict(type='text',text='public question')],[],False)
        self.assertEqual(output[1]['content'],[dict(type='text',text='public question')])

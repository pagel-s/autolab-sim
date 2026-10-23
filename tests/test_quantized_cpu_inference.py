from copy import deepcopy
import json
from pathlib import Path
import tempfile
import unittest

from labenv.quantized_cpu_inference import choice_schema,validate_reply,audit_wire


def fixture(folder):
    runtime=dict(model='local',revision='pinned',compute_device='cpu',model_sha256='abc',native_pid=12,native_start_ticks=42,native_command=['cpu-engine'])
    proof=dict(pid=12,start_ticks=42)
    for name,value in [('runtime.json',runtime),('ready-proof.json',proof),('preparation.json',dict(gguf_sha256='abc'))]:
        (folder/name).write_text(json.dumps(value))
    messages=[dict(role='user',content='public observation')];settings=dict(max_tokens=8,allowed_outputs=['{"choice": 2}'])
    request=dict(prompt='actual template',n_predict=8,temperature=0,seed=0,return_tokens=True,cache_prompt=False,json_schema=choice_schema(settings['allowed_outputs']))
    response=dict(content='{"choice": 2}',tokens=[1,2,3],tokens_predicted=3,tokens_evaluated=12)
    identity=dict(pid=12,start_ticks=42,command=['cpu-engine'],cpu_only=True,model_mapped=True,owns_loopback=True)
    result=dict(text=response['content'],input_tokens=12,output_tokens=3,seconds=.5)
    row=dict(index=0,status='completed',messages=messages,settings=settings,native_request=request,native_response=response,
             template_request=dict(messages=messages,chat_template_kwargs=dict(enable_thinking=False)),template_response=dict(prompt='actual template'),before=identity,after=deepcopy(identity),inference=result)
    (folder/'call-000').mkdir();(folder/'call-000/record.json').write_text(json.dumps(row));return row


class QuantizedCPURecordingTests(unittest.TestCase):
    def test_discrete_choices_cannot_inject_other_json_fields_or_duplicates(self):
        for values in ([],['{"choice": true}'],['{"choice": 1, "command": "repair"}'],['{"choice": 1}','{"choice": 1}']):
            with self.assertRaises(ValueError):choice_schema(values)

    def test_native_prompt_and_generated_token_accounting_fail_closed(self):
        request=dict(n_predict=4);reply=dict(content='text',tokens=[1,2],tokens_predicted=2,tokens_evaluated=3)
        validate_reply(request,reply)
        for change in (dict(tokens=[]),dict(tokens_predicted=3),dict(tokens_evaluated=0),dict(tokens=[True,2]),dict(tokens_predicted=5,tokens=[1,2,3,4,5])):
            with self.assertRaises(ValueError):validate_reply(request,{**reply,**change})

    def test_model_choice_must_be_exact_allowed_integer(self):
        request=dict(n_predict=4,json_schema=choice_schema(['{"choice": 1}']));reply=dict(tokens=[1],tokens_predicted=1,tokens_evaluated=3)
        for content in ('{"choice": true}','{"choice": 0}','{"choice": 1, "repair": true}'):
            with self.assertRaises(ValueError):validate_reply(request,{**reply,'content':content})

    def test_recorded_wire_qualifies_only_inference_not_science(self):
        with tempfile.TemporaryDirectory()as tmp:
            folder=Path(tmp);row=fixture(folder);result=audit_wire(folder,[row],model='local',revision='pinned')
            self.assertTrue(result['execution_integrity_passed']);self.assertFalse(result['scientific_success_qualified']);self.assertFalse(result['comparative_rehearsal_benefit_established'])

    def test_substituted_request_reply_or_native_generation_is_rejected(self):
        for key in ('messages','template','decoding','identity','text','count','extra_call'):
            with tempfile.TemporaryDirectory()as tmp:
                folder=Path(tmp);row=fixture(folder);expected=deepcopy(row)
                if key=='messages':row['messages'][0]['content']='substituted'
                elif key=='template':row['template_request']['chat_template_kwargs']['enable_thinking']=True
                elif key=='decoding':row['native_request']['cache_prompt']=True
                elif key=='identity':row['after']['start_ticks']=43
                elif key=='text':row['inference']['text']='invented'
                elif key=='count':row['inference']['input_tokens']=0
                else:(folder/'call-001').mkdir();(folder/'call-001/record.json').write_text(json.dumps(row))
                (folder/'call-000/record.json').write_text(json.dumps(row))
                self.assertFalse(audit_wire(folder,[expected],model='local',revision='pinned')['execution_integrity_passed'],key)


if __name__=='__main__':unittest.main()

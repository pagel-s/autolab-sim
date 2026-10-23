"""Adversarial checks on the actual two-call model-selected rehearsal request."""
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import shutil
import tempfile
import unittest
from labenv.program_rehearsal_prefix_audit import audit

ROOT=Path(__file__).resolve().parents[1]
PREFIX=ROOT/'reports/program-rehearsal-prefix-001'


def read(folder,name):return json.loads((folder/name).read_text())
def write(folder,name,data):(folder/name).write_text(json.dumps(data,indent=2)+'\n')


class ActualRehearsalPrefixTests(unittest.TestCase):
    def mutate(self,edit):
        with tempfile.TemporaryDirectory(dir=ROOT/'reports',prefix='.program-prefix-test-')as tmp:
            folder=Path(tmp)/'prefix';shutil.copytree(PREFIX,folder);edit(folder)
            self.assertFalse(audit(folder,ROOT)['execution_integrity_passed'])

    def test_actual_request_is_verified_without_upgrading_it_to_physical_execution(self):
        result=audit(PREFIX,ROOT)
        self.assertTrue(result['execution_integrity_passed'],result['error']);self.assertEqual(result['actual_model_calls'],2)
        self.assertEqual(result['fresh_physical_rehearsal_requests'][0]['profile'],'broad_alignment')
        self.assertEqual(result['completed_rehearsals_verified'],[]);self.assertFalse(result['finalization_requested'])
        self.assertFalse(result['physical_qualification']);self.assertFalse(result['scientific_validity_evaluated'])

    def test_selected_rehearsal_profile_cannot_be_substituted(self):
        def edit(folder):
            agent=read(folder,'agent.json');agent['decisions'][0]['selected']['profile']='near_pan_alignment';write(folder,'agent.json',agent)
        self.mutate(edit)

    def test_pending_rehearsal_cannot_be_declared_completed_without_native_evidence(self):
        def edit(folder):
            campaign=read(folder,'campaign.json');campaign['phases'][0]['status']='completed';write(folder,'campaign.json',campaign)
        self.mutate(edit)

    def test_fabricated_program_version_or_process_generation_is_rejected(self):
        for mode in ('program','process'):
            def edit(folder):
                if mode=='program':
                    data=read(folder,'agent.json');data['versions'][0]['sha256']='0'*64;write(folder,'agent.json',data)
                else:
                    data=read(folder,'snapshot.json');data['owned_processes'][0]['actual_start_ticks']+=1;write(folder,'snapshot.json',data)
            self.mutate(edit)

    def test_wire_consistent_secret_in_public_tool_description_is_rejected(self):
        def edit(folder):
            agent=read(folder,'agent.json');row=agent['decisions'][0]
            row['context']['tool_contracts']['rehearse_program']+=' A private assessment hint: an invented latent value.'
            path=folder/'model-wire/calls.jsonl';wire=[json.loads(s)for s in path.read_text().splitlines()]
            for call,served in zip(row['calls'],wire):
                call['messages'][1]['content']=json.dumps(row['context'])
                request=read(folder,'model-wire/'+served['request']);request['messages']=deepcopy(call['messages'])
                write(folder,'model-wire/'+served['request'],request)
                served['request_sha256']=hashlib.sha256((folder/'model-wire'/served['request']).read_bytes()).hexdigest()
                served['request_messages_sha256']=hashlib.sha256(json.dumps(call['messages'],sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode()).hexdigest()
            write(folder,'agent.json',agent);path.write_text(''.join(json.dumps(w)+'\n'for w in wire))
        self.mutate(edit)

    def test_no_snapshot_scientific_success_upgrade_or_extra_actor_call(self):
        for mode in ('upgrade','extra_call'):
            def edit(folder):
                if mode=='upgrade':
                    data=read(folder,'snapshot.json');data['scientific_success_qualified']=True;write(folder,'snapshot.json',data)
                else:
                    path=folder/'model-wire/calls.jsonl';lines=path.read_text().splitlines();path.write_text('\n'.join([*lines,lines[-1]])+'\n')
            self.mutate(edit)


if __name__=='__main__':unittest.main()

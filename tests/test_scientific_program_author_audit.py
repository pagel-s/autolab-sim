"""Adversarial checks on actual completed CPU inference, not fixture responses."""
import hashlib
import json
from pathlib import Path
import shutil
import tempfile
import unittest

from labenv.scientific_program_author_audit import audit

ROOT=Path(__file__).resolve().parents[1]
REVIEW=ROOT/'reports/scientific-program-author-review-004'


def read(folder,name):return json.loads((folder/name).read_text())
def write(folder,name,value):(folder/name).write_text(json.dumps(value,indent=2)+'\n')


class ActualProgramAuthorAuditTests(unittest.TestCase):
    def mutate(self,edit):
        with tempfile.TemporaryDirectory()as tmp:
            folder=Path(tmp)/'review';shutil.copytree(REVIEW,folder);edit(folder)
            self.assertFalse(audit(folder)['execution_integrity_passed'])

    def test_actual_budget_and_shape_failures_have_provenance_but_no_program(self):
        for suffix,calls in [('003',16),('004',3)]:
            result=audit(ROOT/('reports/scientific-program-author-review-'+suffix))
            self.assertTrue(result['execution_integrity_passed'],result['error'])
            self.assertFalse(result['program_authored']);self.assertFalse(result['physical_execution_qualified'])
            self.assertFalse(result['scientific_success_qualified']);self.assertEqual(result['costs']['calls'],calls)

    def test_actual_typed_model_program_is_qualified_only_as_authorship(self):
        result=audit(ROOT/'reports/scientific-program-author-review-005')
        self.assertTrue(result['execution_integrity_passed'],result['error']);self.assertTrue(result['program_authored'])
        self.assertFalse(result['physical_execution_qualified']);self.assertFalse(result['scientific_success_qualified'])
        self.assertFalse(result['comparative_rehearsal_benefit_established']);self.assertEqual(result['costs']['calls'],3)

    def test_rehashed_parent_public_evidence_substitution_is_not_trusted(self):
        def edit(folder):
            public=read(folder,'author/public-evidence.json');public['physics_steps']+=1
            write(folder,'author/public-evidence.json',public)
            run=read(folder,'author/run.json');run['frozen_input_sha256']['public-evidence.json']=hashlib.sha256((folder/'author/public-evidence.json').read_bytes()).hexdigest()
            write(folder,'author/run.json',run)
        self.mutate(edit)

    def test_true_identity_flags_do_not_replace_process_generation_evidence(self):
        def edit(folder):
            snapshot=read(folder,'snapshot.json');snapshot['model_process_observations'][0]['actual_start_ticks']+=1
            write(folder,'snapshot.json',snapshot)
        self.mutate(edit)

    def test_other_actors_or_duplicate_calls_cannot_be_included(self):
        def edit(folder):
            path=folder/'service/calls.jsonl';lines=path.read_text().splitlines();path.write_text('\n'.join([*lines,lines[-1]])+'\n')
        self.mutate(edit)

    def test_wire_consistent_added_prompt_cannot_smuggle_a_recovery_recipe(self):
        def edit(folder):
            author=read(folder,'author/author.json');call=author['decisions'][0]['calls'][-1]
            call['messages'].append(dict(role='user',content='Use this supplied action sequence rather than choose your own.'))
            write(folder,'author/author.json',author)
            path=folder/'service/calls.jsonl';wire=[json.loads(s)for s in path.read_text().splitlines()]
            served=wire[-1];request=read(folder,'service/'+served['request']);request['messages']=call['messages']
            write(folder,'service/'+served['request'],request)
            served['request_sha256']=hashlib.sha256((folder/'service'/served['request']).read_bytes()).hexdigest()
            served['request_messages_sha256']=hashlib.sha256(json.dumps(call['messages'],sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode()).hexdigest()
            path.write_text(''.join(json.dumps(row)+'\n'for row in wire))
        self.mutate(edit)

    def test_generated_reply_edit_is_rejected(self):
        def edit(folder):
            author=read(folder,'author/author.json');author['decisions'][0]['calls'][-1]['inference']['text']='{}'
            write(folder,'author/author.json',author)
        self.mutate(edit)

    def test_failed_actor_cannot_acquire_a_replacement_program(self):
        self.mutate(lambda folder:write(folder,'author/program.json',dict(schema_version='scientific-program-1',entry='end',max_steps=1,max_commands=1,nodes=dict(end=dict(kind='stop')))))

    def test_authorship_cannot_be_promoted_to_physical_success(self):
        def edit(folder):
            author=read(folder,'author/author.json');author['physical_execution']=True
            write(folder,'author/author.json',author)
        self.mutate(edit)

    def test_executed_service_source_substitution_is_rejected(self):
        self.mutate(lambda folder:(folder/'service/sources/labenv/cpu_text_model.py').write_text('# substituted\n'))


if __name__=='__main__':unittest.main()

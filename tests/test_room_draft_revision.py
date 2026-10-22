from copy import deepcopy
import unittest

from labenv.room_draft_revision import append_draft,edit_draft,rehearsal_receipt


class DraftRevisionTests(unittest.TestCase):
    def test_edits_change_only_the_explicit_unexecuted_draft_and_do_not_alias(self):
        commands=[dict(action='weigh'),dict(action='spatial_compression',strain=.25)];original=deepcopy(commands)
        after,result=edit_draft(commands,'undo_last_draft_command')
        self.assertEqual(after,[dict(action='weigh')]);self.assertEqual(commands,original)
        self.assertEqual(result['commands_before'],original);self.assertEqual(result['execution'],'not_executed')
        after[0]['action']='changed';self.assertEqual(result['commands_after'],[dict(action='weigh')])
        after,result=edit_draft(commands,'clear_draft');self.assertEqual(after,[]);self.assertEqual(commands,original)
        self.assertEqual(edit_draft([],'clear_draft')[1]['status'],'no_effect')

    def test_capacity_refusal_does_not_append_repair_or_acceptance(self):
        commands=[dict(action='weigh')]*20
        after,result=append_draft(commands,dict(action='accept_result'),20)
        self.assertEqual(after,commands);self.assertEqual(result['status'],'refused');self.assertEqual(result['reason'],'draft_command_capacity')
        self.assertNotIn(dict(action='accept_result'),after)

    def test_private_data_and_unknown_edit_are_rejected(self):
        for tool in ('repair_plan','execute_final'):
            with self.assertRaises(ValueError):edit_draft([],tool)
        with self.assertRaises(ValueError):edit_draft([dict(private_score=1)],'clear_draft')
        with self.assertRaises(ValueError):append_draft([],dict(true_mass=1),20)
        with self.assertRaises(ValueError):rehearsal_receipt(dict(id=True,observations=[],completed=False),[])


if __name__=='__main__':unittest.main()

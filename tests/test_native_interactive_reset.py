from copy import deepcopy
import unittest
from integrations.arena.furnished_interactive_audit_v2 import public_reset_checks

class NativePublicResetTests(unittest.TestCase):
    def test_reset_cannot_keep_selected_ack_or_erase_neighbor_operation(self):
        fields=('awaiting_action','last_action_result','active_scientific_operation','last_physical_completion','unresolved')
        cleared={key:None for key in fields}
        neighbor={**cleared,'active_scientific_operation':{'code':7,'epoch':2}}
        good=dict(num_envs=2,reset_public_control_lineage=[dict(worlds=[0],other_worlds=[1],before=[{'last_action_result':{'code':8}},neighbor],after=[cleared,neighbor])])
        self.assertTrue(all(c['passed']for c in public_reset_checks(good)))
        for field in fields:
            mutated=deepcopy(good);mutated['reset_public_control_lineage'][0]['after'][0][field]=True
            self.assertFalse(all(c['passed']for c in public_reset_checks(mutated)))
        mutated=deepcopy(good);mutated['reset_public_control_lineage'][0]['after'][1]=cleared
        self.assertFalse(all(c['passed']for c in public_reset_checks(mutated)))
    def test_absent_actual_reset_records_do_not_qualify(self):
        self.assertFalse(all(c['passed']for c in public_reset_checks(dict(num_envs=2))))

if __name__=='__main__':unittest.main()

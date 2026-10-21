from copy import deepcopy
import hashlib
from pathlib import Path
import tempfile
import unittest
from labenv.native_control_audit import audit_transcripts,contains_private_fields,source_snapshots_intact


class PublicTranscriptAuditTests(unittest.TestCase):
    def evidence(self):
        command=dict(action='weigh')
        physical=dict(requested_scientific_plans={'0':[command]},worlds=[dict(id=0,events=[dict(action='await_scientific_action',step=0)])])
        controllers={0:dict(calls=[dict(command=command,observation=dict(id=0,revision=1,status='awaiting_action',observations=[],commands=[]),
            response=dict(world=0,accepted_revision=1,command_number=1))])}
        return physical,controllers
    def test_cross_world_evaluator_and_unrequested_commands_never_pass(self):
        physical,controllers=self.evidence()
        self.assertTrue(all(c['passed'] for c in audit_transcripts(physical,controllers)))
        for mutation in ('world','truth','command'):
            bad=deepcopy(controllers);row=bad[0]['calls'][0]
            if mutation=='world':row['observation']['id']=1
            elif mutation=='truth':row['observation']['observations']=[dict(true_mass_kg=.008)]
            else:row['command']=dict(action='withdraw_support')
            self.assertFalse(all(c['passed'] for c in audit_transcripts(physical,bad)))
    def test_measured_mass_is_public_but_nested_evaluator_scores_are_not(self):
        self.assertFalse(contains_private_fields(dict(observations=[dict(mass_kg=.003)])))
        self.assertTrue(contains_private_fields(dict(observations=[dict(scientific_evaluation=dict(valid=True))])))
    def test_snapshot_corruption_and_directory_escape_fail_closed(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);folder=root/'run';folder.mkdir();file=folder/'source.py';file.write_bytes(b'executed')
            digest=hashlib.sha256(b'executed').hexdigest()
            self.assertTrue(source_snapshots_intact(folder,{'source.py':digest}))
            file.write_bytes(b'mutated');self.assertFalse(source_snapshots_intact(folder,{'source.py':digest}))
            (root/'outside.py').write_bytes(b'executed')
            self.assertFalse(source_snapshots_intact(folder,{'../outside.py':digest}))

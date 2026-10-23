import json
from pathlib import Path
import shutil
import tempfile
import unittest
from labenv.scientific_program_assessment import author_bound,transfer_bound,scientifically_valid_transfer

ROOT=Path(__file__).resolve().parents[1]
REVIEW=ROOT/'reports/scientific-program-author-review-005'


class ProgramAssessmentTests(unittest.TestCase):
    def test_actual_model_authorship_qualifies_only_its_bounded_gate(self):
        data=json.loads((REVIEW/'audit.json').read_text());self.assertTrue(author_bound(ROOT,REVIEW,data))
        self.assertFalse(transfer_bound(ROOT,ROOT/'reports/native-room-model-program-001',data))
        self.assertFalse(scientifically_valid_transfer(ROOT,ROOT/'reports/native-room-model-program-001',data))

    def test_changed_program_or_false_science_claim_invalidates_readiness(self):
        for mode in ('program','science','source'):
            with self.subTest(mode=mode),tempfile.TemporaryDirectory()as tmp:
                folder=Path(tmp)/'review';shutil.copytree(REVIEW,folder);data=json.loads((folder/'audit.json').read_text())
                if mode=='program':(folder/'author/program.json').write_text('{}\n')
                elif mode=='science':data['scientific_success_qualified']=True
                else:next((folder/'reviewer-sources').rglob('scientific_program_author_audit.py')).write_text('# substituted\n')
                self.assertFalse(author_bound(ROOT,folder,data))


if __name__=='__main__':unittest.main()

"""Only stopped, audited physical evidence may seed an offline revision exercise."""
import json
from pathlib import Path
import shutil
import tempfile
import unittest

from labenv.room_revision_context import load_revision_context
from labenv.native_control_audit import contains_private_fields

ROOT=Path(__file__).resolve().parents[1]
PHASE=ROOT/'reports/native-room-plan-campaign-tools-002/development-rehearsal'


class RoomRevisionContextTests(unittest.TestCase):
    def test_actual_failed_development_rehearsal_is_valid_public_revision_evidence(self):
        context=load_revision_context(PHASE,ROOT)
        self.assertEqual(len(context['rehearsal']['worlds']),4)
        self.assertTrue(all(w['completed']is False for w in context['rehearsal']['worlds']))
        self.assertFalse(contains_private_fields(context['rehearsal']))
        self.assertEqual(context['previous'],json.loads((PHASE/'plan.json').read_text()))
        self.assertEqual(context['rehearsal']['physics_steps'],27384)
        self.assertGreater(len(context['input_sha256']),60)

    def test_unfinished_physics_and_substituted_public_observations_are_refused(self):
        for kind in ('worker_running','episodes_not_terminal','changed_public_observation','failed_integrity'):
            with self.subTest(kind=kind),tempfile.TemporaryDirectory(dir=ROOT/'reports',prefix='.revision-context-')as tmp:
                phase=Path(tmp)/'phase'
                names=('qualification.json','room-plan-audit.json','session/session.json','session/physical/qualification.json','plan.json','public-observations.json')
                for name in names:
                    target=phase/name;target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(PHASE/name,target)
                if kind=='worker_running':name='session/session.json';key='status';value='running'
                elif kind=='episodes_not_terminal':name='session/physical/qualification.json';key='all_episodes_terminal';value=False
                elif kind=='failed_integrity':name='room-plan-audit.json';key='execution_integrity_passed';value=False
                else:name='public-observations.json';key='physics_steps';value=999999
                target=phase/name;data=json.loads(target.read_text());data[key]=value;target.write_text(json.dumps(data))
                with self.assertRaises(ValueError):load_revision_context(phase,ROOT)


if __name__=='__main__':unittest.main()

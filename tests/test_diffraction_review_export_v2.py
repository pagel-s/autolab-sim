import copy
import json
from pathlib import Path
import unittest
from scripts.export_diffraction_review_v2 import validate_ingestion


class TypedDiffractionExportTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.directory=Path("reports/diffraction-evidence-ingestion-001")
        cls.q=json.loads((cls.directory/"qualification.json").read_text())
        cls.e=json.loads((cls.directory/"evidence.json").read_text())

    def test_exact_actual_qualification_and_every_retained_binding(self):
        receipt=validate_ingestion(self.q,self.e,self.directory)
        self.assertEqual(receipt["retained_bindings_reopened"],23)

    def test_generic_green_and_phase_claims_cannot_substitute_for_ingestion(self):
        for key,value in (("schema_version","unrelated"),("ingestion_qualification_passed",False),
                          ("phase_inference_qualified",True),("scientific_conclusion_qualified",True),
                          ("actual_agent_run",True),("executable_phase_benchmark",True),
                          ("new_measurements",1),("projection_sha256","0"*64),("checks",[]),
                          ("checks",[{"passed":False}])):
            q=copy.deepcopy(self.q);q[key]=value
            with self.subTest(key=key),self.assertRaises(ValueError):validate_ingestion(q,self.e,self.directory)

    def test_missing_changed_or_escaping_binding_refused(self):
        for mutation in ("missing","digest","escape"):
            q=copy.deepcopy(self.q)
            if mutation=="missing":q["bindings"].pop()
            elif mutation=="digest":q["bindings"][0]["sha256"]="0"*64
            else:q["bindings"][0]["copied_path"]="../qualification.json"
            with self.subTest(mutation=mutation),self.assertRaises(ValueError):validate_ingestion(q,self.e,self.directory)


if __name__=="__main__":unittest.main()

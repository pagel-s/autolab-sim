import json,unittest
from pathlib import Path
from copy import deepcopy
from scripts.audit_mobile_diagnostic import audit
class DiagnosticAuditTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.report=json.loads(Path('reports/mobile-diagnostic-001/qualification.json').read_text())
    def test_actual_report_passes(self):self.assertEqual(audit(self.report)['status'],'passed')
    def test_repeating_same_mass_fails(self):
        r=deepcopy(self.report);m=[e['feedback']['measurement'] for e in r['scientific_process']['events'] if e['command']['action']=='weigh'];m[-1]['mass_kg']=m[0]['mass_kg']
        self.assertEqual(audit(r)['status'],'failed')
    def test_actuator_clearance_is_required(self):
        r=deepcopy(self.report)
        next(e for e in r['scientific_process']['events'] if e['command']['action']=='withdraw_support')['feedback']['intervention']['inspection']['support_contact_N']=.03
        self.assertEqual(audit(r)['status'],'failed')
    def test_extra_inspections_do_not_fail_successful_recovery(self):
        r=deepcopy(self.report);events=r['scientific_process']['events'];events.insert(3,deepcopy(events[2]));self.assertEqual(audit(r)['status'],'passed')

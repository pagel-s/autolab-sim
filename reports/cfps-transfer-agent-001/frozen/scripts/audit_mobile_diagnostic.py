"""Audit sensor-driven mobile diagnostic recovery; no independent physics replay."""
import argparse,json,math,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from labenv.physical_handoff_audit import audit_handoffs

def audit(report):
    base=audit_handoffs(report);failures=list(base['failures'])
    def check(v,message):
        if not v:failures.append(message)
    try:
        events=report['scientific_process']['events']
        masses=[e['feedback']['measurement'] for e in events if e['command']['action']=='weigh']
        inspections=[e['feedback']['inspection'] for e in events if e['command']['action']=='inspect_support']
        repairs=[e for e in events if e['command']['action']=='withdraw_support']
        check(len(masses)>=2,'Expected original and freshly acquired mass')
        check(bool(inspections) and inspections[0]['support_contact_N']>.001,'Initial contact diagnosis missing')
        check(len(repairs)==1,'Expected one physical support withdrawal')
        check(repairs[-1]['feedback']['intervention']['inspection']['support_contact_N']<=.001,'Actuator clearance not verified')
        check(abs(masses[0]['mass_kg']/masses[-1]['mass_kg']-1)>.05,'No consequential mass bias demonstrated')
        check(masses[-1]['physics_step']>masses[0]['physics_step'],'Reweigh is stale')
        actions=[r['action']['action'] for r in report['facility_scheduler']['trace']]
        check(actions.count('repair_measurement')==1 and actions.count('diagnose_measurement')>=1,'Scheduler did not execute recovery')
        check(report['scientific_process']['scientifically_valid'],'Final conclusion invalid')
    except (KeyError,TypeError,IndexError) as exc:failures.append('Malformed diagnostic evidence: '+str(exc))
    return dict(status='failed' if failures else 'passed',failures=failures,scope=__doc__)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('report',type=Path);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    result=audit(json.loads(a.report.read_text()));a.output.write_text(json.dumps(result,indent=2)+'\n');print(result);sys.exit(result['status']!='passed')

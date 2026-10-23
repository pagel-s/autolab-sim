"""Audit sourced adaptive campaigns: physical trials, units, budgets and ranking.

This is a finite recorded library, with proxy handling geometry and separately
simulated force weighing. It is not a constitutive/fracture validation or a new
material discovery. The acquisition uncertainty is not calibrated by this audit.
"""
import argparse,csv,gzip,hashlib,io,json,math,sys,zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from labenv.native_control_audit import source_snapshots_intact
from scripts.recorded_materials import ARCHIVE_SHA256,PARAMETERS_SHA256
p=argparse.ArgumentParser(description=__doc__);p.add_argument('run',type=Path);a=p.parse_args();folder=a.run
checks=[]
def check(name,value):checks.append(dict(name=name,passed=bool(value)))
try:
    summary=json.loads((folder/'qualification.json').read_text())
    evidence=json.loads(gzip.decompress((folder/'campaign-evidence.json.gz').read_bytes()))
    trials=evidence.get('trials',[]);budget=summary.get('budget',0)
    check('completed_declared_budget',summary.get('status')=='completed' and len(trials)==budget and len(summary.get('decisions',[]))==budget
        and summary.get('result',{}).get('experiments_used')==budget and summary['result'].get('best_tested_selected') is True)
    check('executed_sources_intact',source_snapshots_intact(folder,summary.get('source_sha256',{})))
    archive=ROOT/'.cache/datasets/CrossedBarrel.zip'
    with archive.open('rb') as stream:digest=hashlib.file_digest(stream,'sha256').hexdigest()
    check('published_archive_checksum',digest==ARCHIVE_SHA256)
    scores={}
    with zipfile.ZipFile(archive) as data:
        parameters=data.read('parameterspace.csv');check('published_parameter_table_checksum',hashlib.sha256(parameters).hexdigest()==PARAMETERS_SHA256)
        table=[{k.strip():v for k,v in row.items()} for row in csv.DictReader(io.StringIO(parameters.decode('utf-8-sig')))]
        records={f'RawData_{int(r["campaignid"])}/n{float(r["n"]):g}_theta{float(r["theta"]):g}_r{float(r["r"]):g}_t{float(r["t"]):g}.csv':r for r in table}
        for index,trial in enumerate(trials):
            results=trial.get('results',[]);mass=next((r for r in results if r.get('provenance')=='simulated_sensor' and 'mass_kg' in r),None)
            source=next((r for r in results if r.get('provider')=='BEAR Crossed Barrel'),None)
            physical=trial.get('backend',{})
            check(f'trial_{index}_actual_physical_completion',trial.get('success') is True and evidence.get('backend_mode')=='isaac'
                and physical.get('physics_steps',0)>0 and physical.get('contact_monitor_enabled') is True and physical.get('peak_unintended_contact_N',math.inf)<=1)
            if not mass or not source:raise ValueError('Trial lacks distinct physical weighing and published curve retrieval')
            truth=records.get(source['record'],{})
            check(f'trial_{index}_actual_published_specimen_record',truth==source.get('source_parameters') and source.get('parameters_sha256')==PARAMETERS_SHA256
                and math.isclose(source['recorded_mass_kg'],float(truth['mass'])/1000,rel_tol=1e-12)
                and math.isclose(source['author_reported_toughness_J'],float(truth['toughness']),rel_tol=1e-12))
            retrieved=[r['response'][-1]['result'] for r in trial.get('agent_trace',[]) if 'result' in r.get('response',[{}])[-1]]
            # Public retrieval deliberately omits true identity and recorded mass.
            # Match the exact released scientific fields, not private metadata.
            mass_fields={'job_id','provenance','mass_kg'}
            curve_fields={'job_id','provenance','curve_columns','curve','author_reported_toughness_J','limitation'}
            check(f'trial_{index}_measurements_really_retrieved',
                any(set(r)==mass_fields and all(r[k]==mass[k] for k in mass_fields) for r in retrieved)
                and any(set(r)==curve_fields and all(r[k]==source[k] for k in curve_fields) for r in retrieved))
            raw=data.read(source['record']);rows=list(csv.reader(raw.decode('utf-8-sig').splitlines()[3:]))
            curve=[[float(r[0]),float(r[1])/1000,float(r[2])*1000] for r in rows if r]
            check(f'trial_{index}_source_curve_and_SI_units',hashlib.sha256(raw).hexdigest()==source.get('curve_sha256')
                and len(curve)==len(source.get('curve',[])) and all(math.isclose(x,y,rel_tol=1e-12,abs_tol=1e-12) for row,other in zip(curve,source['curve']) for x,y in zip(row,other)))
            check(f'trial_{index}_physical_mass_matches_authored_specimen',mass['mass_kg']>0 and abs(mass['mass_kg']/source['recorded_mass_kg']-1)<=.05)
            candidate=summary['decisions'][index]['candidate'];score=source['author_reported_toughness_J']/mass['mass_kg'];scores[candidate]=score
            check(f'trial_{index}_score_from_retrieved_measurements',math.isclose(score,summary['released_scores'][candidate],rel_tol=1e-12)
                and summary['decisions'][index].get('observations_used')==index and summary['decisions'][index].get('experiments_remaining')==budget-index)
    check('scientific_analysis_and_best_tested_recommendation',summary['result'].get('analysis_correct') is True
        and summary['result'].get('curve_analysis_correct') is True and len(scores)==budget)
    submission=next((r['action'] for r in reversed(evidence.get('trace',[])) if r.get('action',{}).get('action')=='submit'),{})
    check('recommendation_recomputed_from_measured_scores',submission.get('candidate') in scores
        and math.isclose(scores[submission['candidate']],max(scores.values()),rel_tol=1e-12)
        and math.isclose(submission.get('score_J_per_kg',math.nan),scores[submission['candidate']],rel_tol=1e-12))
    result=dict(status='passed' if all(c['passed'] for c in checks) else 'failed',checks=checks,scope=__doc__,
        input_sha256={name:hashlib.sha256((folder/name).read_bytes()).hexdigest() for name in ['qualification.json','campaign-evidence.json.gz',*summary.get('source_sha256',{})]})
except (OSError,ValueError,KeyError,TypeError) as exc:result=dict(status='failed',error=repr(exc),checks=checks+[dict(name='readable_complete_campaign_evidence',passed=False)])
sources=[Path(__file__),ROOT/'labenv/native_control_audit.py',ROOT/'scripts/recorded_materials.py'];out=folder/'campaign-auditor';out.mkdir(exist_ok=True);result['audit_sources_sha256']={}
for source in sources:
    raw=source.read_bytes();(out/source.name).write_bytes(raw);result['audit_sources_sha256'][source.name]=hashlib.sha256(raw).hexdigest()
(folder/'campaign-audit.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps(dict(status=result['status'],checks=len(result['checks']),failed=[r['name'] for r in result['checks'] if not r['passed']],error=result.get('error')),indent=2))
sys.exit(0 if result['status']=='passed' else 1)

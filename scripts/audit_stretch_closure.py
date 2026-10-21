"""Bounded five-gate integration audit. No claim of general lab autonomy."""
import argparse,hashlib,json,re,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.audit_mobile_diagnostic import audit as diagnostic_audit

def audit(root=ROOT,visual_run='mobile-visual-diagnostic-003'):
    if not re.fullmatch(r'mobile-visual-diagnostic-[0-9]{3}',visual_run):raise ValueError('An explicit visual qualification run ID is required')
    checks=[];hashes={}
    def read(relative):
        raw=(root/relative).read_bytes();hashes[relative]=hashlib.sha256(raw).hexdigest();return json.loads(raw)
    def gate(name,fn,scope):
        try:passed=fn();checks.append(dict(name=name,status='passed' if passed else 'not_passed',scope=scope))
        except FileNotFoundError:checks.append(dict(name=name,status='pending',scope=scope))
        except (KeyError,TypeError,ValueError) as exc:checks.append(dict(name=name,status='invalid_evidence',error=repr(exc),scope=scope))
    gate('mobile_consequential_reweigh',lambda:diagnostic_audit(read('reports/mobile-diagnostic-001/qualification.json'))['status']=='passed','Reference controller: real load-sharing bias, withdrawal, fresh weighing and physical archive')
    def parallel():
        d=read('reports/parallel-diagnostic-facilities-001/qualification.json')
        if not (d['status']=='passed' and len(d['worlds'])==2 and d['process_overlap_s']>0):return False
        a=read(d['worlds'][0]['output']+'/qualification.json');b=read(d['worlds'][1]['output']+'/qualification.json')
        return (diagnostic_audit(a)['status']=='passed' and b['status']=='passed' and b['scientific_process']['scientifically_valid'] and
            not any(e['command']['action']=='withdraw_support' for e in b['scientific_process']['events']) and
            a['station_network']!=b['station_network'])
    gate('parallel_diagnostic_isolation',parallel,'Two process-isolated complete labs: diagnostic repair and obstacle detour; not native GPU batching')
    def controlled():
        d=read('reports/parallel-controlled-facilities-001/qualification.json')
        if not (d['status']=='passed' and len(d['worlds'])==2 and d['process_overlap_s']>0):return False
        if len({w['control_url'] for w in d['worlds']})!=2:return False
        for world in d['worlds']:
            result=read(world['output']+'/qualification.json');client=read(world['output']+'/client-transcript.json')
            if result['status']!='passed' or not client['success']:return False
            if [r['action'] for r in client['trace']]!=[r['action'] for r in result['facility_scheduler']['trace']]:return False
        return True
    gate('independent_parallel_controllers',controlled,'Separate public-API controller processes operate two physical worlds; reference controllers, not a multi-LLM comparison')
    def biology():
        d=read('reports/biology-fresh-repeats-002/qualification.json');rows=d['episodes']
        return (d['status']=='passed' and len(rows)==3 and bool(d['repeat_requests']) and all(r['physical_success'] and r['backend']['contact_monitor_enabled'] and not r['backend']['collision_events'] for r in rows) and
            rows[0]['provenance']=='recorded_data' and all(r['provenance']=='simulated_repeat' for r in rows[1:]) and
            len({r['preparation_id'] for r in rows[1:]})==2 and len({r['measurement_sha256'] for r in rows})==3)
    gate('fresh_physical_biology_repeats',biology,'Source plate followed by two physically executed fresh preparations; unvalidated stochastic endpoint surrogate, not empirical repeats')
    def visual():
        base='reports/'+visual_run+'/'
        d=read(base+'qualification.json')
        # A terminal failed attempt is a failed gate even if inference failed
        # before a valid decision trace could be produced.
        if d.get('status')=='failed':return False
        physical=read(base+'world-0/qualification.json');trace=read(base+'world-0/visual-diagnostic-trace.json')
        raw=(root/base/'model/calls.jsonl').read_bytes();hashes[base+'model/calls.jsonl']=hashlib.sha256(raw).hexdigest();calls=[json.loads(line) for line in raw.splitlines()]
        runtime=read(base+'model/runtime.json')
        parser_name=base+'model/model_choice.py';parser_digest=hashlib.sha256((root/parser_name).read_bytes()).hexdigest();hashes[parser_name]=parser_digest
        if runtime.get('choice_parser_sha256')!=parser_digest or type(runtime.get('thinking')) is not bool:return False
        if 'thinking' in d and d['thinking']!=runtime['thinking']:return False
        if runtime['model']!=d['checkpoint']['model'] or runtime['revision']!=d['checkpoint']['revision']:return False
        if len(calls)!=len(trace):return False
        for call,row in zip(calls,trace):
            value=json.loads(call['text']);menu=json.loads(row['prompt'].rsplit('\n',1)[-1])['choices']
            if call['text']!=row['inference']['text'] or menu[str(value['choice'])]!=row['command']:return False
            if row['model_revision']!=runtime['revision']:return False
        images=[]
        for row in trace:
            views=row.get('images') or [row]
            if not 1<=len(views)<=4:return False
            digests=[]
            for view in views:
                name=base+'world-0/'+view['image'];digest=hashlib.sha256((root/name).read_bytes()).hexdigest();hashes[name]=digest
                if digest!=view['image_sha256']:return False
                digests.append(digest)
            images.append(digests)
        return (d.get('status')=='passed' and d.get('owned_services_stopped') is True and diagnostic_audit(physical)['status']=='passed' and
            any(r['command']['action']=='repair_measurement' for r in trace) and len(calls)==len(trace) and
            [c['image_sha256'] for c in calls]==images)
    gate('native_visual_mobile_recovery',visual,'Native Cosmos chooses diagnostic actions from actual images; reference routing; one authored case does not establish general visual competence')
    return dict(status='passed' if all(c['status']=='passed' for c in checks) else 'open_gates',checks=checks,input_sha256=hashes,visual_run=visual_run,scope=__doc__,audit_source_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest())
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);p.add_argument('--visual-run',default='mobile-visual-diagnostic-003');a=p.parse_args();r=audit(visual_run=a.visual_run);a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(r,indent=2)+'\n');print(r['status'],r['checks']);sys.exit(r['status']!='passed')

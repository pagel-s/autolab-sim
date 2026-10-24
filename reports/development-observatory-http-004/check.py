"""Actual read-only HTTP/source validation of the existing owned8809 service."""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import sys
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent
checks = []
def check(name, value):
    checks.append({'name': name, 'passed': bool(value)})
def sha(raw): return hashlib.sha256(raw).hexdigest()
def read(path): return json.loads((ROOT/path).read_bytes())
def get(path, expected=200, method='GET', headers=None):
    request = Request('http://127.0.0.1:8809'+path, method=method, headers=headers or {})
    try:
        with urlopen(request, timeout=15) as response:
            status, body, actual_headers = response.status, response.read(), dict(response.headers)
    except HTTPError as exc:
        status, body, actual_headers = exc.code, exc.read(), dict(exc.headers)
    check(method+' '+path+' status', status == expected)
    check(method+' '+path+' no-store', actual_headers.get('Cache-Control') == 'no-store')
    check(method+' '+path+' nosniff', actual_headers.get('X-Content-Type-Options') == 'nosniff')
    return body

started = datetime.now(timezone.utc).isoformat()
service = read('reports/development-observatory-service-004/service.json')
for relative, expected in service['source_sha256'].items():
    check('current service source '+relative, sha((ROOT/relative).read_bytes()) == expected)
for path, relative in [('/', 'viewer/observatory-v3.html'),('/observatory-v3.css','viewer/observatory-v3.css'),('/observatory-v3.js','viewer/observatory-v3.js')]:
    check('actual asset bytes '+path, get(path) == (ROOT/relative).read_bytes())
body = get('/api/evidence'); data = json.loads(body)
(OUT/'actual-evidence.json').write_bytes(body)
actor_pointer=next(p for p in data['sources'] if p['id']=='biology')
actor_raw=(ROOT/actor_pointer['path']).read_bytes()
check('exact displayed actor bytes retained',sha(actor_raw)==actor_pointer['sha256'])
(OUT/'displayed-actor.json').write_bytes(actor_raw)
actor=json.loads(actor_raw)
last=actor['decisions'][-1]
observed=last.get('step',{}).get('observation',last.get('observation'))
public=json.loads(observed['public_json']) if 'public_json' in observed else observed
coverage=data['biology']['evidence_state']
check('observed conditioning coverage',coverage['contexts'][0]['context']==public['conditioning_context'] and coverage['contexts'][0]['recipe_count']==len(public['conditioning_observations']['recipes']))
for row in coverage['contexts'][1:]:
 source=public['acquired_target_observations'][row['context']]
 check('actual target recipe count '+row['context'],row['recipe_count']==len(source['recipes']))
 check('actual target control availability '+row['context'],(row['controls']=='not_acquired')==(source['controls'] is None))
check('budget unit and deltas exact',coverage['budget']==public['budget'])
check('unknown independent replicates preserved',coverage['evidence_units']['independent_lysate_replicates'] is public['evidence_units']['independent_lysate_replicates'])
check('no policy or ranking added',coverage['advice'] is None and coverage['rankings'] is None)
check('read only', data['read_only'] is True)
check('exact displayed software168', data['software'] == {'status':'passed','tests':1271,'source_stable':True})
check('actual CPU four steps', data['physics']['actual_steps'] == 4)
check('diagnostic binding', data['physics']['independent_review_bound'] is True)
check('qualification held false', all(data['physics'][k] is False for k in ('force_qualified','profile_qualified','full_lab_qualified')))
check('nine driven iterations', len(data['physics']['samples']) == 9)
check('actual final micrometres', abs(data['physics']['samples'][-1]['update_um']-1.4356103932291474) < 0.00001)
check('actual generic unary actor calls', data['biology']['actual_calls']>=7)
check('new explicit receipt contract', data['schema_version']=='development-observatory-3')
check('first controls new evidence', data['biology']['decisions'][0]['effect']['kind']=='new_evidence')
check('actual refused recommendation visible', data['biology']['decisions'][1]['effect']['kind']=='refused')
check('actual analysis not labelled cached', data['biology']['decisions'][2]['effect']['kind']=='accepted_no_new_evidence')
check('actual explicit cached read', data['biology']['decisions'][3]['effect']['kind']=='cached')
check('first actual choice is PS control',data['biology']['decisions'][0]['command']=={'action':'acquire_controls','context':'PS'})
check('actual ledger source',any(s['path']=='reports/cfps-contract-agent-001/agent.json' for s in data['sources']))
check('unfinished audit flags unresolved',data['biology']['integrity'] is None and data['biology']['audit_bound_to_displayed_agent'] is False)
check('missing terminal audit explicit','biology_review' in data['missing'])
check('separate native reference', data['native_room']['url']=='http://127.0.0.1:8803/' and 'not the biology actor' in data['native_room']['scope'])
for pointer in data['sources']:
    check('actual input hash '+pointer['id'], sha((ROOT/pointer['path']).read_bytes()) == pointer['sha256'])
    if pointer['receipt_available']:
        raw = get('/api/receipt?'+urlencode({'id':pointer['id'],'sha':pointer['receipt_sha256']}))
        check('public projection digest '+pointer['id'], sha(raw)==pointer['receipt_sha256'])
        receipt=json.loads(raw)
        check('bounded projection '+pointer['id'], set(receipt)=={'schema_version','selected_alias','source_inputs','display'})
        for source in receipt['source_inputs']:
            check('projection original source '+source['id'], sha((ROOT/source['path']).read_bytes())==source['sha256'])
        get('/api/receipt?'+urlencode({'id':pointer['id'],'sha':'0'*64}),409)
    else:
        get('/api/receipt?'+urlencode({'id':pointer['id'],'sha':pointer['sha256']}),403)
get('/api/evidence',403,headers={'Host':'untrusted.example'})
get('/api/evidence',405,method='POST')
get('/../README.md',404)
get('/api/receipt?id=unknown&sha=0',404)
owner=read('reports/development-owned-qualification-142/preterminal-live-generations.json')
host=[]
def find(value):
    if isinstance(value,dict):
        if type(value.get('pid')) is int and type(value.get('start_ticks')) is int:
            yield value
        for item in value.values(): yield from find(item)
    elif isinstance(value,list):
        for item in value: yield from find(item)
seen=set()
for entry in find(owner):
    pid,ticks=entry['pid'],entry['start_ticks']
    if pid in seen: continue
    seen.add(pid)
    before=(Path('/proc')/str(pid)/'stat').read_text()
    argv=(Path('/proc')/str(pid)/'cmdline').read_bytes().split(b'\0')
    after=(Path('/proc')/str(pid)/'stat').read_text()
    actual=int(after.rsplit(')',1)[1].split()[19])
    first=int(before.rsplit(')',1)[1].split()[19])
    check('actual live generation '+str(pid), actual==first==ticks)
    host.append(dict(pid=pid,start_ticks=ticks,stat_before=before,stat_after=after,argv=[x.decode() for x in argv if x]))
check('actual service supervisor and child',len(host)==2)
report=dict(status='passed' if all(c['passed'] for c in checks) else 'failed',checks=checks,
    started_utc=started,finished_utc=datetime.now(timezone.utc).isoformat(),host=host,
    evidence_sha256=sha(body),test_source_sha256=sha(Path(__file__).read_bytes()),
    scope='Read-only existing8809 HTTP/source/ownership validation. Not a scientific or full-room qualification.')
(OUT/'assessment.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps({'status':report['status'],'checks':len(checks),'failed':[c['name'] for c in checks if not c['passed']]}))
sys.exit(0 if report['status']=='passed' else 1)

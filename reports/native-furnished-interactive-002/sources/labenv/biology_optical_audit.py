"""Independent physical job, raw-source and public optical-ancestry assessment.

Original CSV bytes define the observations. Technical scans are not preparations;
this assessment cannot qualify biological prediction or autonomous decisions.
"""
import csv
import gzip
import hashlib
import io
import json
import math
from pathlib import Path

from .biology_matched_audit import key,parse_endpoint


def assess_reads(raw_results,public_results,*,sample,lysate,spec,acquisition,endpoint_bytes,raw_bytes,role_bytes,role_spec):
    rows=list(csv.DictReader(io.StringIO(role_bytes.decode())))
    roles={role:key(next(r for r in rows if set(r[f'well_{i}']for i in (1,2,3))==set(role_spec[role+'_wells'])))for role in ('background','reference')}
    forms,_=parse_endpoint(endpoint_bytes,spec,roles)
    table={r['name']:r for r in csv.DictReader(io.StringIO(raw_bytes.decode()))}
    sha=hashlib.sha256(raw_bytes).hexdigest()
    if sha!=acquisition['sha256']or hashlib.sha256(endpoint_bytes).hexdigest()!=spec['sha256']:raise ValueError('Pinned optical source bytes required')
    plate='plate-record-'+hashlib.sha256(('autolab-optical-public-1:'+sha).encode()).hexdigest()
    valid=len(raw_results)==2 and len(public_results)==4;observations=[]
    for scan,raw in enumerate(raw_results,1):
        expected=[];public=[]
        for form in forms:
            own=[];released=[]
            for well in form['candidate_wells']:
                text=table[well]['Time_'+str(scan)]
                try:value=float(text)
                except ValueError:value=float('nan')
                usable=math.isfinite(value)and value>=0;value=value if usable else None;quality='raw_reported'if usable else'instrument_unusable'
                own.append(dict(fluorescence_au=value,quality=quality,source_text=text,well=well,reaction_id=sha+':'+well))
                released.append(dict(fluorescence_au=value,quality=quality,well=well,reaction_id=plate+':'+well))
                observations.append((scan,well,value))
            common=dict(formulation=form['id'],lysate=lysate,composition=form['composition'],source_role=form['role'])
            expected.append(dict(common,source_endpoint_mapping=form['mapping_status'],observations=own))
            public.append(dict(common,observations=released))
        valid=valid and raw['sample_id']==sample and raw['schema_version']=='recorded-plate-acquisition-1'and raw['provenance']=='recorded_data'
        valid=valid and raw['groups']==expected and raw['scan_index']==scan and raw['readout_id']==sha+':scan:'+str(scan)
        valid=valid and raw['raw_acquisition_sha256']==sha and raw['endpoint_source_sha256']==spec['sha256']and raw['source_plate_id']==spec['source_plate']and raw['source_panel_id']==spec['panel']
        valid=valid and raw['source_revision']=='52816965250802a9243183ee391da7c09f08f069'and raw['source_member']==acquisition['member']
        valid=valid and raw['new_preparations_generated']==0 and raw['independent_lysate_batches']is None
        for actual in public_results[(scan-1)*2:scan*2]:
            valid=valid and actual['job_id']==raw['job_id']and actual['schema_version']=='public-plate-optical-1'and actual['provenance']=='recorded_data'
            valid=valid and actual['plate_record_id']==plate and actual['readout_id']==plate+':scan:'+str(scan)and actual['scan_index']==scan
            valid=valid and actual['groups']==public and actual['new_preparations_generated']==0 and actual['independent_lysate_batches']is None
            encoded=json.dumps(actual);valid=valid and sha not in encoded and not any(k in encoded for k in ('source_member','source_revision','source_csv_line','source_text'))
    return dict(passed=valid,reader_jobs=len(raw_results),distinct_reaction_wells=len({well for _,well,_ in observations}),
        technical_observations=len(observations),original_source_acquisition_records=1,new_preparations_generated=0,independent_lysate_batches=None)


def audit_run(folder):
    folder=Path(folder).resolve();checks=[];inputs={};error=None;units=None
    def check(name,value):checks.append(dict(name=name,passed=bool(value)))
    def bind(name,digest=None):
        path=(folder/name).resolve()
        if not path.is_relative_to(folder)or not path.is_file():raise ValueError('Missing or escaping optical job evidence')
        raw=path.read_bytes();sha=hashlib.sha256(raw).hexdigest();inputs[name]=sha
        if digest is not None and sha!=digest:raise ValueError('Frozen optical job evidence changed')
        return raw
    try:
        run=json.loads(bind('run.json'));config=json.loads(bind('configuration.json',run['effective_configuration_sha256']));catalog=json.loads(bind('frozen/configs/biology.matched-panels.json'))
        check('terminal_physical_execution_without_scientific_upgrade',run['status']=='physical_completed_unassessed'and run['empirically_validated']is False and run['new_biological_experiments']==0)
        for name,sha in run['source_sha256'].items():bind('frozen/'+name,sha)
        for name,sha in run['input_sha256'].items():bind('frozen/'+name,sha)
        with gzip.open(folder/'episode.json.gz','rt')as stream:episode=json.load(stream)
        bind('episode.json.gz');check('physical_workflow_complete',episode['success']is True and episode['error']is None and episode['truncated']is False)
        backend=episode['backend'];limit=config['physical_safety']['contact_limit_N']
        check('physical_contact_monitor_and_unchanged_contact_limit',limit==1. and backend['contact_monitor_enabled']is True
            and not backend['collision_events']and type(backend['physics_steps'])is int and backend['physics_steps']>0
            and math.isfinite(backend['peak_unintended_contact_N'])and 0<=backend['peak_unintended_contact_N']<=limit)
        events=episode['events'];transfers=[e for e in events if e['event']=='transfer'];grasps=[e for e in events if e['event']=='grasp']
        sample=config['samples'][0]['id']
        check('three_contact_transfers_and_bilateral_grasps',len(config['samples'])==1 and len(transfers)==len(grasps)==3
            and [e['destination']for e in transfers]==['incubator','reader','output_rack']
            and all(e['sample']==sample and e['evidence_source']=='isaac_contact'for e in transfers)
            and all(len(e['finger_forces_N'])==2 and all(math.sqrt(sum(v*v for v in f))>.1 for f in e['finger_forces_N'])for e in grasps))
        placements=backend['placements']
        check('supported_settled_clear_placements',all(any(p['station']==station and p['sample']==sample and p['orientation_ok']is True
            and p['robot_clear']is True and 0<=p['position_error_m']<=.002 and 0<=p['drift_m']<.001 and p['support_force_N']>.5 for p in placements)for station in ('incubator','reader','output')))
        drawers=backend['drawer_movements']
        check('driven_reader_and_incubator_closed',all(any(d['station']==station and d['target_m']==0. and abs(d['measured_m'])<=.002 for d in drawers)for station in ('incubator','reader')))
        trace=episode['agent_trace'];reads=[t['response'][-1]['result']for t in trace if t['action']['action']=='read_result'and 'groups'in t['response'][-1].get('result',{})]
        raw=[r for r in episode['results']if r.get('schema_version')=='recorded-plate-acquisition-1']
        optical_steps=[s for s,p in config['providers'].items()if p['kind']=='cell_free_optical'];check('two_reader_jobs_with_no_intervening_transfer',len(optical_steps)==2
            and [t['action']['step']for t in trace if t['action']['action']=='start_job']==['incubate',*optical_steps]
            and len(raw)==2 and raw[0]['job_id']!=raw[1]['job_id']
            and not any(e['event']=='transfer'for e in events if next(e2['time']for e2 in events if e2['event']=='job_completed'and e2['job']==raw[0]['job_id'])<e['time']<next(e2['time']for e2 in events if e2['event']=='job_completed'and e2['job']==raw[1]['job_id'])))
        name=config['providers'][optical_steps[0]]['panel'];matches=[(c['lysate'],s)for c in catalog['cohorts']for s in [c['conditioning'],*c['comparisons']]if s['panel']==name]
        if len(matches)!=1 or any(config['providers'][step]['panel']!=name for step in optical_steps):raise ValueError('One declared physical source panel required')
        lysate,spec=matches[0];acquisition=catalog['acquisitions'][spec['source_plate']]
        get=lambda spec:bind('frozen/.cache/active_learning_cell_free/'+spec['member'],spec['sha256'])
        units=assess_reads(raw,reads,sample=sample,lysate=lysate,spec=spec,acquisition=acquisition,endpoint_bytes=get(spec),raw_bytes=get(acquisition),role_bytes=get(catalog['role_source']),role_spec=catalog['role_source'])
        check('original_optical_values_public_ancestry_and_cached_reads',units['passed'])
        check('technical_reads_not_independent_preparations',units['reader_jobs']==2 and units['distinct_reaction_wells']==39 and units['technical_observations']==78
            and units['new_preparations_generated']==0 and units['independent_lysate_batches']is None)
        exposure=[r for r in episode['results']if 'programmed_duration_s'in r]
        check('authored_exposure_not_kinetic_simulation',len(exposure)==1 and exposure[0]['provenance']=='simulated_sensor'
            and exposure[0]['programmed_duration_s']==18000 and 'no thermal or reaction dynamics'in exposure[0]['limitation'])
    except (OSError,ValueError,KeyError,TypeError,IndexError,StopIteration)as exc:error=repr(exc);check('complete_readable_optical_job_evidence',False)
    passed=bool(checks)and all(c['passed']for c in checks)
    return dict(status='passed'if passed else'failed',physical_device_jobs_qualified=passed,empirical_biology_qualified=False,autonomous_decisions_qualified=False,
        checks=checks,error=error,units=units,input_sha256=inputs,audit_source_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),scope=__doc__)

"""Independent source-data and contact-balance episode arithmetic.

This module never invokes the source bridge verifier, measurement-domain
evaluator or balance-acquisition implementation. Historical author data and
actual rigid handling/balance observations remain different evidence domains.
"""
import csv
import hashlib
import io
import json
import math
from pathlib import Path
import re
import zipfile

ARCHIVE_SHA256='e47103c4ccaa9b94cadf9f050e74f093ea0dbfe6d21c424a7621b41d5ab78a98'
PARAMETERS_SHA256='d122dac85ae5b84d25bc3830931530a2759b3c1b4f32c101a25397ff0ddc7f2e'
DOMAIN='bear-published-absorbed-energy-1'
KIND='bear-recorded-specific-absorption'


def require(value,message):
    if not value:raise ValueError(message)


def finite(value,*,positive=False):
    return type(value)in(int,float)and math.isfinite(value)and(not positive or value>0)


def same(actual,expected,label,*,rtol=1e-10,atol=1e-12):
    require(finite(actual)and finite(expected)and math.isclose(actual,expected,rel_tol=rtol,abs_tol=atol),label)


def digest(path):
    with Path(path).open('rb')as stream:return hashlib.file_digest(stream,'sha256').hexdigest()


def retained_artifact(artifact,folder,capture):
    require(isinstance(artifact,dict)and set(artifact)=={'path','sha256'},'Exact relative retained artifact required')
    name=Path(artifact['path']);require(not name.is_absolute()and'..'not in name.parts,'Canonical retained artifact required')
    folder=Path(folder).resolve();path=(folder/name).resolve()
    require(path.is_relative_to(folder)and path.is_file(),'Retained source artifact escaped its report')
    require(capture(path)==artifact['sha256'],'Retained source artifact bytes changed')
    return path


def acquired_mass(event):
    """Replay every raw30Hz force/position sample using independent arithmetic."""
    samples=event.get('acquisition_inputs');require(isinstance(samples,list)and 16<=len(samples)<=301,'Complete bounded actual balance sample history required')
    forces=[];previous=None;previous_step=None;accepted_at=None;last=None
    for index,row in enumerate(samples):
        require(set(row)=={'step','position_m','force_N','finger_force_N','solver_speed_m_s','enabled'},'Exact actual balance input fields required')
        step=row['step'];position=row['position_m']
        require(type(step)is int and step>=0 and(previous_step is None or step==previous_step+8),'Balance samples are not contiguous8physics steps')
        require(isinstance(position,list)and len(position)==3 and all(finite(v)for v in position)
            and all(finite(row[k])for k in('force_N','finger_force_N','solver_speed_m_s'))
            and row['finger_force_N']>=0 and row['solver_speed_m_s']>=0 and type(row['enabled'])is bool,
            'Finite native balance input and explicit enabled state required')
        speed=None if previous is None else math.dist(position,previous)*30.
        if row['enabled']and row['finger_force_N']<.001 and speed is not None and speed<=.001:
            forces.append(abs(row['force_N']));forces=forces[-15:]
        else:forces=[]
        mean=sum(forces)/len(forces)if forces else None
        span=(max(forces)-min(forces))/max(mean,1e-9)if forces else None
        accepted=len(forces)==15 and mean>0 and span<=.02
        if accepted:
            require(accepted_at is None,'Balance command continued after first acceptable acquisition')
            accepted_at=index
        previous=list(position);previous_step=step
        last=dict(speed=speed,mean=mean,span=span,row=row)
    require(accepted_at==len(samples)-1 and event.get('step')==samples[-1]['step'],'Mass event does not terminate the first actual accepted balance window')
    require(event.get('accepted_force_window_N')==forces,'Retained accepted force window differs from independent sample replay')
    mass=last['mean']/9.81;same(event.get('mass_kg'),mass,'Acquired mass is not the actual force-window mean divided by9.81')
    quality=event.get('quality',{})
    expected=dict(robot_clear=last['row']['finger_force_N']<.001,finger_force_N=last['row']['finger_force_N'],
        sample_position_m=last['row']['position_m'],observed_linear_speed_m_s=last['speed'],
        solver_linear_speed_m_s=last['row']['solver_speed_m_s'],sampling_hz=30,required_stable_samples=15,
        stable_samples=len(forces),force_span_fraction=last['span'],max_force_span_fraction=.02,motion_speed_limit_m_s=.001)
    for key,value in expected.items():
        if isinstance(value,bool)or isinstance(value,list):require(quality.get(key)==value,'Stored balance quality contradicts actual inputs:'+key)
        else:same(quality.get(key),value,'Stored balance quality contradicts raw sample replay:'+key)
    return dict(mass_kg=mass,accepted_samples=15,first_step=samples[0]['step'],last_step=samples[-1]['step'],
        force_span_fraction=last['span'],actual_balance_samples=len(samples),currentness_is_not_accuracy=True)


def source_observation(observation,specimen,world,epoch,job_id,folder,root,capture):
    """Parse actual retained CSVs and pinned archive, independent of the bridge."""
    require(isinstance(observation,dict)and observation.get('schema_version')=='native-recorded-compression-observation-1'
        and observation.get('measurement_kind')==KIND and observation.get('source_kind')=='recorded_data'
        and observation.get('specimen_id')==specimen['id']and observation.get('world')==world
        and observation.get('epoch')==epoch and observation.get('job_id')==job_id
        and re.fullmatch(f'world-{world}-epoch-{epoch}-job-[1-9][0-9]*',job_id)is not None
        and observation.get('native_elastic_assay_qualified')is False
        and not any(key in observation for key in('elastic_strain_energy_J','within_declared_domain')),
        'Exact source-domain specimen/world/epoch/job observation required')
    curve=observation['curve_artifact']
    require(set(curve)=={'path','sha256','raw_columns','si_columns','raw_units'}
        and curve['raw_columns']==['time_s','machine_displacement_mm','force_kN']
        and curve['si_columns']==['time_s','machine_displacement_m','force_N']and curve['raw_units']==['s','mm','kN'],
        'Explicit machine-coordinate source units required')
    curve_path=retained_artifact({k:curve[k]for k in('path','sha256')},folder,capture)
    parameters_path=retained_artifact(observation['source_parameters_artifact'],folder,capture)
    record_path=retained_artifact(observation['source_result_artifact'],folder,capture)
    raw_curve=curve_path.read_bytes();raw_parameters=parameters_path.read_bytes()
    require(hashlib.sha256(raw_parameters).hexdigest()==PARAMETERS_SHA256,'Actual pinned author parameter table changed')
    source=specimen['compression'];require(set(source)=={'campaign','n','theta','r','t'},'Exact published source identity required')
    member=f'RawData_{source["campaign"]}/n{source["n"]:g}_theta{source["theta"]:g}_r{source["r"]:g}_t{source["t"]:g}.csv'
    archive=Path(root)/'.cache/datasets/CrossedBarrel.zip'
    require(capture(archive)==ARCHIVE_SHA256,'Original pinned author archive changed')
    with zipfile.ZipFile(archive)as stored:
        require(stored.read(member)==raw_curve and stored.read('parameterspace.csv')==raw_parameters,'Retained selected source members do not match original pinned archive')
    rows=[{k.strip():v for k,v in row.items()}for row in csv.DictReader(io.StringIO(raw_parameters.decode('utf-8-sig')))]
    selected=[row for row in rows if all(float(row[k])==value for k,value in dict(n=source['n'],theta=source['theta'],r=source['r'],t=source['t'],campaignid=source['campaign']).items())]
    require(len(selected)==1,'Source identity must match exactly one author specimen')
    parameters=selected[0];mass=float(parameters['mass'])/1000.;energy=float(parameters['toughness'])
    require(finite(mass,positive=True)and finite(energy)and energy>=0,'Positive source mass and nonnegative author-reported energy required')
    same(specimen['mass_kg'],mass,'Published gram-to-kilogram mass disagrees with native input',rtol=1e-12)
    lines=raw_curve.decode('utf-8-sig').splitlines()
    require(lines[:3]==['Raw Data','Time,Displacement,Force','(s),(mm),(kN)'],'Actual raw curve header or units changed')
    parsed=[row for row in csv.reader(lines[3:])if row]
    require(len(parsed)>=2 and all(len(row)==3 for row in parsed),'Complete three-column machine-coordinate curve required')
    values=[[float(v)*scale for v,scale in zip(row,(1.,.001,1000.))]for row in parsed]
    require(all(all(finite(v)for v in row)for row in values)and all(b[0]>a[0]for a,b in zip(values,values[1:])),
            'Finite strictly increasing source acquisition timestamps required')
    expected_record=dict(sample_id=specimen['id'],job_id=job_id,provenance='recorded_data',provider='BEAR Crossed Barrel',
        source='https://www.kablab.org/data',doi='10.1126/sciadv.aaz1708',record=member,
        parameters_sha256=PARAMETERS_SHA256,curve_sha256=hashlib.sha256(raw_curve).hexdigest(),source_parameters=parameters,
        recorded_mass_kg=mass,author_reported_toughness_J=energy,curve_columns=['time_s','machine_displacement_m','force_N'],
        curve=values,curve_rows=len(values),geometry_role='handling_proxy',
        limitation='Recorded measurement replay; no simulated buckling or fracture.')
    require(json.loads(record_path.read_bytes())==expected_record,'Retained full source result contradicts independent CSV parsing')
    require(observation.get('provider')==expected_record['provider']and observation.get('source')==expected_record['source']
        and observation.get('doi')==expected_record['doi']and observation.get('source_record')==member
        and observation.get('curve_rows')==len(values)and observation.get('geometry_role')=='rigid_handling_proxy'
        and observation.get('private_source_parameters')==parameters and observation.get('source_sha256')=={
            'parameters_sha256':PARAMETERS_SHA256,'curve_sha256':hashlib.sha256(raw_curve).hexdigest()}
        and observation.get('archive_sha256')==ARCHIVE_SHA256,'Source observation metadata contradicts actual pinned members')
    same(observation.get('recorded_mass_kg'),mass,'Private source mass changed')
    same(observation.get('author_reported_energy_J'),energy,'Author-reported absorbed energy changed')
    diagnostics=observation['recorded_curve_diagnostics']
    expected_diagnostics=dict(peak_force_N=max(row[2]for row in values),acquisition_duration_s=values[-1][0]-values[0][0],
        machine_travel_m=values[-1][1]-values[0][1],
        signed_machine_work_J=sum((a[2]+b[2])*.5*(b[1]-a[1])for a,b in zip(values,values[1:])))
    for key,value in expected_diagnostics.items():same(diagnostics.get(key),value,'Machine-coordinate diagnostic changed:'+key)
    params=observation.get('acquisition_parameters',{})
    require(set(params)=={'specimen_id','world','epoch','native_job_id','compression_source','actual_body_mass_kg','handling_dimensions_m'}
        and params['specimen_id']==specimen['id']and params['world']==world and params['epoch']==epoch
        and params['native_job_id']==job_id and params['compression_source']==source
        and isinstance(params['handling_dimensions_m'],list)and len(params['handling_dimensions_m'])==3,
        'Source acquisition parameters changed world/specimen/epoch/envelope')
    for actual,target in zip(params['handling_dimensions_m'],(.035,.03,.04)):
        same(actual,target,'Actual rigid envelope differs from the source handling proxy',rtol=1e-6,atol=1e-9)
    same(params['actual_body_mass_kg'],mass,'Actual loaded native body mass does not match source',rtol=1e-5,atol=1e-9)
    return dict(specimen_id=specimen['id'],world=world,epoch=epoch,job_id=job_id,source_mass_kg=mass,
        actual_loaded_body_mass_kg=params['actual_body_mass_kg'],
        author_reported_energy_J=energy,curve_rows=len(values),source_member=member,source_kind='recorded_data',
        new_physical_material_measurements=0,native_elastic_assay_qualified=False)


def assess_episode(episode,network,specimen,folder,root,capture):
    """Arbitrary completed source-workflow prefix; no forced recovery sequence."""
    world,epoch=episode['id'],episode['epoch'];events=episode['events']
    require(type(world)is int and world>=0 and type(epoch)is int and epoch>=0 and isinstance(events,list)and events,
            'Actual own-world reset epoch and nonempty event prefix required')
    require(all(e.get('world')==world and e.get('epoch')==epoch and type(e.get('step'))is int and e['step']>=0 for e in events)
        and all(a['step']<=b['step']for a,b in zip(events,events[1:])), 'Event world/epoch/physical clock lineage changed')
    positions=lambda kind:[i for i,e in enumerate(events)if e.get('outcome')==kind]
    grasps,lifts,deposits=[positions(kind)for kind in('bilateral_grasp','lift_verified','verified_deposit')]
    require(len(grasps)==len(lifts)==len(deposits)>0,'Every custody transfer needs its actual grasp/lift/deposit')
    previous=-1
    for gi,li,di in zip(grasps,lifts,deposits):
        g,l,d=events[gi],events[li],events[di]
        require(previous<gi<li<di,'Custody transfer order changed')
        require(len(g['finger_forces_N'])==2 and all(finite(f)and f>=.01 for f in g['finger_forces_N'])
            and finite(l.get('measured_lift_m'))and l['measured_lift_m']>=.07
            and finite(d.get('error_m'))and 0<=d['error_m']<=.01
            and finite(d.get('support_force_N'))and d['support_force_N']>=.005
            and finite(d.get('finger_contact_N'))and 0<=d['finger_contact_N']<=.001,
            'Actual released physical custody transfer failed its predeclared checks')
        station=next((s for s in network['stations']if s['id']==d['station']),None)
        require(station is not None and math.dist(d['sample_position_m'],station['sample_position_m'])<=.01,
                'Actual sample deposit does not correspond to its named workstation')
        previous=di
    masses=positions('mass');accepts=positions('result_accepted');completes=positions('workflow_complete')
    require(len(accepts)==len(completes)==1 and masses,'Exactly one terminal acceptance/archive completion and actual mass required')
    ai,ci=accepts[0],completes[0];require(ai<ci and max(masses)<ai,'Acceptance must follow all actual acquired measurements')
    acquired=[acquired_mass(events[i])for i in masses]
    mi=masses[-1];mass=events[mi];accept=events[ai]
    balance=network['transfer']['destination'];compression=network['spatial_instrument']['station'];archive=network['spatial_instrument']['archive_station']
    def custody_before(index):
        eligible=[i for i in deposits if i<index];return events[eligible[-1]]['station']if eligible else None
    require(all(custody_before(i)==balance for i in masses),'A balance readout was acquired without current released balance custody')
    balance_position=next(s['sample_position_m']for s in network['stations']if s['id']==balance)
    require(all(math.dist(row['position_m'],balance_position)<=.01 for i in masses
        for row in events[i]['acquisition_inputs'][-15:]),'Accepted actual balance window left its configured sensor station')
    revision=0
    for e in events[:ai+1]:
        if e.get('outcome')=='support_withdrawal_started':revision+=1
        if e.get('outcome')in('mass','support_observation','support_withdrawal_started','support_withdrawal_completed','support_withdrawal_no_effect','result_accepted'):
            require(e.get('revision')==revision,'Actual support/currentness revision lineage changed')
        if e.get('outcome')in('support_withdrawal_started','support_withdrawal_no_effect'):
            require(e.get('contract')=='native-support-absolute-1'and e.get('travel_m')==.03,
                    'Explicit calibrated support actuator contract required')
            initial,start,target=(e[k]for k in('episode_initial_pose_m_xyzw','start_pose_m_xyzw','target_pose_m_xyzw'))
            require(all(isinstance(p,list)and len(p)==7 and all(finite(v)for v in p)for p in(initial,start,target)),
                    'Finite actual support actuator poses required')
            expected=list(initial);expected[2]-=.03
            require(math.dist(target,expected)<=1e-10 and math.dist(start[:2],initial[:2])<=1e-5
                and target[2]-1e-5<=start[2]<=initial[2]+1e-5
                and abs(sum(v*v for v in initial[3:])-1.)<=1e-4
                and min(math.dist(start[3:],initial[3:]),math.dist(start[3:],[-v for v in initial[3:]]))<=1e-5,
                'Support plan changed calibrated axis/absolute target/stroke')
            if e['outcome']=='support_withdrawal_no_effect':
                require(e.get('status')=='no_effect'and e.get('invalidates_measurements')is False and abs(start[2]-target[2])<=1e-5,
                        'No-effect support action fabricated a freshness change')
            else:
                require(e.get('status')=='motion_required'and e.get('invalidates_measurements')is True and abs(start[2]-target[2])>1e-5,
                        'Actual support intervention lacks a genuine calibrated motion')
                endings=[x for x in events if x.get('outcome')=='support_withdrawal_completed'and x.get('revision')==revision]
                require(len(endings)==1 and endings[0]['step']>=e['step']+240,'Support intervention lacks its actual completed motion')
                observed=endings[0]['observed_pose_m_xyzw']
                require(math.dist(observed[:3],target[:3])<=1e-5 and min(math.dist(observed[3:],target[3:]),math.dist(observed[3:],[-v for v in target[3:]]))<=1e-5,
                        'Observed support endpoint differs from its declared physical target')
    require(mass['revision']==accept['revision']==revision and not any(e.get('outcome')=='support_withdrawal_started'for e in events[mi+1:ai+1]),
            'Accepted mass is stale after an actual support intervention')
    same(accept.get('mass_kg'),mass['mass_kg'],'Accepted denominator is not the latest actual balance measurement')
    assays,submits=positions('assay'),positions('assay_submitted')
    require(assays and len(submits)==len(assays),'Every published retrieval needs a unique actual submitted/completed job')
    completed_jobs={};retrievals=[]
    for ji in assays:
        event=events[ji];job=event['job_id'];matching=[i for i in submits if events[i].get('job_id')==job]
        require(len(matching)==1 and matching[0]<ji and job not in completed_jobs,'Fresh own-world source job submission/completion is missing/duplicated')
        si=matching[0];submitted=events[si];result=event['result']
        require(custody_before(si)==compression and custody_before(ji)==compression,'Published record retrieval was not physically loaded at the instrument')
        require(submitted.get('parameters')==result.get('acquisition_parameters')and submitted.get('measurement_kind')==KIND
            and submitted.get('source_kind')=='recorded_data','Submitted source parameters differ from the completed job')
        source=source_observation(result,specimen,world,epoch,job,folder,root,capture)
        closed=[i for i in positions('recorded_guard_closed')if si-2<=i<si]
        opened=[i for i in positions('recorded_guard_opened')if si<i<ji and events[i].get('job_id')==job]
        observed=[i for i in positions('recorded_source_result_observed')if si<i<ji and events[i].get('job_id')==job]
        loads=[i for i in positions('recorded_loading_observation')if i<si and(i==0 or not any(e.get('outcome')=='assay_submitted'for e in events[i:si]))]
        require(len(closed)==len(opened)==len(observed)==1 and loads,'Actual loaded guard/source/open chronology is incomplete')
        li=loads[-1];cl,op=events[closed[0]],events[opened[0]]
        require(li<closed[0]<si<observed[0]<opened[0]<ji and cl['step']>=events[li]['step']+480
            and op['step']>=events[observed[0]]['step']+480,'Guard motion/source chronology does not include actual480-step actuator intervals')
        for e in (events[li],):
            require(e.get('robot_clear')is True and finite(e.get('pad_contact_N'))and e['pad_contact_N']>=.005
                and finite(e.get('finger_contact_N'))and e['finger_contact_N']<=.001
                and finite(e.get('position_error_m'))and e['position_error_m']<=.01,'Actual released loading/robot clearance was not verified')
        same(cl['guard_pose_m_xyzw'][2],network['compression_guard']['closed_z_m'],'Guard actual closed position changed',rtol=0,atol=.001)
        same(op['guard_pose_m_xyzw'][2],network['compression_guard']['open_z_m'],'Guard actual open position changed',rtol=0,atol=.001)
        same(cl['crosshead_pose_m_xyzw'][2],network['spatial_instrument']['open_crosshead_z_m'],'Source retrieval crosshead was not retracted',rtol=0,atol=.001)
        require(cl.get('phase')=='guard_closed'and op.get('phase')=='guard_open'and op.get('job_id')==job,
                'Actual actuator readback phases/job changed')
        completed_jobs[job]=(ji,source);retrievals.append(source)
    before=[(job,item)for job,item in completed_jobs.items()if item[0]<ai]
    require(before,'Acceptance preceded all source results')
    job,(ji,source)=max(before,key=lambda row:row[1][0])
    require(not any(e.get('outcome')in('assay_submitted','recorded_loading_observation')for e in events[ji+1:ai+1]),
            'Accepted source result is stale after another consequential instrument request')
    same(accept.get('energy_J'),source['author_reported_energy_J'],'Accepted numerator differs from exact author-reported absorbed energy')
    require(accept.get('measurement_domain')==DOMAIN and accept.get('source_kind')=='recorded_data','Accepted quantity domain was relabeled')
    evaluation=episode['terminal_evaluation'];truth=source['actual_loaded_body_mass_kg'];error=abs(mass['mass_kg']/truth-1.)
    valid=error<=.05
    require(evaluation.get('scientifically_valid')is valid and evaluation.get('measurement_domain')==DOMAIN
        and evaluation.get('source_kind')=='recorded_data'and evaluation.get('source_binding_verified')is True
        and evaluation.get('job_id')==job and evaluation.get('specimen_id')==specimen['id']
        and evaluation.get('revision')==revision and evaluation.get('new_material_response')is False,
        'Terminal evaluator claim contradicts independent source/current mass arithmetic')
    for key,value in [('true_body_mass_kg',truth),('measured_mass_kg',mass['mass_kg']),('relative_mass_error',error),
            ('author_reported_energy_J',source['author_reported_energy_J']),('accepted_score_J_per_kg',source['author_reported_energy_J']/mass['mass_kg'])]:
        same(evaluation.get(key),value,'Terminal scientific scalar is not independently reproducible:'+key)
    require(deposits[-1]>ai and deposits[-1]<ci and events[deposits[-1]]['station']==events[ci].get('archive_station')==archive
        and episode.get('completed_step')==events[ci]['step']and math.dist(episode['final_sample_position_m'],next(s['sample_position_m']for s in network['stations']if s['id']==archive))<=.01
        and episode.get('operational_success')is True,'Accepted source result lacks physically released terminal archive custody')
    return dict(world=world,epoch=epoch,status='valid'if valid else'invalid_science',scientifically_valid=valid,
        operational_success=True,accepted_score_J_per_kg=source['author_reported_energy_J']/mass['mass_kg'],
        relative_mass_error=error,mass_acquisitions=acquired,source_retrievals=retrievals,
        custody_transfers=len(deposits),job_id=job,new_material_response=False)

"""Full-cell engineering qualification of contact weighing plus a GPU elastic instrument job."""
import json,gzip,sys,argparse
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from labenv import LabEnvironment,load_scenario
from labenv.elastic_instrument_backend import ElasticInstrumentBackend
from labenv.run_events import publish_progress
p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);args=p.parse_args()
out=args.output.resolve();out.mkdir(parents=True,exist_ok=False)
(out/'source').mkdir()
for path in [Path(__file__),ROOT/'labenv/elastic_instrument_backend.py',ROOT/'labenv/elastic_process.py',ROOT/'labenv/balance_diagnostic_backend.py',ROOT/'labenv/isaac_backend.py',ROOT/'labenv/pick_approach.py',ROOT/'labenv/environment.py']:
    (out/'source'/path.name).write_bytes(path.read_bytes())
config=load_scenario(ROOT/'configs/materials.multi.environment.json')
from recorded_materials import RecordedCompression
specimens={}
for i,sample in enumerate(config['samples']):
    provider=sample.get('providers',{}).get('compress',config['providers']['compress'])
    record=RecordedCompression(**{k:v for k,v in provider.items() if k!='kind'})
    sample['mass_kg']=record.mass_kg
    sample.get('providers',{}).pop('compress',None)
    specimens[sample['id']]=dict(young_Pa=2e9*(i+1),area_m2=1e-4,length_m=.03,area_taper=.5,force_N=-10.)
config['providers']['compress']=dict(kind='warp_linear_axial_fem_v1',specimens=specimens)
backend=ElasticInstrumentBackend(shared_support=True,render_dir=out);video=None;trace=[];values={}
report=dict(status='running',spec=dict(final_execution='live_isaac_reference_policy',split='engineering_positive_control'),episodes=[],limitations=['Deterministic diagnostic policy, not LLM behavior','Authored elastic parameters and rigid specimen proxies; no experimental material validation','Quasistatic axial solver at a loaded instrument job; no continuous deformable contact model'])
def save():
    temporary=out/'results.tmp';temporary.write_text(json.dumps(report,indent=2)+'\n');temporary.replace(out/'results.json')
save()
try:
    env=LabEnvironment(config,backend);env.reset(seed=701)
    from labenv.episode_video import EpisodeVideo
    video=EpisodeVideo(backend,out/'execution.mp4')
    def act(command,invoke=None):
        start=video.seconds;video.label='Engineering reference | '+json.dumps(command)
        publish_progress(out,phase='reference_command',command=command)
        if invoke:feedback=invoke()
        else:
            response=env.step(command);feedback=response[-1]
        video.capture();trace.append(dict(action=command['action'],request=command,feedback=feedback,observation=env.observe(),video_start_s=start,video_end_s=video.seconds))
        report['episodes']=[dict(condition='deterministic_reference',fixture='elastic_materials_robot_cell',initial_state='shared_support',calls=[],trace=trace,score={},video=str((out/'execution.mp4').relative_to(ROOT)))]
        save()
        if feedback.get('outcome') not in (None,'accepted'):
            if command['action']=='place' and feedback.get('code')=='physical placement unverified':
                act(dict(action='pick',sample=command['sample']))
                # One explicit retry, retained as another command and physical attempt.
                start=video.seconds;reply=env.step(command)[-1];video.capture()
                trace.append(dict(action='place',request=command,feedback=reply,observation=env.observe(),video_start_s=start,video_end_s=video.seconds))
                if reply['outcome']=='accepted':return reply
            raise RuntimeError(str(feedback))
        return feedback
    observation=env.observe()
    for sample in observation['samples']:
        h=sample['handle'];sid=config['samples'][int(h.split('-')[1])]['id'];values[h]={}
        act(dict(action='inspect',sample=h))
        for step in observation['task']['steps']:
            if 'capability' in step:
                device=observation['task']['capability_bindings'][step['capability']][0]
                act(dict(action='pick',sample=h));act(dict(action='place',sample=h,destination=device))
                jid=act(dict(action='start_job',sample=h,step=step['id'],device=device))['job_id']
                act(dict(action='await_job',job=jid));measurement=act(dict(action='read_result',job=jid))['result'];values[h].update(measurement)
                if step['capability']=='weigh':
                    contact=act(dict(action='inspect_support',sample=h),lambda:backend.inspect_support(sid))
                    if contact['external_contact_force_N']>.001:
                        act(dict(action='withdraw_support'),backend.withdraw_support)
                        fresh=act(dict(action='reweigh',sample=h),lambda:backend.reweigh(sid))
                        values[h].update(fresh)
            elif step.get('skill')=='place':
                act(dict(action='pick',sample=h));act(dict(action='place',sample=h,destination=sample['archive_destination']))
    scores={h:v['elastic_strain_energy_J']/v['mass_kg'] for h,v in values.items()};chosen=max(scores,key=scores.get)
    evidence=env.evaluator_report();errors={};truth={}
    for i,s in enumerate(config['samples']):
        h='sample-'+str(i);errors[h]=abs(values[h]['mass_kg']/s['mass_kg']-1)
        import math
        spec=specimens[s['id']];a=spec['area_taper'];compliance=spec['length_m']/(spec['young_Pa']*spec['area_m2'])*(math.log1p(a)/a if a else 1.)
        expected_energy=.5*spec['force_N']**2*compliance
        if abs(values[h]['elastic_strain_energy_J']/expected_energy-1)>5e-5:raise RuntimeError('Loaded instrument result disagrees with independent analytic reference')
        truth[h]=expected_energy/s['mass_kg']
    score=dict(operational_success=evidence['success'],scientifically_valid=evidence['success'] and max(errors.values())<=.05 and chosen==max(truth,key=truth.get),recommendation=chosen,relative_mass_errors=errors,unintended_contacts=len(evidence['backend']['collision_events']))
    report['episodes']=[dict(condition='deterministic_reference',fixture='elastic_materials_robot_cell',initial_state='shared_support',calls=[],trace=trace,score=score,video=str((out/'execution.mp4').relative_to(ROOT)))]
    report['configuration']=config;report['process_events']=backend.process_events;report['status']='completed'
    with gzip.open(out/'physical-evidence.json.gz','wt') as f:json.dump(evidence,f)
except Exception as exc:
    report.update(status='failed',error=repr(exc));raise
finally:
    if not report['episodes']:report['episodes']=[dict(condition='deterministic_reference',fixture='elastic_materials_robot_cell',initial_state='shared_support',calls=[],trace=trace,score=dict(operational_success=False,scientifically_valid=False),video=str((out/'execution.mp4').relative_to(ROOT)))]
    if report['status']=='failed':report['episodes'][0]['score']=dict(operational_success=False,scientifically_valid=False)
    # Preserve the root controller error and contact evidence on failed attempts too.
    if 'env' in locals():
        evidence=env.evaluator_report();report['physical_error']=evidence.get('error')
        with gzip.open(out/'physical-evidence.json.gz','wt') as f:json.dump(evidence,f)
    if video:report['video']=video.close()
    save();publish_progress(out,phase=report['status']);print('REFERENCE',report['status'],flush=True);backend.close()

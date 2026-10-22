"""Verify existing endpoint sampling and characterize independent source plates.

This CPU-only study does not execute a physical preparation or validate a kinetic
model. It preserves failed predictive coverage and does not upgrade the existing
unvalidated provider's provenance.
"""
import argparse
from datetime import datetime,timezone
import gzip
import hashlib
import json
from pathlib import Path
import platform
from statistics import mean
import sys

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT));sys.path.insert(0,str(ROOT/'scripts'))


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',type=Path,required=True)
    p.add_argument('--config',type=Path,default=ROOT/'configs/biology.repeat.validation.json');a=p.parse_args()
    config=json.loads(a.config.read_text())
    from labenv.biology_repeat_validation import validate_config
    try:validate_config(config)
    except (ValueError,KeyError,TypeError) as exc:p.error(str(exc))
    out=a.output.resolve();out.mkdir(parents=True,exist_ok=False);(out/'config.json').write_bytes(a.config.read_bytes());snapshots=out/'sources';snapshots.mkdir()
    sources=[Path(__file__),ROOT/'labenv/biology_repeats.py',ROOT/'labenv/biology_repeat_validation.py',ROOT/'labenv/biology_repeat_audit.py',ROOT/'scripts/recorded_biology_controls.py',ROOT/'scripts/recorded_biology.py']
    for s in sources:(out/s.name).write_bytes(s.read_bytes())
    report=dict(status='running',scope=__doc__,started_utc=datetime.now(timezone.utc).isoformat(),python=platform.python_version(),empirically_validated=False,
        physical_execution=False,source_sha256={s.name:hashlib.sha256(s.read_bytes()).hexdigest() for s in sources})
    def save():
        temp=out/'study.tmp';temp.write_text(json.dumps(report,indent=2)+'\n');temp.replace(out/'study.json')
    def guard():
        if any(hashlib.sha256(s.read_bytes()).hexdigest()!=report['source_sha256'][s.name] for s in sources):raise RuntimeError('Sampling study sources changed during execution')
    save()
    try:
        for row,name in [(config['conditioning_source'],'conditioning.csv'),*[(r,r['plate']+'.csv') for r in config['heldout_sources']]]:
            path=(ROOT/'.cache/active_learning_cell_free'/row['member']).resolve()
            if not path.is_relative_to((ROOT/'.cache/active_learning_cell_free').resolve()):raise ValueError('Pinned source escaped source checkout')
            raw=path.read_bytes()
            if hashlib.sha256(raw).hexdigest()!=row['sha256']:raise ValueError('Pinned source CSV changed')
            (snapshots/name).write_bytes(raw)
        guard()
        from recorded_biology_controls import ControlledPlate
        from recorded_biology import REVISION
        from labenv.biology_repeats import SimulatedRepeatPlate
        from labenv.biology_repeat_validation import source_parameters,read_panel,predictive_panel
        if REVISION!=config['source_revision']:raise ValueError('Source revision mismatch')
        source=ControlledPlate(config['source_lysate']);conditioning=source.result('conditioning-source','recorded-source')
        (out/'conditioning-result.json').write_text(json.dumps(conditioning,indent=2)+'\n')
        parameters=source_parameters(conditioning,config['noise_floor_cv']);(out/'parameters.json').write_text(json.dumps(parameters,indent=2)+'\n')
        matrix=[];ids=[];rereads=[]
        with gzip.open(out/'simulated-readouts.jsonl.gz','wt') as stream:
            for i in range(config['simulated_preparations']):
                identity=f'validation-{config["seed"]}-{i}';ids.append(identity)
                preparation=SimulatedRepeatPlate(source,preparation_id=identity,seed=config['seed'],batch_cv=config['batch_cv'],noise_floor_cv=config['noise_floor_cv'])
                first=preparation.result('simulated-preparation','read-a');stream.write(json.dumps(first)+'\n')
                matrix.append([mean(v['fluorescence_au'] for v in row['readings']) for row in first['formulations']])
                if i<8:
                    second=preparation.result('simulated-preparation','read-b');rereads.append(dict(preparation_id=identity,first=first,second=second))
        (out/'matrix.json').write_text(json.dumps(dict(condition_order=[p['id'] for p in parameters],preparation_ids=ids,means_au=matrix))+'\n')
        (out/'rereads.json').write_text(json.dumps(rereads)+'\n')
        report['sampling_finished_utc']=datetime.now(timezone.utc).isoformat();save();guard()
        panels=[dict(plate=r['plate'],rows=read_panel((snapshots/(r['plate']+'.csv')).read_bytes(),r['sha256'])) for r in config['heldout_sources']]
        comparison=predictive_panel(matrix,parameters,panels,coverage=config['nominal_predictive_coverage'])
        (out/'predictive-panel.json').write_text(json.dumps(comparison,indent=2)+'\n')
        guard();report['status']='executed_unqualified'
    except BaseException as exc:report.update(status='failed',error=repr(exc));save();raise
    finally:report['finished_utc']=datetime.now(timezone.utc).isoformat();save()
    from labenv.biology_repeat_audit import write_audit
    result=write_audit(out);print('BIOLOGY SAMPLING',result['status'],'raw coverage',result.get('raw_predictive_coverage'),'normalized candidate coverage',result.get('normalized_candidate_coverage'),flush=True)
    if not result['numerical_verification_passed']:raise RuntimeError('Independent sampling verification failed')


if __name__=='__main__':main()

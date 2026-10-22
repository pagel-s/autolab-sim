"""Independently compare the recorded instrument API with native files.

This checks correspondence, not a live worker, new physics, scientific validity,
empirical fidelity or successful autonomous recovery. Stopped runs are valid
sources for explicitly recorded inspection.
"""
import argparse
import hashlib
import json
from pathlib import Path
import sys
from urllib.parse import urlencode
from urllib.request import urlopen

import numpy as np

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from labenv.room_pose_records import owned
from labenv.room_procedure_evidence import evidence_input


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--bundle',required=True)
    parser.add_argument('--port',type=int,default=8788);parser.add_argument('--output',type=Path,required=True);a=parser.parse_args()
    out=a.output.resolve();out.mkdir(parents=True,exist_ok=False);checks=[];inputs={};count=0;error=None
    def check(name,value):checks.append(dict(name=name,passed=bool(value)))
    def bind(path,expected=None):
        path=evidence_input(ROOT,str(Path(path).resolve().relative_to(ROOT)));raw=path.read_bytes();digest=hashlib.sha256(raw).hexdigest()
        if expected is not None and digest!=expected:raise ValueError('Changed original instrument evidence')
        inputs[str(path.relative_to(ROOT))]=digest;return raw
    def read(path,expected=None):return json.loads(bind(path,expected))
    def fetch(route,world,job=None):
        query=dict(bundle=a.bundle,world=world)
        if job is not None:query['job']=job
        with urlopen(f'http://127.0.0.1:{a.port}'+route+'?'+urlencode(query),timeout=30)as response:return json.load(response)
    try:
        folder=owned(ROOT/'reports'/a.bundle,ROOT/'reports');manifest=read(folder/'manifest.json');physical=owned(ROOT/manifest['physical_run'],ROOT/'reports')
        for name,digest in manifest['files_sha256'].items():bind(folder/name,digest)
        for name,digest in manifest['input_sha256'].items():bind(evidence_input(ROOT,name),digest)
        original=physical/('qualification.json'if(physical/'qualification.json').is_file()else'live.json')
        raw=original.read_bytes();(out/'native-report-snapshot.json').write_bytes(raw);report=read(out/'native-report-snapshot.json')
        for w in manifest['worlds']:
            i=w['world'];current=fetch('/api/room-live',i);(out/f'world-{i}-catalog.json').write_text(json.dumps(current)+'\n')
            jobs=[j for j in current['instrument_catalog']if j['ready']]
            check(f'world-{i}-actual_complete_capture_available',bool(jobs))
            if not jobs:continue
            selected=jobs[-1];data=fetch('/api/room-instrument',i,selected['job_id']);(out/f'world-{i}-inspection.json').write_text(json.dumps(data)+'\n');bind(out/f'world-{i}-inspection.json')
            count+=1;epoch=data['epoch'];job=data['job_id']
            check(f'world-{i}-own_recorded_scope',data['schema_version']=='recorded-native-instrument-1'and data['world']==i and epoch==current['epoch']and job==selected['job_id']
                and data['interpolation']is False and data['robot_poses_included']is False and data['scientific_success_inferred']is False)
            own=next((e for e in report.get('completed_episodes',[])if e['id']==i and e['epoch']==epoch),None)
            if own is None:own=next(e for e in report['worlds']if e['id']==i and e['epoch']==epoch)
            captures={c['frame']:c for c in own['spatial_camera_records']if c['job_id']==job}
            start=next(e for e in own['events']if e.get('outcome')=='spatial_process_started'and e['job_id']==job)
            submitted=next(e for e in own['events']if e.get('outcome')=='assay_submitted'and e['job_id']==job)
            outcomes=[e for e in own['events']if e.get('job_id')==job and e.get('outcome')in('assay','spatial_result_refused')]
            status='completed_acquisition'if outcomes and outcomes[-1]['outcome']=='assay'else'refused'if outcomes else'not_finalized'
            trace_path=owned(ROOT/data['trace'].lstrip('/'),physical);trace=read(trace_path,start['trace_sha256'])
            check(f'world-{i}-exact_native_job_and_topology',data['trace_sha256']==start['trace_sha256']and data['triangles']==trace['surface_triangles']and data['specimen_id']==trace['specimen_id']==submitted['parameters']['specimen_id']and data['operation_status']==status)
            check(f'world-{i}-six_original_snapshots',[s['frame']for s in data['snapshots']]==sorted(captures)==[0,21,27,32,48,60])
            cfg=w['network']['spatial_instrument'];port=next(s for s in w['network']['stations']if s['id']==cfg['station'])['sample_position_m']
            scene=read(folder/w['scene'],manifest['files_sha256'][w['scene']]);xy=scene['root_positions_m'][cfg['crosshead_prim']][:2]
            check(f'world-{i}-authored_crosshead_reference',data['crosshead_reference_xy_m']==xy)
            for s in data['snapshots']:
                c=captures[s['frame']];state=read(physical/c['state_path'],c['state_sha256']);frame=trace['frames'][s['frame']];image=owned(physical/c['path'],physical);image_raw=bind(image,c['image_sha256'])
                prefix=f'world-{i}-frame-{s["frame"]}'
                check(prefix+'-exact_raw_applied_mesh_and_actuator',s['points_m']==state['mesh_points_m']and s['crosshead_pose_m']==state['crosshead_pose_m']
                    and np.allclose(state['mesh_points_m'],np.asarray(frame['positions_m'])+[port[0],port[1],cfg['lower_surface_z_m']],rtol=0,atol=1e-6)
                    and np.allclose(state['crosshead_pose_m'],[*xy,cfg['lower_surface_z_m']+frame['upper_platen_center_m'][2]-cfg['upper_offset_z_m']],rtol=0,atol=1e-6))
                check(prefix+'-same_recorded_world_job_and_clock',state['world']==i and state['job_id']==job and state['frame']==s['frame']and s['step']==state['step']==c['step']and s['provider_time_s']==state['provider_time_s']==frame['time_s'])
                check(prefix+'-actual_solver_measurements',s['force_N']==frame['upper_reaction_N'][2]and s['height_m']==frame['height_m']and s['energy_J']==frame['energy_J'])
                check(prefix+'-original_matching_native_camera',s['image']=='/'+str(image.relative_to(ROOT))and s['image_sha256']==state['image_sha256']==c['image_sha256']and image_raw.startswith(b'\x89PNG\r\n\x1a\n'))
            for name,digest in data['input_sha256'].items():bind(ROOT/name,digest)
        check('actual_instrument_cases_not_only_empty_interface',count==manifest['num_worlds']and count>0)
    except (OSError,ValueError,KeyError,IndexError,TypeError,StopIteration)as exc:error=repr(exc);check('complete_instrument_observer_evidence',False)
    sources=[Path(__file__),*(ROOT/'labenv'/n for n in('room_instrument_observer.py','room_live_observer.py','room_pose_records.py','room_procedure_evidence.py','research_catalog.py')),*[ROOT/'viewer'/n for n in('room.js','room.html','room.css')]]
    for p in sources:(out/p.name).write_bytes(p.read_bytes())
    result=dict(status='passed'if checks and all(c['passed']for c in checks)else'failed',scope=__doc__,workflow_qualification_inferred=False,
        checks=checks,error=error,instrument_worlds_inspected=count,input_sha256=inputs,source_sha256={str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest()for p in sources})
    (out/'qualification.json').write_text(json.dumps(result,indent=2)+'\n');print('RECORDED INSTRUMENT OBSERVER',result['status'],len(checks),'checks;',count,'worlds',flush=True)
    return 0 if result['status']=='passed'else 1


if __name__=='__main__':raise SystemExit(main())

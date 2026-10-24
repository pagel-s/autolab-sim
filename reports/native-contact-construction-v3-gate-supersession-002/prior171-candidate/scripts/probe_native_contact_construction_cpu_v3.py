"""Actual CPU construction/readback only, zero time steps; never a material assay."""
import argparse
from datetime import datetime,timezone
import json
import os
from pathlib import Path
import sys
import time
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from labenv.owned_command import watch_parent
from labenv.contact_stationarity_cpu_assessment_v1 import clean_owned_exit
from labenv.contact_short_cycle_construction_v3 import build_model,capture_model,guard_readback
from scripts import probe_native_contact_short_cycle_cpu_v2 as previous

SOFTWARE_GATE=ROOT/'reports/software-qualification-171/qualification.json'
GEOMETRY='reports/native-contact-conditioning-cpu-001/alpha-0p25/actual-model.npz'
REFERENCE143='reports/native-contact-short-cycle-cpu-002/substeps-64-iterations-96/actual-model.npz'
REFERENCE143_Q='reports/native-contact-short-cycle-cpu-002/substeps-64-iterations-96/qualification.json'
INVALID143=(
 'reports/native-contact-short-cycle-cpu-v2-independent-assessment-001/qualification.json',
 'reports/native-contact-short-cycle-cpu-v2-independent-terminal-review-001/review.json',
 'reports/native-contact-short-cycle-cpu-v2-independent-terminal-review-001/postterminal-host.json',
 'reports/native-contact-short-cycle-cpu-v2-independent-terminal-review-001/postterminal-review.json',
 'reports/native-contact-short-cycle-cpu-002/qualification.json',REFERENCE143_Q,REFERENCE143)
GATES=(ROOT/'labenv/contact_short_cycle_audit_v3.py',ROOT/'scripts/assess_native_contact_short_cycle_cpu_v3.py',
 ROOT/'labenv/contact_short_cycle_audit_v1.py')
sha=previous.sha;save=previous.save;retain=previous.retain;verify_copies=previous.verify_copies


def source_snapshot(folder,*,sdk=False):
    sources=previous.source_snapshot(folder,sdk=sdk)
    sources.update(dict(retain(path,folder) for path in GATES))
    return sources


def freeze_inputs(output):
    pins,job=previous.freeze_inputs(output)
    binding,extra=previous.freeze_native_bootstrap(output,pins);pins.update(extra)
    pins.update(previous.freeze_failure141(output))
    for name in (*INVALID143,GEOMETRY):pins.update(dict([retain(ROOT/name,output/'frozen')]))
    frozen=output/'frozen'
    prior=json.loads((frozen/previous.BOOTSTRAP_CASE).read_text())
    old=json.loads((frozen/REFERENCE143_Q).read_text())
    if (prior['actual_model_artifact']['sha256']!=pins[GEOMETRY]
            or old['actual_model_artifact']['sha256']!=pins[REFERENCE143]
            or old['numerical_profile_qualified'] is not False):
        raise ValueError('Exact prior static geometry and invalid143 actual model must be bound')
    geometry=dict(path=GEOMETRY,sha256=pins[GEOMETRY],scope='Only static restpositions/topology are inputs; no old mass, motion, result or numerical qualification is inherited',
        reference_invalid143_path=REFERENCE143,reference_invalid143_sha256=pins[REFERENCE143])
    return pins,job,binding,geometry


def freeze_software_gate(output,sources,binding):
    previous.verify_native_bootstrap(output,binding)
    gate=json.loads(SOFTWARE_GATE.read_text())
    ordinary={name:value for name,value in sources.items() if Path(name).parts[0] in ('labenv','scripts','integrations')}
    outside={name:value for name,value in ordinary.items() if gate['source_sha256'].get(name)!=value}
    if (gate.get('status')!='passed' or any(gate.get(k)!=0 for k in ('failures','errors','skipped'))
            or gate.get('sources_unchanged_during_run') is not True
            or not clean_owned_exit(gate.get('supervision',{}))
            or set(outside)!={previous.BOOTSTRAP} or outside[previous.BOOTSTRAP]!=previous.BOOTSTRAP_SHA256):
        raise ValueError('Fresh171 must cover every ordinary source, with only the exact independently bound native bootstrap outside it')
    return dict([retain(SOFTWARE_GATE,output/'frozen')])


def load_geometry(output,receipt):
    import numpy as np
    with np.load(output/'frozen'/receipt['path'],allow_pickle=False) as f:
        rest=f['rest_positions_m'].copy();tets=f['tetrahedra'].copy()
    with np.load(output/'frozen'/receipt['reference_invalid143_path'],allow_pickle=False) as f:
        reference={name:f[name].copy() for name in f.files}
    if not np.array_equal(rest,reference['rest_positions_m']) or not np.array_equal(tets,reference['tetrahedra']):
        raise ValueError('Source rest geometry/topology differs from invalid143 declared geometry')
    return rest,tets,reference


def main():
    watch_parent();parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--output',type=Path,required=True);args=parser.parse_args()
    if os.environ.get('CUDA_VISIBLE_DEVICES')!='' or os.environ.get('PYTHONNOUSERSITE')!='1':raise ValueError('HiddenCUDA/disabledusersite required')
    out=args.output.resolve();out.mkdir(parents=True,exist_ok=False)
    pins,job,binding,geometry=freeze_inputs(out)
    # Imports are actual native SDK imports for construction only, after static input binding.
    import numpy as np
    import warp as wp
    import newton
    from newton.solvers import SolverVBD
    runtime=previous.runtime_snapshot(out);sources=source_snapshot(out/'sources',sdk=True)
    pins.update(freeze_software_gate(out,sources,binding))
    before_owned={str(p.relative_to(ROOT)) for p in previous.owned_modules()}
    report=dict(schema_version='native-contact-short-cycle-construction-case-3',status='initializing',
        actual_SDK_steps=0,actual_solver_step_calls=0,solver_step_invocations_issued=0,
        model_constructions_issued=0,model_constructions=0,runtime=runtime,source_sha256=sources,input_sha256=pins,
        native_bootstrap_source_binding=binding,construction_geometry_input=geometry,construction_job=job,
        software_gate=str(SOFTWARE_GATE.relative_to(ROOT)),software_gate_sha256=sha(SOFTWARE_GATE),
        physical_design_revision='intended8g_volume_lumped_constructor_v3',
        actual_mass_inertia_changes_from_invalid143=True,post_construction_mass_rewrite=False,
        force_acquisition_qualified=False,numerical_profile_qualified=False,GPU_qualification=False,full_native_lab_qualified=False,gpu_used=False,
        independent_construction_review_required=True,scope=__doc__)
    save(out/'admission.json',report);started=time.monotonic()
    try:
        wp.config.kernel_cache_dir=str(out/'warp-cpu-cache');wp.init();wp.set_device('cpu');newton.use_coord_layout_targets=True
        report['actual_Warp_device']=str(wp.get_device());report['visible_CUDA_devices']=[str(x) for x in wp.get_cuda_devices()]
        if report['actual_Warp_device']!='cpu' or report['visible_CUDA_devices']:raise ValueError('ActualCPUdevice/emptyCUDA required')
        rest,tets,reference=load_geometry(out,geometry)
        report['model_constructions_issued']=1;save(out/'qualification.json',report)
        model=build_model(job,rest,tets,device='cpu');report['model_constructions']=1
        state=model.state()
        solver=SolverVBD(model,iterations=96,particle_enable_self_contact=False,particle_enable_tile_solve=False,
            rigid_contact_hard=False,rigid_body_particle_contact_buffer_size=512)
        raw=capture_model(model,state,solver);np.savez_compressed(out/'actual-model.npz',**raw)
        report['actual_model_counts']={name:int(getattr(model,name)) for name in
            ('particle_count','tet_count','body_count','spring_count','tri_count','edge_count','shape_count')}
        report['actual_model_artifact']=dict(path='actual-model.npz',sha256=sha(out/'actual-model.npz'))
        save(out/'qualification.json',report) # Persist raw/API facts before any identity assertion.
        report['pre_step_identity']=guard_readback(raw,job,reference)
        unchanged=(verify_copies(out/'sources',sources) and verify_copies(out/'frozen',pins)
            and before_owned=={str(p.relative_to(ROOT)) for p in previous.owned_modules()}
            and all(sha(p)==digest for p,digest in runtime['runtime_file_sha256'].items()))
        report['source_and_input_bytes_unchanged']=unchanged
        if not unchanged:raise ValueError('Construction source/input/runtime closure changed')
        report['status']='completed_construction_readback_unqualified'
    except BaseException as exc:
        report.update(status='failed_construction_readback',error=repr(exc));raise
    finally:
        report['wall_seconds']=time.monotonic()-started;save(out/'qualification.json',report)
    return 0


if __name__=='__main__':raise SystemExit(main())

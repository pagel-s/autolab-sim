"""Localize the retained MPM mismatch; no new solve or material qualification."""
from datetime import datetime,timezone
import hashlib
import json
from pathlib import Path

import numpy as np

ROOT=Path(__file__).resolve().parents[2]
folder=ROOT/'reports/mpm-coordinate-isolation-001'
inputs={}
def read(path):
    raw=path.read_bytes();inputs[str(path.relative_to(ROOT))]=hashlib.sha256(raw).hexdigest()
    return json.loads(raw)

base=read(folder/'coincident-worlds/process.json')
neighbor=read(folder/'coincident-neighbor-perturbed/process.json')
assessment=read(folder/'independent-assessment.json')
first,third=base['worlds'][0],base['worlds'][2]
initial=[]
for step in (0,120,240):
    a=read(folder/f'coincident-worlds/world-0-step-{step}.json')
    b=read(folder/f'coincident-worlds/world-2-step-{step}.json')
    initial.append(dict(step=step,time_s=a['time_s'],exactly_equal={key:bool(np.array_equal(a[key],b[key]))for key in ('positions_m','cauchy_stress_Pa','elastic_strain','deformation_gradient')}))
materials={}
lo,hi=base['particle_ranges'][0];start,end=base['particle_ranges'][2]
for key,values in base['actual_material_readbacks'].items():materials[key]=bool(np.array_equal(values[lo:hi],values[start:end]))
divergence={}
for key in ('upper_reaction_N','lower_reaction_N','material_height_m','kinetic_energy_J','maximum_speed_m_s','minimum_particle_surface_z_m'):
    matches=[dict(step=i,time_s=a['time_s'],world_0=a[key],world_2=b[key],absolute_difference=abs(a[key]-b[key]))for i,(a,b)in enumerate(zip(first['frames'],third['frames']))if abs(a[key]-b[key])>1e-6]
    divergence[key]=matches[0]if matches else None
result=dict(status='localized_from_recorded_trace',recorded_utc=datetime.now(timezone.utc).isoformat(),scope=__doc__,
    new_solver_execution=False,numerically_qualified=False,integrated_native_instrument=False,empirically_validated=False,
    diagnostic_absolute_difference_threshold=1e-6,threshold_scope='For locating onset in each recorded quantity only; this is not a changed scientific/numerical acceptance limit.',
    initial_state_comparisons=initial,actual_material_values_identical=materials,first_divergence=divergence,
    original_failed_comparisons={k:v for k,v in assessment['comparisons'].items()if k.startswith('coincident-worlds-duplicate')or k.startswith('neighbor-perturbation')},
    input_sha256=inputs,analysis_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
    interpretation='Duplicate states match during settling and early loading, then diverge under increasing load despite identical recorded material values. Solver modes are the next predeclared intervention; no root cause is established.')
Path(__file__).with_name('qualification.json').write_text(json.dumps(result,indent=2)+'\n')
print('LOCALIZED recorded first force divergence',divergence['upper_reaction_N'],'no new GPU result')

"""Read-only diagnosis of matrix 003; no rescoring or changed tolerances."""
import hashlib
import json
from pathlib import Path
import numpy as np

ROOT=Path(__file__).resolve().parents[2]
folder=ROOT/'reports/mpm-cyclic-matrix-003';inputs={};rows=[]
def read(path):
    inputs[str(path.relative_to(ROOT))]=hashlib.sha256(path.read_bytes()).hexdigest()
    return json.loads(path.read_text())
for case in ('baseline','half-timestep','refined-particles'):
    base=folder/case;data=read(base/'process.json')
    for world in data['worlds'][:2]:
        frames=world['frames'];i=world['world'];snapshots={}
        for t in (.5,1.5,4.):
            item=next(s for s in world['snapshots'] if s['time_s']==t)
            record=read(base/item['path'])
            if hashlib.sha256((base/item['path']).read_bytes()).hexdigest()!=item['sha256']:raise ValueError('Changed native MPM snapshot')
            snapshots[t]=record
        initial=snapshots[.5];loaded=snapshots[1.5];final=snapshots[4.]
        z=np.asarray(loaded['positions_m'])[:,2];f=np.asarray(loaded['deformation_gradient'])
        lo,hi=data['particle_ranges'][i];radius=np.asarray(data['particle_radius_m'][lo:hi])
        support=radius*np.abs(f[:,2,:]).sum(axis=1)
        tail=[r for r in frames if r['time_s']>=3.5]
        def span(snapshot):
            points=np.asarray(snapshot['positions_m'])[:,2]
            return float(points.max()-points.min())
        rows.append(dict(case=case,world=i,material_id=world['job']['id'],
            final_residual_height_strain=world['residual_height_strain'],
            final_half_second_extent_range_mm=1000*(max(r['material_height_m'] for r in tail)-min(r['material_height_m'] for r in tail)),
            final_kinetic_energy_J=frames[-1]['kinetic_energy_J'],
            final_kinetic_to_loading_work_ratio=frames[-1]['kinetic_energy_J']/world['work']['loading_work_J'],
            final_maximum_particle_speed_m_s=frames[-1]['maximum_speed_m_s'],
            loaded_particle_centre_intrusion_above_platen_mm=1000*max(0.,float(z.max())-loaded['upper_bottom_z_m']),
            loaded_parcel_extent_intrusion_above_platen_mm=1000*max(0.,float((z+support).max())-loaded['upper_bottom_z_m']),
            final_particle_centre_span_change_mm=1000*(span(final)-span(initial)),
            peak_reaction_N=world['maximum_compressive_reaction_N'],loading_work_J=world['work']['loading_work_J']))
result=dict(status='diagnostic_analysis_only',numerically_qualified=False,integrated_native_instrument=False,
    original_matrix_status=read(folder/'qualification.json')['status'],observations=rows,input_sha256=inputs,
    source_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
    interpretation=[
        'Elastic final kinetic energy is small and the final half-second extent drift is far below the remaining residual error. Longer final settling alone is therefore a weak next hypothesis; this is an inference, not a proof.',
        'Actual loaded particle centres and transformed parcels extend above the prescribed upper-platen bottom. Investigate contact discretization and convergence, including parcel-extent measurement error; this does not identify a unique cause.',
        'Force/work change substantially with timestep and particle/grid refinement. The tighter rheology tolerance did not establish numerical convergence.',
        'Centre spans are diagnostic only and do not replace parcel extent or the predeclared acceptance criteria. No acceptance limits or physical evidence were changed.'
    ],next_probe_requirements=[
        'Capture supported solver residual/iteration diagnostics and explicitly record contact/integration/grid settings.',
        'Separate contact/grid sensitivity from particle packing before another full matrix.',
        'Retain the existing elastic/plastic controls, independent duplicate world, timestep/refinement limits and independent audit; do not couple an unqualified process to native instruments.'
    ])
Path(__file__).with_name('diagnosis.json').write_text(json.dumps(result,indent=2)+'\n')
print(result['status'],len(rows),'case/world diagnoses')

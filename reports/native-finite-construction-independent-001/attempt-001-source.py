"""Read retained actual CPU arrays using independent degree-two quadrature.

No producer continuum/assessment/input helper, Newton, Warp or simulator import.
"""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json
import numpy as np

ROOT=Path.cwd().resolve();FOLDER=ROOT/'reports/native-finite-construction-001'
OUT=ROOT/'reports/native-finite-construction-independent-001'
OWNER=ROOT/'reports/development-owned-qualification-130'
checks=[];hashes={};summaries=[]
def sha(path):
    path=Path(path).resolve();value=hashlib.sha256(path.read_bytes()).hexdigest()
    hashes[str(path.relative_to(ROOT))]=value;return value
def read(path):sha(path);return json.loads(Path(path).read_bytes())
def check(name,value):checks.append(dict(name=name,passed=bool(value)))
def equal(name,actual,expected,rtol=1e-10,atol=1e-14):
    a,b=np.asarray(actual),np.asarray(expected)
    check(name,a.shape==b.shape and np.isfinite(a).all()and np.isfinite(b).all()and np.allclose(a,b,rtol=rtol,atol=atol))
def cyclic(row):
    a=tuple(int(x)for x in row);return min(a,a[1:]+a[:1],a[2:]+a[:2])
ad=read(FOLDER/'admission.json');q=read(FOLDER/'qualification.json');meta=read(FOLDER/'model-metadata.json')
launch=read(OWNER/'launch.json');terminal=read(OWNER/'command/owner.json');proof=read(OWNER/'preterminal-live-generations.json')
for category in ('source_sha256','input_sha256'):
    for name,value in ad[category].items():
        relative=Path(name);copy=FOLDER/('sources'if category=='source_sha256'else'inputs')/relative
        check('retained_current_'+category+':'+name,not relative.is_absolute()and'..'not in relative.parts and sha(ROOT/relative)==value==sha(copy))
for name,value in q['raw_artifacts'].items():check('raw_hash:'+name,sha(FOLDER/name)==value)
check('actual_source_inventory_contains_package_initializers',{'labenv/__init__.py','labenv/environment.py','labenv/scenario.py','scripts/workflow_runtime.py'}<=set(ad['source_sha256']))
check('raw_scope_not_force_material_or_lab_qualification',ad['schema_version']=='native-finite-construction-1'
    and ad['runtime']['newton']=='1.5.2'and ad['runtime']['warp-lang']=='1.16.0'
    and all(q[k]is False for k in ('dynamic_inertia_correspondence_qualified','force_acquisition_qualified','numerical_profile_qualified','full_native_lab_qualified','material_empirically_validated')))
check('two_actual_cpu_models_no_time_integration',meta['device']=='cpu'and meta['world_count']==2 and meta['body_count']==meta['shape_count']==0
    and meta['actual_solver_step_calls']==q['actual_solver_step_calls']==0 and meta['CUDA_VISIBLE_DEVICES']==''and meta['actual_cuda_device_count']==0)
job=launch['jobs'][0];command=job['command'];divider=command.index('--');child=command[divider+1:]
expected=[str(ROOT/'vendor/IsaacLab-Arena/.venv/bin/python'),'-X','faulthandler','-u',str(ROOT/'scripts/probe_native_finite_construction_v1.py'),
    '--candidates',str(ROOT/'reports/native-architected-candidate-declaration-001'),'--output',str(FOLDER)]
check('exact130_owned_command',len(launch['jobs'])==1 and child==expected and command[:divider+1]==[
    str(ROOT/'vendor/IsaacLab/.venv/bin/python'),'-X','faulthandler','-u',str(ROOT/'scripts/run_owned_command.py'),'--output',str(OWNER/'command'),'--'])
check('exact_clean_terminal_generation',job['pid']==2835374 and job['start_ticks']==19913674
    and terminal['coordinator_pid']==job['pid']and terminal['command']==child and terminal['owned_pid']==2835375 and terminal['owned_start_ticks']==19913679
    and terminal['status']=='exited'and terminal['returncode']==0 and terminal['stopped']is True and not terminal.get('termination_signal')and not terminal.get('interruption_signal'))
for label,pid,ticks,argv,parent in [('supervisor',job['pid'],job['start_ticks'],command,None),('child',terminal['owned_pid'],terminal['owned_start_ticks'],child,job['pid'])]:
    row=proof[label];check('observed_host_identity:'+label,row['pid']==pid and row['start_ticks']==ticks and row['command']==argv and row['cwd']==str(ROOT)and row['observed_live']is True)
    for phase in ('stat_before','stat_after'):
        raw=row[phase];fields=raw.split(') ',1)[1].split()
        check('observed_host_generation:'+label+':'+phase,int(raw.split(' ',1)[0])==pid and int(fields[19])==ticks and fields[0]not in('Z','X')and(parent is None or int(fields[1])==parent))
snapshot=proof['child_owner_record'];check('genuine_running_child_snapshot_to_terminal',snapshot['status']=='running'and all(snapshot[k]==terminal[k]for k in('command','coordinator_pid','owned_pid','owned_start_ticks')))
arrays=dict(np.load(FOLDER/'model-arrays.npz',allow_pickle=False));check('finite_actual_arrays',all(a.dtype.kind in'iuf'and np.isfinite(a).all()for a in arrays.values()))
check('raw_zero_motion_gravity_surface_constitutive_terms',all(np.all(arrays[k]==0)for k in('particle_qd_m_s','gravity_m_s2','tri_materials','edge_bending_properties','tet_activations')))
check('raw_free_positive_mass_inverse_radius',np.all(arrays['particle_flags']==1)and np.all(arrays['particle_mass_kg']>0)
    and np.allclose(arrays['particle_mass_kg']*arrays['particle_inv_mass_per_kg'],1.,rtol=2e-6,atol=0)
    and np.all(arrays['particle_radius_m']==np.float32(.0003)))
declaration=read(ROOT/'reports/native-architected-candidate-declaration-001/declaration.json')
preparation=read(ROOT/'reports/native-architected-candidate-declaration-001/preparation.json')
check('fixed_input_declaration_identity',preparation['declaration_sha256']==sha(ROOT/'reports/native-architected-candidate-declaration-001/declaration.json'))
check('actual_model_totals',len(arrays['particle_q_m'])==meta['particle_count']and len(arrays['tetrahedra'])==meta['tet_count']and len(arrays['surface_triangles'])==meta['triangle_count'])
check('declared_two_origins',ad['origins_m']==[[0.,0.,.0003],[.25,0.,.0003]])
a=(5+3*np.sqrt(5))/20;b=(5-np.sqrt(5))/20
bary=np.full((4,4),b);np.fill_diagonal(bary,a)
lo=ta=fa=0
for world,(candidate,saved,reported)in enumerate(zip(declaration['candidates'],preparation['candidates'],q['worlds'])):
    path=ROOT/'reports/native-architected-candidate-declaration-001'/saved['mesh_file'];mesh=read(path)
    check(f'world{world}:fixed_mesh_hash',sha(path)==saved['mesh_artifact_sha256'])
    count=len(mesh['vertices_m']);tcount=len(mesh['tetrahedra']);fcount=len(mesh['surface_triangles'])
    points=arrays['particle_q_m'][lo:lo+count].astype(float);tets=arrays['tetrahedra'][ta:ta+tcount]-lo
    check(f'world{world}:exact_native_topology_worlds',np.array_equal(tets,mesh['tetrahedra'])and np.all(arrays['particle_world'][lo:lo+count]==world))
    check(f'world{world}:exact_native_placement',np.array_equal(points,np.asarray(mesh['vertices_m'],dtype=np.float32)+np.asarray(ad['origins_m'][world],dtype=np.float32)))
    vertices=points[tets];dm=np.stack((vertices[:,1]-vertices[:,0],vertices[:,2]-vertices[:,0],vertices[:,3]-vertices[:,0]),axis=-1)
    vol=np.linalg.det(dm)/6;check(f'world{world}:positive_oriented_tets',np.all(vol>0))
    rho=declaration['solid_density_kg_m3'];weights=vol*rho/4;quad=np.einsum('ak,tki->tai',bary,vertices)
    mass=float(vol.sum()*rho);center=np.einsum('t,tai->i',weights,quad)/mass
    local=quad-center;second=np.einsum('t,tai,taj->ij',weights,local,local)
    continuum_I=np.trace(second)*np.eye(3)-second
    lump=np.zeros(count);np.add.at(lump,tets.ravel(),np.repeat(weights,4))
    actual_mass=arrays['particle_mass_kg'][lo:lo+count].astype(float);nodal_mass=float(actual_mass.sum())
    nodal_com=np.einsum('n,ni->i',actual_mass,points)/nodal_mass;r=points-nodal_com
    nodal_second=np.einsum('n,ni,nj->ij',actual_mass,r,r);nodal_I=np.trace(nodal_second)*np.eye(3)-nodal_second
    gap=float(np.linalg.norm(nodal_I-continuum_I)/np.linalg.norm(continuum_I))
    equal(f'world{world}:unmodified_volume_lumped_mass',actual_mass,lump,rtol=2e-5,atol=1e-10)
    equal(f'world{world}:actual_inverse_rest_matrices',arrays['inverse_rest_matrices_per_m'][ta:ta+tcount],np.linalg.inv(dm),rtol=2e-5,atol=.001)
    equal(f'world{world}:reported_continuum_mass',mass,reported['actual_rest_volume_m3']*rho)
    equal(f'world{world}:reported_nodal_mass',nodal_mass,reported['actual_particle_mass_sum_kg'])
    equal(f'world{world}:independent_quadrature_com',center,reported['actual_continuum_centroid_world_m'])
    equal(f'world{world}:independent_quadrature_inertia',continuum_I,reported['actual_continuum_inertia_kg_m2'])
    equal(f'world{world}:independent_nodal_com',nodal_com,reported['actual_nodal_centroid_world_m'])
    equal(f'world{world}:independent_nodal_inertia',nodal_I,reported['actual_nodal_mass_inertia_kg_m2'])
    equal(f'world{world}:continuum_eigenvalues',np.linalg.eigvalsh(continuum_I),reported['actual_continuum_inertia_eigenvalues_kg_m2'])
    equal(f'world{world}:nodal_eigenvalues',np.linalg.eigvalsh(nodal_I),reported['actual_nodal_inertia_eigenvalues_kg_m2'])
    equal(f'world{world}:reported_discretization_inertia_gap',gap,reported['relative_frobenius_nodal_vs_continuum_inertia_gap'])
    check(f'world{world}:positive_distinct_inertias',np.linalg.eigvalsh(nodal_I).min()>0 and np.linalg.eigvalsh(continuum_I).min()>0 and gap>.01 and reported['dynamic_inertia_correspondence_qualified']is False)
    young,poisson=declaration['young_pa'],declaration['poisson'];material=np.asarray([young/(2*(1+poisson)),young*poisson/((1+poisson)*(1-2*poisson)),.2],dtype=np.float32)
    check(f'world{world}:actual_material',np.array_equal(arrays['tet_materials'][ta:ta+tcount],np.broadcast_to(material,(tcount,3))))
    ownership={}
    for x,y,z,w in tets.tolist():
        for face in ((x,z,y),(y,z,w),(x,y,w),(x,w,z)):
            ownership.setdefault(tuple(sorted(face)),[]).append(cyclic(face))
    boundary={rows[0]for rows in ownership.values()if len(rows)==1}
    check(f'world{world}:oriented_manifold_interior_faces',all(len(rows)==1 or len(rows)==2 and rows[0]!=rows[1]for rows in ownership.values()))
    actual_faces=arrays['surface_triangles'][fa:fa+fcount]-lo
    check(f'world{world}:exact_native_tet_boundary',len(actual_faces)==len(boundary)and {cyclic(row)for row in actual_faces}==boundary=={cyclic(row)for row in mesh['surface_triangles']})
    check(f'world{world}:tet_coloring',all(len(set(row))==4 for row in arrays['particle_colors'][arrays['tetrahedra'][ta:ta+tcount]].tolist()))
    triangles=points[actual_faces];areas=np.linalg.norm(np.cross(triangles[:,1]-triangles[:,0],triangles[:,2]-triangles[:,0]),axis=1)/2
    equal(f'world{world}:actual_surface_area',arrays['tri_areas_m2'][fa:fa+fcount],areas,rtol=2e-5,atol=1e-12)
    summaries.append(dict(world=world,specimen_id=candidate['id'],vertices=count,tetrahedra=tcount,actual_mass_kg=nodal_mass,
        continuum_mass_kg=mass,continuum_COM_m=center.tolist(),nodal_COM_m=nodal_com.tolist(),
        continuum_inertia_kg_m2=continuum_I.tolist(),nodal_inertia_kg_m2=nodal_I.tolist(),relative_inertia_gap=gap))
    lo+=count;ta+=tcount;fa+=fcount
check('all_and_only_native_array_rows_consumed',lo==meta['particle_count']and ta==meta['tet_count']and fa==meta['triangle_count'])
sha(Path(__file__))
result=dict(schema_version='native-finite-construction-independent-review-1',status='passed'if all(r['passed']for r in checks)else'failed_checks',
    reviewed_utc=datetime.now(timezone.utc).isoformat(),checks=checks,input_sha256=hashes,worlds=summaries,
    CPU_construction_evidence_reconstructed=all(r['passed']for r in checks),dynamic_inertia_correspondence_qualified=False,
    force_acquisition_qualified=False,numerical_profile_qualified=False,full_native_lab_qualified=False,material_empirically_validated=False,
    scope=__doc__+'\nDegree-two four-point Gauss quadrature independently integrates actual float32 tetrahedra. No producer continuum/assessment helper reused. Construction only; no solver, state advance, actual force or material qualification.')
(OUT/'qualification.json').write_text(json.dumps(result,indent=2,allow_nan=False)+'\n')
print(json.dumps(dict(status=result['status'],checks=len(checks),failed=[r['name']for r in checks if not r['passed']],worlds=summaries),indent=2))

"""Fresh volume-lumped specimen construction and pre-step identity checks.

The intended8g geometry/material is unchanged, but actual mass/inertia differ
from the invalid13.824g143 model. No particle mass is rewritten after creation.
Newton/Warp imports occur only inside build_model, never in pure assessment.
"""
import math
import numpy as np

STATIC_KEYS = ('particle_mass','particle_inv_mass','particle_flags','particle_radius',
    'particle_world','particle_colors','tet_poses','tet_materials','tri_materials',
    'edge_bending_properties','tri_indices','edge_indices','body_flags','body_com','body_world',
    'shape_body','shape_margin','shape_scale','shape_type','shape_world','gravity')

def require(value, message):
    if not value:raise ValueError(message)


def integrated_properties(rest, tetrahedra, density):
    q=np.asarray(rest,dtype=float);t=np.asarray(tetrahedra)
    require(q.shape==(216,3) and t.shape==(625,4) and t.dtype.kind in 'iu'
        and np.isfinite(q).all() and np.all((t>=0)&(t<216))
        and type(density) in (int,float) and math.isfinite(density) and density>0,
        'Exact finite216/625 geometry and positive density required')
    v=q[t];D=np.stack([v[:,i]-v[:,0] for i in (1,2,3)],axis=2)
    volumes=np.linalg.det(D)/6.
    require(np.all(volumes>0) and len(np.unique(np.sort(t,axis=1),axis=0))==625,
        'Positive unique oriented tetrahedra required')
    tet_mass=volumes*density;node_mass=np.zeros(216)
    for corner in range(4):np.add.at(node_mass,t[:,corner],tet_mass/4.)
    total=float(node_mass.sum());com=np.sum(node_mass[:,None]*q,axis=0)/total
    r=q-com
    nodal=np.eye(3)*np.sum(node_mass*np.sum(r*r,axis=1))-np.einsum('n,ni,nj->ij',node_mass,r,r)
    sums=v.sum(axis=1)
    moments=np.einsum('n,nij->ij',tet_mass,(np.einsum('nki,nkj->nij',v,v)+np.einsum('ni,nj->nij',sums,sums))/20.)
    centered=moments-total*np.outer(com,com)
    continuum=np.eye(3)*np.trace(centered)-centered
    return dict(volumes_m3=volumes,node_mass_kg=node_mass,total_mass_kg=total,
        COM_m=com,nodal_inertia_kg_m2=nodal,continuum_inertia_kg_m2=continuum)


def capture_model(model, state, solver=None):
    def array(value):return value.numpy().copy()
    raw=dict(rest_positions_m=array(model.particle_q),tetrahedra=array(model.tet_indices),
        **{name:array(getattr(model,name)) for name in STATIC_KEYS},
        particle_color_groups=np.concatenate([array(g) for g in model.particle_color_groups]),
        particle_color_group_sizes=np.asarray([g.size for g in model.particle_color_groups],dtype=np.int64),
        initial_particle_q_m=array(state.particle_q),initial_particle_qd_m_s=array(state.particle_qd),
        initial_body_q=array(state.body_q),initial_body_qd=array(state.body_qd))
    if solver is not None:raw['initial_solver_body_history']=array(solver.body_q_prev)
    lower=float(raw['initial_body_q'][0,2]+raw['shape_scale'][0,2])
    upper=float(raw['initial_body_q'][1,2]-raw['shape_scale'][1,2])
    radius=raw['particle_radius'].astype(float);z=raw['rest_positions_m'][:,2].astype(float)
    raw['initial_planar_gaps_m']=np.stack([z-lower-radius,upper-z-radius],axis=1)
    raw['initial_penalty_reference_J']=np.asarray(.5e6*np.sum(np.maximum(-raw['initial_planar_gaps_m'],0.)**2))
    return raw


def build_model(job, rest, tetrahedra, *, device='cpu'):
    """Construct mass via the SDK's volume-distributing mesh API, not an assign."""
    import warp as wp
    import newton
    require(device=='cpu','This construction is bound to CPU')
    x,y,z=job['dimensions_m'];mass=job['mass_kg'];density=mass/(x*y*z)
    integrated_properties(rest,tetrahedra,density)
    require(job['young_pa']==50000. and job['poisson']==.3 and job['cells']==5,
        'Declared bounded material/grid inputs required')
    b=newton.ModelBuilder();b.gravity=wp.vec3(0.,0.,0.);b.begin_world()
    b.add_soft_mesh(pos=wp.vec3(0.,0.,0.),rot=wp.quat_identity(),scale=1.,vel=wp.vec3(0.,0.,0.),
        vertices=np.asarray(rest).tolist(),indices=np.asarray(tetrahedra).reshape(-1).tolist(),
        density=density,k_mu=50000./2.6,k_lambda=50000.*.3/(1.3*.4),k_damp=.2,
        particle_radius=.0003,add_surface_mesh_edges=True)
    shape=newton.ModelBuilder.ShapeConfig(density=1000.,ke=1e6,kd=.001,kf=100.,mu=.05)
    height=float(np.ptp(np.asarray(rest)[:,2]));upper=height+.0006+.003+.00005
    for name,centre in (('lower',-.003),('upper',upper)):
        body=b.add_body(xform=wp.transform(wp.vec3(0.,0.,centre),wp.quat_identity()),is_kinematic=True,label=name)
        b.add_shape_box(body,hx=max(.035,x),hy=max(.035,y),hz=.003,cfg=shape)
    b.end_world();b.color();model=b.finalize(device=device)
    model.soft_contact_ke=1e6;model.soft_contact_kd=.001;model.soft_contact_mu=.05
    return model


def guard_readback(raw, job, reference):
    """Fail before any time step on wrong mass, allocation, geometry or ordering."""
    q=np.asarray(raw['rest_positions_m']);t=np.asarray(raw['tetrahedra'])
    expected=integrated_properties(q,t,job['mass_kg']/float(np.prod(job['dimensions_m'])))
    m=np.asarray(raw['particle_mass'],dtype=float);inv=np.asarray(raw['particle_inv_mass'],dtype=float)
    require(m.shape==inv.shape==(216,) and np.isfinite(m).all() and np.isfinite(inv).all()
        and np.all(m>0) and np.allclose(inv,1./m,rtol=2e-6,atol=0), 'Actual finite mass/inverse allocation invalid')
    require(abs(m.sum()/job['mass_kg']-1.)<1e-5 and np.allclose(m,expected['node_mass_kg'],rtol=1e-5,atol=1e-11),
        'Actual total or per-node mass differs from the intended8g volume-lumped specimen')
    for name,value in reference.items():
        if name in ('particle_mass','particle_inv_mass'):continue
        require(name in raw and np.asarray(raw[name]).dtype==np.asarray(value).dtype and np.array_equal(raw[name],value),
            'An undeclared geometry/material/color/initial-state field changed: '+name)
    require(np.all(np.asarray(raw['particle_flags'])==1) and np.all(np.asarray(raw['particle_world'])==0)
        and np.all(np.asarray(raw['body_flags'])==2),'No fixed/inactive/cross-world nodes or changed bodies allowed')
    colors=np.asarray(raw['particle_colors'])
    require(all(len(set(map(int,row)))==4 for row in colors[t]), 'Actual color groups are not independent on every tetrahedron')
    r=q.astype(float);com=np.sum(m[:,None]*r,axis=0)/m.sum();center=r-com
    I=np.eye(3)*np.sum(m*np.sum(center*center,axis=1))-np.einsum('n,ni,nj->ij',m,center,center)
    require(np.allclose(com,expected['COM_m'],rtol=0,atol=1e-8)
        and np.allclose(I,expected['nodal_inertia_kg_m2'],rtol=1e-5,atol=1e-12),
        'Actual mass distribution does not reproduce the expected nodal COM/inertia')
    require(float(raw['initial_penalty_reference_J'])<1e-12,'Actual initial contact preload is not zero')
    return dict(schema_version='native-contact-short-cycle-prestep-identity-3',status='passed_pre_step_identity',
        actual_total_mass_kg=float(m.sum()),expected_total_mass_kg=expected['total_mass_kg'],
        maximum_nodal_mass_relative_error=float(np.max(np.abs(m/expected['node_mass_kg']-1.))),
        COM_m=com.tolist(),nodal_inertia_kg_m2=I.tolist(),
        continuum_inertia_kg_m2=expected['continuum_inertia_kg_m2'].tolist(),
        continuum_nodal_inertia_relative_gap=float(np.linalg.norm(I-expected['continuum_inertia_kg_m2'])/np.linalg.norm(expected['continuum_inertia_kg_m2'])),
        geometry_material_color_initial_state_unchanged=True,source143_actual_mass_was_kg=.013823999965097755,
        physical_mass_inertia_corrected_from_invalid143=True,post_construction_mass_rewrite=False,
        dynamic_inertia_correspondence_qualified=False,numerical_profile_qualified=False)

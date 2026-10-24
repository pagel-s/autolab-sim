"""Finite-mesh mass properties shared by a future native handling/process path.

This is an input contract, not a numerical or experimental qualification. It
integrates explicit tetrahedra rather than trusting authored mass/COM/inertia
metadata. Rigid handling still uses the declared cuboid envelope; deformation
belongs to a separately qualified instrument after actual loading.
"""
import hashlib
import json
from pathlib import Path

import numpy as np

from .architected_geometry import build_mesh


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def mass_properties(vertices,tetrahedra,density_kg_m3):
    """Exact uniform-density tetrahedral volume integrals about the actual COM."""
    q=np.asarray(vertices,dtype=float);raw=np.asarray(tetrahedra)
    if (q.ndim!=2 or q.shape[1]!=3 or not 4<=len(q)<=4096 or not np.isfinite(q).all()
            or raw.ndim!=2 or raw.shape[1]!=4 or not 1<=len(raw)<=32768 or raw.dtype.kind not in 'iu'
            or np.any(raw<0) or np.any(raw>=len(q)) or type(density_kg_m3)not in(int,float)
            or not np.isfinite(density_kg_m3) or density_kg_m3<=0):
        raise ValueError('Finite bounded vertices, integer tetrahedra and positive density required')
    t=raw.astype(np.int64)
    if len(np.unique(t))!=len(q) or len({tuple(sorted(row))for row in t})!=len(t):
        raise ValueError('Every vertex must belong to unique tetrahedra')
    p=q[t];volume=np.linalg.det(np.swapaxes(p[:,1:]-p[:,:1],1,2))/6.
    if np.any(volume<=1e-15):raise ValueError('Positive oriented, nondegenerate tetrahedra required')
    centers=p.mean(axis=1);total=float(volume.sum());center=np.sum(volume[:,None]*centers,axis=0)/total
    local=p-centers[:,None,:]
    covariance=np.einsum('t,tki,tkj->ij',volume,local,local)/(20.*total)
    offsets=centers-center
    covariance+=np.einsum('t,ti,tj->ij',volume,offsets,offsets)/total
    mass=total*density_kg_m3;inertia=mass*(np.eye(3)*np.trace(covariance)-covariance)
    if not np.isfinite(inertia).all() or np.linalg.eigvalsh(inertia).min()<=0:
        raise ValueError('Finite positive physical inertia required')
    return dict(volume_m3=total,mass_kg=mass,centroid_m=center.tolist(),inertia_kg_m2=inertia.tolist())


def manifold_connected(tetrahedra,surface_triangles):
    """Require one face-connected tetrahedral body with its exact closed surface."""
    t=np.asarray(tetrahedra);surface=np.asarray(surface_triangles)
    if surface.ndim!=2 or surface.shape[1]!=3 or surface.dtype.kind not in 'iu':
        raise ValueError('Integer surface triangles required')
    owners={};adjacent=[set()for _ in t]
    for i,(a,b,c,d)in enumerate(t):
        for face in ((a,c,b),(b,c,d),(a,b,d),(a,d,c)):
            key=tuple(sorted(int(x)for x in face));owners.setdefault(key,[]).append((i,tuple(int(x)for x in face)))
            if len(owners[key])>2:raise ValueError('Nonmanifold interior face')
    def cyclic(face):
        face=tuple(face);return min(face,face[1:]+face[:1],face[2:]+face[:2])
    boundary=set()
    for rows in owners.values():
        if len(rows)==2:
            a,b=rows[0][0],rows[1][0];adjacent[a].add(b);adjacent[b].add(a)
            if cyclic(rows[0][1])==cyclic(rows[1][1]):raise ValueError('Interior tetrahedra disagree on oriented adjacency')
        else:boundary.add(cyclic(rows[0][1]))
    given=[cyclic(tuple(int(x)for x in row))for row in surface]
    if len(given)!=len(set(given)) or set(given)!=boundary:raise ValueError('Authored surface differs from actual oriented tetrahedral boundary')
    edges={}
    for face in boundary:
        for a,b in zip(face,face[1:]+face[:1]):
            key=tuple(sorted((a,b)));edges[key]=edges.get(key,0)+1
    if not edges or any(n!=2 for n in edges.values()):raise ValueError('Boundary is not a closed two-manifold')
    visited={0};pending=[0]
    while pending:
        i=pending.pop();new=adjacent[i]-visited;visited.update(new);pending.extend(new)
    if len(visited)!=len(t):raise ValueError('Tetrahedral body is not face-connected')
    return True


def load_fixed_candidates(folder):
    """Reopen the exact predeclared finite candidates; produce matching model inputs.

    No simulation result, provider-status flag or arbitrary qualified JSON can
    make this input preparation a qualified instrument.
    """
    folder=Path(folder).resolve();declaration_path=folder/'declaration.json';preparation_path=folder/'preparation.json'
    declaration=json.loads(declaration_path.read_bytes());prepared=json.loads(preparation_path.read_bytes())
    if (declaration.get('schema_version')!='native-finite-candidate-declaration-1'
            or prepared.get('schema_version')!='native-finite-candidate-preparation-1'
            or prepared.get('declaration_sha256')!=sha(declaration_path)
            or declaration.get('physics_started')is not False or prepared.get('physics_started')is not False):
        raise ValueError('Explicit pre-physics fixed-candidate declaration required')
    rows=declaration['candidates'];saved=prepared['candidates']
    if len(rows)!=2 or len(saved)!=2 or len({row['id']for row in rows})!=2:raise ValueError('Exactly two distinct authored finite candidates required')
    dims=np.asarray(declaration['dimensions_m'],dtype=float)
    if dims.shape!=(3,) or not np.isfinite(dims).all() or np.any(dims<.02) or np.any(dims>.08):raise ValueError('SI envelope must be20..80mm')
    if (declaration['protocol_id']!='original-linear' or declaration['protocol_total_s']!=2.
            or declaration['profiles']!=[dict(substeps=32,iterations=96),dict(substeps=64,iterations=96)]
            or declaration['contact_stiffness_N_m']!=1000. or declaration['contact_record_capacity']!=1024
            or declaration['young_pa']!=50000. or declaration['poisson']!=.3 or declaration['max_strain']!=.08
            or declaration['acceptance']!=dict(work_energy_ratio=[.8,1.2],maximum_hold_force_imbalance=.05,minimum_determinant=.1,finest_pair_relative_energy_work_reaction_lt=.02)):
        raise ValueError('This fixed input contract must retain its predeclared protocol/profile/contact and acceptance domain')
    samples=[]
    for row,retained in zip(rows,saved):
        name=Path(retained['mesh_file'])
        if name.is_absolute() or len(name.parts)!=1 or '..'in name.parts:raise ValueError('Local fixed mesh filename required')
        path=(folder/name).resolve();path.relative_to(folder)
        if sha(path)!=retained['mesh_artifact_sha256']:raise ValueError('Predeclared mesh bytes changed')
        mesh=json.loads(path.read_bytes());without_identity={k:v for k,v in mesh.items()if k!='mesh_sha256'}
        identity=hashlib.sha256(json.dumps(without_identity,sort_keys=True,separators=(',',':')).encode()).hexdigest()
        if (row['id']!=retained['id'] or mesh['geometry']!=row['geometry'] or retained['geometry']!=row['geometry']
                or identity!=mesh['mesh_sha256'] or identity!=retained['mesh_identity_sha256']
                or not np.array_equal(mesh['dimensions_m'],dims)):
            raise ValueError('Candidate identity/geometry disagrees with its exact mesh')
        regenerated=build_mesh(dims,row['geometry'])
        if any(not np.array_equal(mesh[key],regenerated[key])for key in ('vertices_m','tetrahedra','surface_triangles')):
            raise ValueError('Explicit mesh differs from its declared finite voxel construction')
        props=mass_properties(mesh['vertices_m'],mesh['tetrahedra'],declaration['solid_density_kg_m3'])
        manifold_connected(mesh['tetrahedra'],mesh['surface_triangles'])
        points=np.asarray(mesh['vertices_m']);expected_low=np.array([-dims[0]/2,-dims[1]/2,0.])
        if (not np.allclose(points.min(axis=0),expected_low,rtol=0.,atol=1e-12)
                or not np.allclose(points.max(axis=0)-points.min(axis=0),dims,rtol=0.,atol=1e-12)
                or not .001<=props['mass_kg']<=.05
                or len(mesh['vertices_m'])!=retained['vertices'] or len(mesh['tetrahedra'])!=retained['tetrahedra']
                or len(mesh['surface_triangles'])!=retained['surface_triangles']
                or not np.isclose(props['volume_m3'],mesh['volume_m3'],rtol=1e-10,atol=1e-15)
                or not np.isclose(props['volume_m3'],retained['volume_m3'],rtol=1e-10,atol=1e-15)
                or not np.isclose(props['volume_m3']/float(np.prod(dims)),mesh['relative_density'],rtol=1e-10,atol=1e-15)
                or not np.isclose(props['volume_m3']/float(np.prod(dims)),retained['relative_density'],rtol=1e-10,atol=1e-15)
                or not np.isclose(props['mass_kg'],retained['mass_kg'],rtol=1e-10,atol=1e-15)
                or not np.allclose(props['centroid_m'],mesh['centroid_m'],rtol=0.,atol=1e-12)
                or not np.allclose(props['centroid_m'],retained['centroid_local_mesh_m'],rtol=0.,atol=1e-12)
                or not np.allclose(props['inertia_kg_m2'],np.asarray(mesh['inertia_per_kg_m2'])*props['mass_kg'],rtol=1e-8,atol=1e-15)
                or not np.allclose(props['inertia_kg_m2'],retained['inertia_kg_m2'],rtol=1e-8,atol=1e-15)):
            raise ValueError('Integrated finite mass, envelope, COM or inertia disagrees with authored metadata')
        center=np.asarray(props['centroid_m'])-[0.,0.,dims[2]/2]
        if not np.allclose(center,retained['center_of_mass_from_envelope_center_m'],rtol=0.,atol=1e-12):
            raise ValueError('Authored handling COM differs from actual integrated finite body')
        samples.append(dict(id=row['id'],mesh=mesh,mesh_artifact_sha256=sha(path),**props,center_of_mass_from_envelope_center_m=center.tolist(),
            job_parameters=dict(specimen_id=row['id'],dimensions_m=dims.tolist(),mass_kg=props['mass_kg'],
                geometry=row['geometry'],solid_density_kg_m3=declaration['solid_density_kg_m3'],young_pa=declaration['young_pa'],
                poisson=declaration['poisson'],max_strain=declaration['max_strain'])))
    return dict(declaration_sha256=sha(declaration_path),preparation_sha256=sha(preparation_path),samples=samples,
        force_acquisition_qualified=False,numerical_profile_qualified=False,full_native_lab_qualified=False,
        scope='Explicit integrated finite input properties only; native provisioning/readback and fresh instrument qualification still required')

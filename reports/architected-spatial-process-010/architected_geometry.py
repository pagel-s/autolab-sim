"""Deterministic, explicit SI tetrahedral architectures and exact mass moments.

Octet topology is inspired by Zheng et al. (2014), doi:10.1126/science.1252291.
Schwarz-P level-set construction is grounded in the Methods of
doi:10.1038/s41467-024-47089-8. These voxel-resolved, capped specimens are authored
approximations, not reproductions of those papers' geometries or material data.
"""
from itertools import permutations,product
import hashlib
import json
import math
import numpy as np
from .spatial_fem import boundary_triangles


def validate_geometry(spec):
    if not isinstance(spec,dict):raise ValueError('Explicit architecture descriptor required')
    kind=spec.get('type')
    extra={'relative_radius'} if kind in ('octet','bcc') else {'level_band'} if kind=='schwarz_p' else set()
    if not extra or set(spec)!={'type','unit_cells','resolution','cap_layers'}|extra:raise ValueError('Exact bounded architecture parameters required')
    for key,low,high in [('unit_cells',1,3),('resolution',12,40),('cap_layers',1,2)]:
        if type(spec[key])is not int or not low<=spec[key]<=high:raise ValueError('Architecture parameter outside domain: '+key)
    key=next(iter(extra));low,high=(.08,.22) if key=='relative_radius' else (.25,.9)
    if type(spec[key])not in(int,float) or not math.isfinite(spec[key]) or not low<=spec[key]<=high:raise ValueError('Finite bounded strut radius/level band required')
    if spec['resolution']/spec['unit_cells']<8:raise ValueError('At least eight volume cells per architecture unit required')
    return dict(spec)


def _struts(kind,n):
    if kind=='octet':
        grid=np.array([p for p in product(range(2*n+1),repeat=3) if sum(p)%2==0],dtype=int)
        edges=[]
        for i,a in enumerate(grid):
            for b in grid[i+1:]:
                if np.sum((a-b)**2)==2:edges.append((a/(2*n),b/(2*n)))
        return edges
    edges=[]
    for cell in product(range(n),repeat=3):
        center=(np.array(cell)+.5)/n
        edges.extend(((np.array(cell)+corner)/n,center) for corner in product((0,1),repeat=3))
    return edges


def build_mesh(dimensions_m,spec):
    spec=validate_geometry(spec);dims=np.asarray(dimensions_m,dtype=float)
    if dims.shape!=(3,) or not np.isfinite(dims).all() or not np.all((dims>=.02)&(dims<=.08)):raise ValueError('Architecture envelope must be 20..80 mm in SI')
    n=spec['resolution'];axes=[(np.arange(n)+.5)/n]*3
    centers=np.stack(np.meshgrid(*axes,indexing='ij'),axis=-1).reshape(-1,3)
    if spec['type']=='schwarz_p':
        occupied=np.abs(np.cos(2*np.pi*spec['unit_cells']*centers).sum(axis=1))<=spec['level_band']
    else:
        points=centers*dims;distance=np.full(len(points),np.inf)
        for a,b in _struts(spec['type'],spec['unit_cells']):
            a=a*dims;b=b*dims;v=b-a;t=np.clip(((points-a)@v)/(v@v),0,1)
            distance=np.minimum(distance,np.linalg.norm(points-a-t[:,None]*v,axis=1))
        occupied=distance<=spec['relative_radius']*dims.min()/spec['unit_cells']
    occupied=occupied.reshape(n,n,n);occupied[:,:,:spec['cap_layers']]=True;occupied[:,:,-spec['cap_layers']:]=True
    from scipy.ndimage import label
    _,components=label(occupied)
    if components!=1:raise ValueError('Voxel architecture must be face-connected, including both end caps')
    nodes={};vertices=[];tets=[]
    def node(index):
        if index not in nodes:
            nodes[index]=len(vertices);vertices.append(np.array(index)/n*dims-np.array([dims[0]/2,dims[1]/2,0.]))
        return nodes[index]
    for base in np.argwhere(occupied):
        for order in permutations(range(3)):
            a=base.copy();b=a.copy();b[order[0]]+=1;c=b.copy();c[order[1]]+=1;d=base+1
            tet=[node(tuple(v)) for v in (a,b,c,d)];points=np.asarray([vertices[k] for k in tet])
            if np.linalg.det((points[1:]-points[:1]).T)<0:tet[1],tet[2]=tet[2],tet[1]
            tets.append(tet)
    vertices=np.asarray(vertices);tets=np.asarray(tets,dtype=np.int32);surface=boundary_triangles(tets)
    p=vertices[tets];volumes=np.linalg.det(np.swapaxes(p[:,1:]-p[:,:1],1,2))/6
    if np.any(volumes<=1e-15):raise ValueError('Nonpositive or degenerate architecture tetrahedron')
    edge_counts={}
    for face in surface:
        for a,b in ((face[0],face[1]),(face[1],face[2]),(face[2],face[0])):
            k=tuple(sorted((int(a),int(b))));edge_counts[k]=edge_counts.get(k,0)+1
    nonmanifold=sum(v!=2 for v in edge_counts.values())
    # Keep this evidence explicit: a vertex/edge contact cannot silently count
    # as a well-resolved structural junction. The caller must reject this mesh.
    if nonmanifold:raise ValueError(f'Nonmanifold voxel boundary: {nonmanifold} edges; refine or change authored geometry')
    volume=float(volumes.sum());centroid=np.average(p.mean(axis=1),axis=0,weights=volumes)
    sums=p.sum(axis=1);moments=(np.einsum('tki,tkj->tij',p,p)+np.einsum('ti,tj->tij',sums,sums))/20
    central=np.average(moments,axis=0,weights=volumes)-np.outer(centroid,centroid)
    unit_inertia=np.eye(3)*np.trace(central)-central
    payload=dict(schema_version='architected-tetrahedra-1',geometry=spec,dimensions_m=dims.tolist(),
        vertices_m=vertices.tolist(),tetrahedra=tets.tolist(),surface_triangles=surface.tolist(),
        volume_m3=volume,relative_density=volume/float(np.prod(dims)),centroid_m=centroid.tolist(),
        inertia_per_kg_m2=unit_inertia.tolist(),boundary_nonmanifold_edges=nonmanifold,
        discretization='Explicit occupied volume cells, six conforming tetrahedra each; flat end caps included in mass/energy')
    payload['mesh_sha256']=hashlib.sha256(json.dumps(payload,sort_keys=True,separators=(',',':')).encode()).hexdigest()
    return payload

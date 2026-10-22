"""Opt-in porous specimen provisioning and visual geometry for furnished rooms.

The physical handling collider remains the explicitly declared rigid envelope.
Mass and inertia follow actual tetrahedral material volume. The mesh below is
attached to that rigid body for handling; the separate spatial process deforms it
only after qualified instrument loading. This is not soft-body manipulation.
"""
import json
import math
import numpy as np
from .architected_geometry import build_mesh,validate_geometry


def validate_architectures(rows,count=None):
    if not isinstance(rows,list) or not 1<=len(rows)<=16 or count is not None and len(rows)!=count:raise ValueError('One explicit architecture per native world required')
    ids=[]
    for row in rows:
        if not isinstance(row,dict) or set(row)!={'id','geometry','solid_density_kg_m3'}:raise ValueError('Architecture identity, geometry and constituent density required')
        if not isinstance(row['id'],str) or not row['id'] or len(row['id'])>80:raise ValueError('Bounded architecture identity required')
        validate_geometry(row['geometry']);density=row['solid_density_kg_m3']
        if type(density)not in(int,float) or not math.isfinite(density) or not 100.<=density<=2000.:raise ValueError('Bounded constituent density required')
        ids.append(row['id'])
    if len(set(ids))!=len(ids):raise ValueError('Distinct architecture specimen identities required')


def prepare(network,count,dimensions):
    rows=network.get('spatial_architectures')
    if rows is None:return None
    validate_architectures(rows,count);meshes=[build_mesh(dimensions,row['geometry']) for row in rows]
    specimens=[dict(id=row['id'],mass_kg=mesh['volume_m3']*row['solid_density_kg_m3']) for row,mesh in zip(rows,meshes)]
    if not all(.001<=row['mass_kg']<=.05 for row in specimens):raise ValueError('Architected native handling range is 1..50 g')
    return dict(specimens=dict(schema_version='native-specimens-1',specimens=specimens),meshes=meshes,
        inertias=[(np.array(mesh['inertia_per_kg_m2'])*specimen['mass_kg']).reshape(9).tolist() for mesh,specimen in zip(meshes,specimens)])


def attach_handling_meshes(sim,meshes,output,report):
    from pxr import UsdGeom,UsdShade,Sdf,Gf,Vt
    def material(path,color,opacity):
        mat=UsdShade.Material.Define(sim.stage,path);shader=UsdShade.Shader.Define(sim.stage,path+'/Shader');shader.CreateIdAttr('UsdPreviewSurface')
        shader.CreateInput('diffuseColor',Sdf.ValueTypeNames.Color3f).Set(Gf.Vec3f(*color))
        shader.CreateInput('roughness',Sdf.ValueTypeNames.Float).Set(.5);shader.CreateInput('opacity',Sdf.ValueTypeNames.Float).Set(opacity)
        if opacity==0:shader.CreateInput('opacityThreshold',Sdf.ValueTypeNames.Float).Set(.5)
        mat.CreateSurfaceOutput().ConnectToSource(shader.ConnectableAPI(),'surface');return mat
    invisible=material('/World/ArchitectedLooks/ProxyMask',(.2,.2,.2),0.)
    visible=material('/World/ArchitectedLooks/Solid',(.82,.39,.08),1.)
    facts=[]
    for i,data in enumerate(meshes):
        root=sim.stage.GetPrimAtPath(f'/World/envs/env_{i}/Cell/PickSample')
        physics=root.GetRelationship('material:binding:physics').GetTargets()
        UsdShade.MaterialBindingAPI.Apply(root).Bind(invisible)
        if root.GetRelationship('material:binding:physics').GetTargets()!=physics:raise RuntimeError('Visual mask changed physical material binding')
        mesh=UsdGeom.Mesh.Define(sim.stage,str(root.GetPath())+'/ArchitectureVisual')
        dims=np.array(data['dimensions_m']);points=(np.asarray(data['vertices_m'])-[0,0,dims[2]/2])/dims
        mesh.CreatePointsAttr(Vt.Vec3fArray([Gf.Vec3f(*p) for p in points]));mesh.CreateFaceVertexCountsAttr([3]*len(data['surface_triangles']))
        mesh.CreateFaceVertexIndicesAttr([int(k) for face in data['surface_triangles'] for k in face]);mesh.CreateSubdivisionSchemeAttr('none')
        mesh.CreateDoubleSidedAttr(True);UsdShade.MaterialBindingAPI.Apply(mesh.GetPrim()).Bind(visible)
        file=output/f'architecture-world-{i}.json';file.write_text(json.dumps(data,separators=(',',':'))+'\n')
        facts.append(dict(world=i,geometry=data['geometry'],mesh_sha256=data['mesh_sha256'],volume_m3=data['volume_m3'],
            inertia_per_kg_m2=data['inertia_per_kg_m2'],artifact=str(file.relative_to(output)),handling_collider='rigid cuboid envelope',
            physical_material_binding_unchanged=True))
    report['architected_specimens']=facts;report['architected_handling_scope']=__doc__

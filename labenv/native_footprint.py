"""Conservative planar envelopes from authored colliders and actual link poses.

Only the robot's own geometry is inspected. No environmental obstacle geometry
is exposed through this model. Mesh bounding boxes enclose their convex hulls;
primitive boxes enclose the full primitive, not just sampled surface points.
"""
import math
import numpy as np


def rotate(points, quaternion):
    q=np.asarray(quaternion,dtype=float)
    if q.shape!=(4,) or not np.isfinite(q).all() or abs(np.linalg.norm(q)-1)>1e-3:
        raise ValueError('Finite unit xyzw quaternion required')
    v=np.asarray(points,dtype=float);u=q[:3]
    return v+2*np.cross(u,np.cross(u,v)+q[3]*v)


def collision_model(stage,cell,body_names):
    from pxr import Usd,UsdGeom,UsdPhysics,Gf
    cache=UsdGeom.XformCache();records=[]
    for root in ('Mobile','Arm'):
        for prim in Usd.PrimRange(stage.GetPrimAtPath(cell+'/'+root),Usd.TraverseInstanceProxies()):
            if not prim.HasAPI(UsdPhysics.CollisionAPI) or not UsdPhysics.CollisionAPI(prim).GetCollisionEnabledAttr().Get():continue
            body=prim
            while body and not body.HasAPI(UsdPhysics.RigidBodyAPI):body=body.GetParent()
            if not body or body.GetName()not in body_names:raise ValueError('Robot collider has no measured articulation body')
            if prim.IsA(UsdGeom.Cube):
                h=UsdGeom.Cube(prim).GetSizeAttr().Get()/2;low=[-h]*3;high=[h]*3
            elif prim.IsA(UsdGeom.Sphere):
                h=UsdGeom.Sphere(prim).GetRadiusAttr().Get();low=[-h]*3;high=[h]*3
            elif prim.IsA(UsdGeom.Cylinder):
                g=UsdGeom.Cylinder(prim);half=[g.GetRadiusAttr().Get()]*3;half['XYZ'.index(g.GetAxisAttr().Get())]=g.GetHeightAttr().Get()/2
                low=[-x for x in half];high=half
            elif prim.IsA(UsdGeom.Mesh):
                points=np.asarray(UsdGeom.Mesh(prim).GetPointsAttr().Get(),dtype=float)
                if points.ndim!=2 or points.shape[1]!=3 or not np.isfinite(points).all():raise ValueError('Finite collision mesh points required')
                low=points.min(axis=0);high=points.max(axis=0)
            else:raise ValueError('Unsupported robot collision primitive '+prim.GetTypeName())
            transform=cache.GetLocalToWorldTransform(prim)*cache.GetLocalToWorldTransform(body).GetInverse()
            corners=[list(transform.Transform(Gf.Vec3d(x,y,z))) for x in (low[0],high[0]) for y in (low[1],high[1]) for z in (low[2],high[2])]
            records.append(dict(path=str(prim.GetPath())[len(cell):],body=body.GetName(),body_index=body_names.index(body.GetName()),corners_body_m=corners))
    if len(records)<20 or not any(r['body']=='stabilizer0' for r in records):raise ValueError('Complete mobile/arm collision model required')
    return dict(schema_version='native-collision-envelope-1',body_names=list(body_names),colliders=records,
                scope=__doc__)


def capture(model,root_pose,body_poses,sample_pose=None,sample_dimensions=(.035,.03,.04)):
    root=np.asarray(root_pose,dtype=float);poses=np.asarray(body_poses,dtype=float)
    if root.shape!=(7,) or poses.shape!=(len(model['body_names']),7) or not np.isfinite(poses).all():raise ValueError('Actual root/link poses required')
    world=[];pieces=[]
    for record in model['colliders']:
        pose=poses[record['body_index']]
        points=rotate(record['corners_body_m'],pose[3:])+pose[:3];world.extend(points);pieces.append(points)
    if sample_pose is not None:
        p=np.asarray(sample_pose,dtype=float);h=np.asarray(sample_dimensions)/2
        corners=[[x,y,z] for x in (-h[0],h[0]) for y in (-h[1],h[1]) for z in (-h[2],h[2])]
        points=rotate(corners,p[3:])+p[:3];world.extend(points);pieces.append(points)
    x,y,z,w=root[3:];yaw=math.atan2(2*(w*z+x*y),1-2*(y*y+z*z))
    xy=(np.asarray(world)-root[:3])[:,:2];c=math.cos(yaw);s=math.sin(yaw)
    local=xy@np.asarray([[c,-s],[s,c]])
    bounds=[*local.min(axis=0).tolist(),*local.max(axis=0).tolist()]
    layers=[]
    for points in pieces:
        xy=(np.asarray(points)-root[:3])[:,:2]@np.asarray([[c,-s],[s,c]])
        layers.append([*xy.min(axis=0).tolist(),float(np.min(points[:,2])),*xy.max(axis=0).tolist(),float(np.max(points[:,2]))])
    return dict(bounds_xy_m=bounds,rotation_radius_m=float(np.linalg.norm(local,axis=1).max()),
                colliders_local_bounds_xyz_m=layers,
                root_pose_m_xyzw=root.tolist(),body_poses_m_xyzw=poses.tolist(),
                sample_pose_m_xyzw=list(sample_pose) if sample_pose is not None else None,
                source='Authored self-collider bounds transformed by actual native articulation link poses')


def yaw_envelope(bounds,tolerance):
    """Exact extrema of a rectangular footprint over a continuous yaw interval."""
    points=[]
    for x in (bounds[0],bounds[2]):
        for y in (bounds[1],bounds[3]):
            angles=[-tolerance,tolerance]
            for critical in (math.atan2(-y,x),math.atan2(x,y)):
                angles.extend(critical+k*math.pi for k in range(-2,3) if -tolerance<=critical+k*math.pi<=tolerance)
            points.extend((x*math.cos(a)-y*math.sin(a),x*math.sin(a)+y*math.cos(a)) for a in angles)
    return [min(p[0] for p in points),min(p[1] for p in points),max(p[0] for p in points),max(p[1] for p in points)]

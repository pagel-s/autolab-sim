"""GPU range returns from box collision geometry and live simulator body poses.

The sensor consumes privileged poses to synthesize measurements, as a simulated
camera does. Controllers receive only rays/ranges, never the obstacle transforms.
Geometry must match declared collision cuboids; arbitrary scene meshes are outside
this bounded sensor's coverage. xyzw quaternions follow the pinned native SDK.
"""
import math


class LiveBoxRangeCaster:
    def __init__(self,half_extents,*,num_worlds,device='cuda:0'):
        import numpy as np
        import warp as wp
        from isaaclab.utils.warp.ops import convert_to_warp_mesh
        if type(num_worlds)is not int or num_worlds<1 or not half_extents:raise ValueError('Positive worlds and nonempty box geometry required')
        self.meshes=[]
        indices=np.asarray([[0,1,3],[0,3,2],[4,6,7],[4,7,5],[0,4,5],[0,5,1],
                            [2,3,7],[2,7,6],[0,2,6],[0,6,4],[1,5,7],[1,7,3]],dtype=np.int32)
        for extent in half_extents:
            if len(extent)!=3 or any(type(v)not in(int,float) or not math.isfinite(v) or v<=0 for v in extent):raise ValueError('Finite positive cuboid half extents required')
            x,y,z=extent
            points=np.asarray([[a,b,c] for a in (-x,x) for b in (-y,y) for c in (-z,z)],dtype=np.float32)
            self.meshes.append(convert_to_warp_mesh(points,indices,device))
        self.ids=wp.array(np.asarray([[mesh.id for mesh in self.meshes]]*num_worlds,dtype=np.uint64),dtype=wp.uint64,device=device)

    def cast(self,starts,directions,body_poses,*,max_range_m=3.):
        from isaaclab.utils.warp.ops import raycast_dynamic_meshes
        if not math.isfinite(max_range_m) or max_range_m<=0:raise ValueError('Positive finite maximum range required')
        return raycast_dynamic_meshes(starts,directions,self.ids,
            mesh_positions_w=body_poses[:,:,:3],mesh_orientations_w=body_poses[:,:,3:],
            max_dist=max_range_m,return_distance=True)[:2]

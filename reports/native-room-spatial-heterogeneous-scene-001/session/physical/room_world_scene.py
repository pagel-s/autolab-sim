"""Native per-world USD spawning, initialization and clone/geometry readbacks.

Used only by the opt-in heterogeneous room profile. Pose writes are initial state
declarations before physics starts; transport still uses ordinary contact skills.
"""
import hashlib
from pathlib import Path
import numpy as np


def configure(scene_cfg,bundle):
    import isaaclab.sim as sim_utils
    from isaaclab.cloner.cloner_strategies import sequential
    scene_cfg.cell.spawn=sim_utils.MultiUsdFileCfg(usd_path=[str(p) for p in bundle['templates']],random_choice=False)
    scene_cfg.replicate_physics=False
    scene_cfg.clone_cfg.clone_strategy=sequential


def verify_mapping(sim,bundle,origins,backend):
    """Read actual native clone topology and actual composed USD port centers."""
    from pxr import UsdGeom,Usd
    plan=sim.get_clone_plan();topology=plan.topology
    def array(value):return np.asarray(value.numpy() if hasattr(value,'numpy') else value)
    layout=array(topology.world_prototype_layout);starts=array(topology.world_prototype_starts);members=array(topology.world_prototypes)
    if len(layout)!=len(bundle['templates']):raise RuntimeError('Actual native clone world count differs from frozen bundle')
    cache=UsdGeom.XformCache(Usd.TimeCode.Default());records=[]
    for i,(prototype,expected,network) in enumerate(zip(layout,bundle['templates'],bundle['networks'])):
        found=[]
        for member in members[starts[int(prototype)+1]:starts[int(prototype)+2]]:
            spawn=getattr(plan.asset_cfgs[int(member)],'spawn',None);path=getattr(spawn,'usd_path',None)
            if path is not None:
                if not isinstance(path,str):raise RuntimeError('Ambiguous native room source prototype')
                found.append(str(Path(path).resolve()))
        if found!=[str(expected.resolve())]:raise RuntimeError('Actual native clone selected a different room than its world assignment')
        ports={s['id']:s for s in network['stations']};actual={}
        for prim,station in [('TargetTray','measurement'),('CompressionPad','compression'),('TransferPad1','archive')]:
            position=cache.GetLocalToWorldTransform(sim.stage.GetPrimAtPath(f'/World/envs/env_{i}/Cell/'+prim)).ExtractTranslation()
            local=np.asarray(position)-np.asarray(origins[i]);wanted=np.asarray(ports[station]['sample_position_m'])
            if not np.allclose(local[:2],wanted[:2]+([backend['balance_pan_center_offset_x_m'],0] if prim=='TargetTray' else [0,0]),atol=1e-6,rtol=0):raise RuntimeError('Composed native port geometry differs from its world network')
            actual[prim]=local.tolist()
        records.append(dict(world=i,world_prototype=int(prototype),actual_source_templates=found,template_sha256=hashlib.sha256(expected.read_bytes()).hexdigest(),
            layout_id=network['id'],actual_usd_port_positions_m=actual))
    return records


def initialize_defaults(sim,assets,contexts,templates,*,start_docked):
    """Declare each world's local defaults; caller performs ordinary init writes."""
    from pxr import Usd,UsdGeom
    rows=[]
    for i,(context,template) in enumerate(zip(contexts,templates)):
        stage=Usd.Stage.Open(str(template));network=context['network'];cache=UsdGeom.XformCache()
        values=dict(robot=[*context['initial_station']['dock_xy_m'],.18] if start_docked else [0.,0.,.18],
            sample=context['sample_initial_position'],support=context['support_position'])
        for asset,key in [('compression_crosshead',network['spatial_instrument']['crosshead_prim']),('compression_guard',network['compression_guard']['prim'])]:
            values[asset]=list(cache.GetLocalToWorldTransform(stage.GetPrimAtPath('/World/'+key)).ExtractTranslation())
        for name,position in values.items():
            asset=assets[name];asset.data.default_root_state.torch[i,:3]=asset.data.default_root_state.torch.new_tensor(position)
        rows.append(dict(world=i,local_default_positions_m=values,scope='Initialization defaults before gravity/transport; not runtime pose correction'))
    return rows

"""Native per-world USD spawning, initialization and clone/geometry readbacks.

Used only by the opt-in heterogeneous room profile. Pose writes are initial state
declarations before physics starts; transport still uses ordinary contact skills.
"""
import hashlib
import importlib
from pathlib import Path
import numpy as np


def configure(scene_cfg,bundle):
    import isaaclab.sim as sim_utils
    from isaaclab.cloner.cloner_strategies import sequential
    scene_cfg.cell.spawn=sim_utils.MultiUsdFileCfg(usd_path=[str(p) for p in bundle['templates']],random_choice=False)
    scene_cfg.replicate_physics=False
    scene_cfg.clone_cfg.clone_strategy=sequential


def verify_mapping(sim,scene_cfg,bundle,origins,backend,output):
    """Read actual native clone topology and actual composed USD port centers."""
    from pxr import UsdGeom,Usd
    # This is the actually installed Arena SDK's row/mask ClonePlan API.
    # The separately installed developer checkout has a different topology API.
    plan=sim.get_clone_plan();rows=plan.cfg_rows.get(id(scene_cfg.cell))
    paths=scene_cfg.cell.spawn.usd_path
    if rows is None or not isinstance(paths,list) or len(rows)!=len(paths):raise RuntimeError('Actual native cell clone rows are ambiguous')
    mask=plan.clone_mask[list(rows)].detach().cpu().numpy()
    if mask.shape!=(len(paths),len(bundle['templates'])):raise RuntimeError('Actual native clone world count differs from frozen bundle')
    sdk={};destination=Path(output)/'sdk-worlds-sources';destination.mkdir(exist_ok=True)
    for name in ('isaaclab.cloner.clone_plan','isaaclab.cloner.replicate_session','isaaclab.scene.interactive_scene','isaaclab.sim.spawners.wrappers.wrappers'):
        module=importlib.import_module(name);source=Path(module.__file__);file=destination/(name.replace('.','__')+'.py');file.write_bytes(source.read_bytes())
        sdk[name]=dict(path=str(source),artifact=str(file.relative_to(output)),sha256=hashlib.sha256(file.read_bytes()).hexdigest())
    cache=UsdGeom.XformCache(Usd.TimeCode.Default());records=[]
    for i,(expected,network) in enumerate(zip(bundle['templates'],bundle['networks'])):
        selected=np.flatnonzero(mask[:,i])
        if len(selected)!=1:raise RuntimeError('A native world must select exactly one cell prototype')
        variant=int(selected[0]);row=rows[variant];found=[str(Path(paths[variant]).resolve())]
        if found!=[str(expected.resolve())]:raise RuntimeError('Actual native clone selected a different room than its world assignment')
        ports={s['id']:s for s in network['stations']};actual={}
        for prim,station in [('TargetTray','measurement'),('CompressionPad','compression'),('TransferPad1','archive')]:
            position=cache.GetLocalToWorldTransform(sim.stage.GetPrimAtPath(f'/World/envs/env_{i}/Cell/'+prim)).ExtractTranslation()
            local=np.asarray(position)-np.asarray(origins[i]);wanted=np.asarray(ports[station]['sample_position_m'])
            if not np.allclose(local[:2],wanted[:2]+([backend['balance_pan_center_offset_x_m'],0] if prim=='TargetTray' else [0,0]),atol=1e-6,rtol=0):raise RuntimeError('Composed native port geometry differs from its world network')
            actual[prim]=local.tolist()
        records.append(dict(world=i,world_prototype=variant,clone_row=row,clone_source_prim=plan.sources[row],clone_destination_template=plan.destinations[row],
            actual_source_templates=found,template_sha256=hashlib.sha256(expected.read_bytes()).hexdigest(),
            layout_id=network['id'],actual_usd_port_positions_m=actual))
    return records,sdk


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

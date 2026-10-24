"""Dependency-free validation of exact recorded native room poses."""
import math
from pathlib import Path


def owned(path,base):
    path=Path(path).resolve();base=Path(base).resolve()
    if not path.is_relative_to(base):raise ValueError('Observer input escaped its owned directory')
    return path


def progress_robot_samples(frames,world,body_count):
    """Keep exact trajectory indices, including equal-step reset boundaries."""
    rows=[]
    for index,frame in enumerate(frames):
        own=[w for w in frame['worlds'] if w.get('id')==world]
        if len(own)!=1:raise ValueError('Exactly one own-world progress record required')
        rows.append((index,frame,own[0]))
    if not any('articulation' in w for _,_,w in rows):return []
    result=[]
    def vector(value,size):return isinstance(value,list) and len(value)==size and all(type(v)in(int,float) and math.isfinite(v) for v in value)
    def pose(value):return vector(value,7) and abs(sum(v*v for v in value[3:])-1)<1e-4
    for index,frame,w in rows:
        p=w.get('articulation')
        if not isinstance(p,dict) or set(p)!={'root_pose_m_xyzw','body_poses_m_xyzw','sample_pose_m_xyzw'}:
            raise ValueError('Complete recorded articulation required; partial channels are not reconstructed')
        if not pose(p['root_pose_m_xyzw']) or not pose(p['sample_pose_m_xyzw']) or not isinstance(p['body_poses_m_xyzw'],list) or len(p['body_poses_m_xyzw'])!=body_count or not all(pose(v) for v in p['body_poses_m_xyzw']):
            raise ValueError('Finite native xyzw root/link/sample poses required')
        if not vector(w.get('base_m'),3) or not vector(w.get('sample_m'),3) or math.dist(p['root_pose_m_xyzw'][:3],w['base_m'])>1e-6 or math.dist(p['sample_pose_m_xyzw'][:3],w['sample_m'])>1e-6:
            raise ValueError('Articulation and position records disagree at the same native step')
        if type(frame['steps'])is not int or frame['steps']<0 or not isinstance(w.get('command'),dict) or not isinstance(w['command'].get('kind'),str):
            raise ValueError('Actual native step and command required')
        result.append(dict(step=frame['steps'],trajectory_index=index,epoch=w.get('epoch'),command=w['command'],boundary=frame.get('boundary'),**p))
    return result

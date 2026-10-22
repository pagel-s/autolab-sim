"""Bind a frozen public revision exercise to an audited, stopped physical phase.

Unscored or invalid experiments are eligible observations. An unfinished worker,
changed record or failed execution-integrity assessment is not. No scientific
scores or hidden case configuration are returned to the authoring interface.
"""
import hashlib
import json
from pathlib import Path

from .room_scientific import compile_room_plan,public_room_evidence
from .room_worlds import load_bundle


def load_revision_context(phase,root):
    root=Path(root).resolve();phase=Path(phase).resolve();inputs={}
    if not phase.is_relative_to(root/'reports'):raise ValueError('Revision phase must belong to repository reports')
    def bind(path,expected=None):
        path=Path(path).resolve()
        if not path.is_relative_to(phase) or not path.is_file():raise ValueError('Missing or escaping revision evidence')
        raw=path.read_bytes();digest=hashlib.sha256(raw).hexdigest()
        if expected is not None and digest!=expected:raise ValueError('Changed audited revision evidence')
        inputs[str(path.relative_to(root))]=digest;return raw
    def read(name):return json.loads(bind(phase/name))
    audit=read('room-plan-audit.json');owner=read('session/session.json');physical=read('session/physical/qualification.json');execution=read('qualification.json')
    if (audit.get('execution_integrity_passed')is not True or audit.get('status')not in('passed','qualified_with_truncations','invalid_science')
        or not audit.get('checks') or not all(c.get('passed')is True for c in audit['checks']) or not audit.get('input_sha256')):
        raise ValueError('Passed execution integrity is required; scientific success is separate')
    if (owner.get('status')!='completed' or owner.get('returncode')!=0 or owner.get('shutdown',{}).get('stopped')is not True
        or physical.get('status')!='evaluated' or physical.get('all_episodes_terminal')is not True or physical.get('error')is not None or execution.get('status')!='executed'):
        raise ValueError('A terminal, cleanly stopped physical rehearsal is required')
    plan=read('plan.json');compile_room_plan(plan)
    if hashlib.sha256((phase/'plan.json').read_bytes()).hexdigest()!=execution['plan_sha256']:raise ValueError('Executed plan identity changed')
    public=read('public-observations.json')
    if public!=public_room_evidence(physical):raise ValueError('Revision input differs from exact released physical observations')
    for name,digest in audit['input_sha256'].items():bind(phase/name,digest)
    path=phase/'session/frozen-worlds/worlds.json';bundle=load_bundle(path,physical['num_envs']);bind(path)
    for name,digest in bundle['manifest']['files_sha256'].items():bind(path.parent/name,digest)
    return dict(previous=plan,rehearsal=public,network=bundle['networks'][0],input_sha256=inputs,
                source_phase=str(phase.relative_to(root)))

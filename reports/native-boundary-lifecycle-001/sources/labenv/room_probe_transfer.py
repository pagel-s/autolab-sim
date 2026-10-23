"""Bind an actual model-authored probe to unchanged-command physical transfer.

This validates authorship and evidence identity, never the proposed science.
The independent workspace assessment must pass before a plan is returned.
"""
from copy import deepcopy
import hashlib
import json
from pathlib import Path

from .room_scientific import compile_room_plan


def load_probed_plan(folder, root):
    root=Path(root).resolve();folder=Path(folder).resolve()
    if not folder.is_relative_to(root/'reports'):
        raise ValueError('Model probe must belong to repository reports')
    probe=json.loads((folder/'probe.json').read_text())
    if (probe.get('status')!='executed' or probe.get('authorship_status')!='authored'
            or probe.get('physical_execution')is not False
            or probe.get('scientific_task_completion_evaluated')is not False):
        raise ValueError('Completed actual model authorship required; no fallback plan')
    # Import the independent assessment only after the cheap terminal-state gate.
    # Its own wire/source/input checks remain mandatory, not an old green flag.
    from scripts.audit_room_decision_workspace import audit_run
    assessment=audit_run(folder)
    if (assessment.get('status')!='passed' or not assessment.get('checks')
            or not all(c.get('passed')is True for c in assessment['checks'])
            or not assessment.get('input_sha256')):
        raise ValueError('Independent actual-wire workspace assessment failed')
    author=json.loads((folder/'author.json').read_text())
    plan=deepcopy(probe['plan'])
    if author.get('status')!='authored' or author.get('plan')!=plan:
        raise ValueError('Probe and actual authored procedure disagree')
    compile_room_plan(plan)
    inputs=dict(assessment['input_sha256'])
    for path in (folder/'probe.json',folder/'author.json'):
        inputs[str(path.relative_to(root))]=hashlib.sha256(path.read_bytes()).hexdigest()
    reserved=None
    if probe.get('reserved_evaluation'):
        reserved=json.loads((folder/probe['reserved_evaluation']['snapshot']).read_text())
    return dict(plan=plan,probe=str(folder.relative_to(root)),reserved_evaluation=reserved,
                revision_from=deepcopy(probe.get('revision_context')),
                model=probe['model'],model_revision=probe['model_revision'],
                input_sha256=inputs,assessment=assessment)


def assert_bound_inputs(root, inputs):
    root=Path(root).resolve()
    if not inputs:
        raise ValueError('Bound original evidence required')
    for name,digest in inputs.items():
        path=(root/name).resolve()
        if not path.is_relative_to(root) or not path.is_file():
            raise ValueError('Missing or escaping original evidence: '+str(name))
        if hashlib.sha256(path.read_bytes()).hexdigest()!=digest:
            raise ValueError('Original model evidence changed: '+str(name))

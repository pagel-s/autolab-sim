"""Read-only human view of finite-library physical and model acquisition evidence."""
import hashlib
import json
import re
from pathlib import Path
from .native_supervisor import process_identity


def native_coordinator_identity(root,folder,data):
    """Verify OS process arguments separately from a recorded running status."""
    pid=data.get('gpu_lease',{}).get('holder_pid')
    identity=process_identity(pid) if type(pid)is int and pid>0 else None
    command=identity.get('command',[]) if identity else []
    script_index=2 if len(command)>1 and command[1]=='-u' else 1
    def absolute(value):
        path=Path(value)
        return (path if path.is_absolute() else root/path).resolve()
    expected=root/'scripts/run_native_materials_campaign.py'
    verified=(len(command)>script_index and absolute(command[script_index])==expected.resolve()
        and command.count('--output')==1 and command.index('--output')+1<len(command)
        and absolute(command[command.index('--output')+1])==folder.resolve())
    return dict(live_process_verified=bool(verified),pid=pid if verified else None,
        start_ticks=identity['start_ticks'] if verified else None,
        scope='Matching OS coordinator arguments only; not a physics heartbeat or scientific result.')


def materials_catalog(root):
    def read(path):
        try:
            return json.loads(path.read_text())
        except (OSError, ValueError):
            return None

    def bound_audit(folder, name):
        audit = read(folder / name)
        if not audit:
            return None
        try:
            inputs = audit.get('input_sha256', {})
            bound = bool(inputs) and all((folder / p).resolve().is_relative_to(folder.resolve())
                and hashlib.sha256((folder / p).read_bytes()).hexdigest() == digest for p, digest in inputs.items())
        except OSError:
            bound = False
        return dict(status=audit.get('status'), checks=len(audit.get('checks', [])),
                    bound_to_inputs=bound, artifact=str((folder / name).relative_to(root)))

    bases = [*sorted((root / 'reports').glob('adaptive-materials-*')),
             *sorted((root / 'reports').glob('materials-scientist-*')),*sorted((root/'reports').glob('native-materials-campaign-*'))]
    runs = []
    for parent in bases:
        base = parent / 'campaign' if (parent / 'campaign').is_dir() else parent
        data = read(base / 'qualification.json')
        if not data or ('decisions' not in data and not parent.name.startswith('materials-scientist-')):
            continue
        scientist = read(base / 'scientist.json') or {}
        explanations = {r.get('candidate'): r for r in scientist.get('decisions', [])}
        decisions = []
        for index, d in enumerate(data.get('decisions', [])):
            row = explanations.get(d['candidate'], {})
            rationale = row.get('rationale', d.get('rationale'))
            declared = re.search(r'\bI select (candidate-\d+)\b', rationale or '', re.IGNORECASE)
            decisions.append(dict(index=index + 1, candidate=d['candidate'], method=d.get('method'),
                rationale=rationale, explanation_declared_candidate=declared.group(1) if declared else None,
                observations_used=d.get('observations_used'),
                batch=d.get('batch'),pending_candidates=d.get('pending_candidates',[]),
                remaining_before=d.get('experiments_remaining'), predictions=d.get('predictions', [])))
        pending = scientist.get('decisions', [])[-1:] if scientist else []
        trials = data.get('completed_trials')
        if trials is None:
            # Older contract reports released scores but no physical trial
            # summaries. Preserve those measurements without inventing mass,
            # energy, contact evidence or a zero-completion count.
            scores = data.get('released_scores', {})
            trials = [dict(candidate=d['candidate'], score_J_per_kg=scores[d['candidate']])
                      for d in data.get('decisions', []) if d['candidate'] in scores]
        native=parent.name.startswith('native-materials-campaign-')
        frame_files=sorted(base.glob('batches/batch-*/session/physical/world-*/live-frame.png'))[-4:] if native else sorted((base/'frames').glob('*.png'))[-3:]
        active_runs=[base/'batches'/b['name']/'session/physical' for b in data.get('batches',[]) if b.get('status')=='executing'] if native and data.get('status')=='running' else []
        runs.append(dict(id=str(parent.relative_to(root)), name=parent.name, status=data.get('status'),
            status_scope='Recorded report status; a running progress file alone does not verify a live process.',
            physical=data.get('physical_execution_requested',parent.name.startswith(('materials-scientist-','native-materials-campaign-'))),
            native=parent.name.startswith('native-materials-campaign-'),stage=data.get('stage'),
            coordinator=native_coordinator_identity(root,base,data) if native else None,
            acquisition=data.get('acquisition','actual LLM selection; physical worker not yet started'),
            split=data.get('split'), budget=data.get('budget'), candidate_count=data.get('candidate_count'),
            active_candidate=data.get('active_candidate'), completed_trials=trials,
            active_candidates=next((b.get('candidates',[]) for b in reversed(data.get('batches',[])) if b.get('status')=='executing'),[]) if data.get('status')=='running' else [],
            active_native_runs=[str(p.relative_to(root)) for p in active_runs if (p/'scene.json').is_file()],
            decisions=decisions, pending_decision=dict(status=pending[0].get('status'),rationale=pending[0].get('rationale')) if pending else None,
            costs=scientist.get('costs'), result=data.get('result'), error=data.get('error'),
            physical_audit=bound_audit(base,'campaign-audit.json'), scientist_audit=bound_audit(parent,'scientist-audit.json'),
            frames=[str(p.relative_to(root)) for p in frame_files],frame_versions={str(p.relative_to(root)):p.stat().st_mtime_ns for p in frame_files},
            qualification=str((base/'qualification.json').relative_to(root))))
    return dict(runs=runs, scope=__doc__)

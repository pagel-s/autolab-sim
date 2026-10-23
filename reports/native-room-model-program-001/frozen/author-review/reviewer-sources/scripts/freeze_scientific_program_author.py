"""Freeze a terminal author's completed CPU inference without stopping the server.

Only exact requests belonging to this author are copied. A saved ready/running
flag is insufficient: both model process generations and the terminal actor's
absence are checked against the host process table. No scientific qualification
is inferred from this provenance review.
"""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import shutil
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from labenv.scientific_program_author_audit import audit


def identity(pid, ticks, command, *, absent=False):
    proc = Path('/proc') / str(pid)
    if not proc.exists():
        if absent:
            return dict(pid=pid, absent=True)
        raise RuntimeError('Expected live process is absent')
    fields = (proc / 'stat').read_text().rsplit(')', 1)[1].split()
    argv = [v.decode() for v in (proc / 'cmdline').read_bytes().split(b'\0') if v]
    same = int(fields[19]) == ticks and argv == command
    if absent:
        if same and fields[0] != 'Z':
            raise RuntimeError('Actor still has a live process')
    elif not same or fields[0] == 'Z':
        raise RuntimeError('Model process generation does not match')
    return dict(pid=pid, expected_start_ticks=ticks, actual_start_ticks=int(fields[19]),
                same_generation=same, actual_command=argv, state=fields[0])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--author', type=Path, required=True)
    parser.add_argument('--actor-owner', type=Path, required=True)
    parser.add_argument('--model-owner', type=Path, required=True)
    parser.add_argument('--service', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    author, actor, model, service, out = [p.resolve() for p in
        (args.author, args.actor_owner, args.model_owner, args.service, args.output)]
    run = json.loads((author / 'run.json').read_text())
    journal = json.loads((author / 'author.json').read_text())
    if run['status'] not in ('authored', 'failed') or journal['status'] not in ('authored', 'failed'):
        raise ValueError('Terminal author required')
    actor_launch = json.loads((actor / 'launch.json').read_text())
    actor_owner = json.loads((actor / 'command/owner.json').read_text())
    if actor_owner['status'] != 'exited' or type(actor_owner['returncode']) is not int:
        raise ValueError('Terminal owned actor exit required')
    actor_observations = [identity(j['pid'], j['start_ticks'], j['command'], absent=True)
                          for j in actor_launch['jobs']]
    actor_observations.append(identity(actor_owner['owned_pid'], actor_owner['owned_start_ticks'],
                                       actor_owner['command'], absent=True))
    model_launch = json.loads((model / 'launch.json').read_text())
    model_owner = json.loads((model / 'command/owner.json').read_text())
    model_observations = [identity(j['pid'], j['start_ticks'], j['command'])
                          for j in model_launch['jobs']]
    model_observations.append(identity(model_owner['owned_pid'], model_owner['owned_start_ticks'],
                                       model_owner['command']))
    runtime_raw = (service / 'runtime.json').read_bytes()
    runtime = json.loads(runtime_raw)
    if runtime['pid'] != model_owner['owned_pid'] or runtime['status'] != 'ready':
        raise ValueError('Exact ready owned CPU runtime required')
    all_wire = [(line, json.loads(line)) for line in (service / 'calls.jsonl').read_text().splitlines() if line.strip()]
    chosen, used = [], set()
    for row in journal['decisions']:
        for call in row['calls']:
            if call['status'] != 'completed':
                raise ValueError('This review profile requires complete model calls')
            canonical = json.dumps(call['messages'], sort_keys=True, separators=(',', ':'), ensure_ascii=False, allow_nan=False)
            digest = hashlib.sha256(canonical.encode()).hexdigest()
            matches = [(i, line, wire) for i, (line, wire) in enumerate(all_wire)
                       if i not in used and wire['request_messages_sha256'] == digest
                       and wire['response'] == call['inference']['text']
                       and wire['usage']['prompt_tokens'] == call['inference']['input_tokens']
                       and wire['usage']['completion_tokens'] == call['inference']['output_tokens']]
            if len(matches) != 1:
                raise ValueError('Missing or ambiguous exact model wire call')
            i, line, wire = matches[0]
            used.add(i)
            chosen.append((line, wire))
    out.mkdir(parents=True, exist_ok=False)
    shutil.copytree(author, out / 'author')
    (out / 'service').mkdir()
    (out / 'service/runtime.json').write_bytes(runtime_raw)
    shutil.copytree(service / 'sources', out / 'service/sources')
    (out / 'service/calls.jsonl').write_text(''.join(line + '\n' for line, _ in chosen))
    for _, wire in chosen:
        source = (service / wire['request']).resolve()
        if not source.is_relative_to(service):
            raise ValueError('Escaping request evidence')
        raw = source.read_bytes()
        if hashlib.sha256(raw).hexdigest() != wire['request_sha256']:
            raise ValueError('Changed request evidence')
        target = out / 'service' / wire['request']
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(raw)
    for label, folder in [('actor-owner', actor), ('model-owner', model)]:
        for name in ['launch.json', 'command/owner.json']:
            target = out / label / name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes((folder / name).read_bytes())
    snapshot = dict(recorded_utc=datetime.now(timezone.utc).isoformat(),
        live_model_owner_identity_verified=True, live_model_child_identity_verified=True,
        actor_owner_terminal=True, model_pid=runtime['pid'], selected_actor_calls=len(chosen),
        service_completed_calls_observed=len(all_wire), excluded_other_actor_calls=len(all_wire)-len(chosen),
        model_process_observations=model_observations, actor_process_observations=actor_observations,
        original_author=str(author.relative_to(ROOT)), original_service=str(service.relative_to(ROOT)),
        physical_execution_qualified=False, scientific_success_qualified=False)
    (out / 'snapshot.json').write_text(json.dumps(snapshot, indent=2) + '\n')
    reviewer=[Path(__file__),*(ROOT/'labenv'/name for name in ('scientific_program_author_audit.py','scientific_program_format.py',
        'scientific_program.py','scientific_program_author.py','room_revision_context.py','room_revision_split.py','model_choice.py','native_control_audit.py'))]
    for path in reviewer:
        target = out / 'reviewer-sources' / path.relative_to(ROOT)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(path.read_bytes())
    result = audit(out)
    result['reviewer_source_sha256']={str(path.relative_to(ROOT)):hashlib.sha256(path.read_bytes()).hexdigest()for path in reviewer}
    (out / 'audit.json').write_text(json.dumps(result, indent=2, allow_nan=False) + '\n')
    print(json.dumps({k: result[k] for k in ('status', 'execution_integrity_passed', 'program_authored', 'error', 'costs')}))
    if not result['execution_integrity_passed']:
        raise SystemExit(1)


if __name__ == '__main__':
    main()

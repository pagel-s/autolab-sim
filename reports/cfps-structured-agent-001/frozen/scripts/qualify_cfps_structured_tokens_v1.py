"""Verify complete structured local30B token/text prefixes without inference.

Every tokenizer HTTP request and reply is retained with before/after exact
process identities. Invalid IDs are rejected locally before detokenization.
Source metadata, native API source, original calls and failed mutations remain
separate from task/scientific qualification. No completion endpoint is called.
"""
import argparse
from copy import deepcopy
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import sys
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from labenv.cfps_structured_tokens_v1 import assess_text
from labenv.native_token_assessment import ids_in_vocabulary, mutation_rows
from labenv.quantized_cpu_inference import NativeCPUModel
from labenv.owned_command import watch_parent


def save(path, value):
    Path(path).write_text(json.dumps(value, indent=2, allow_nan=False)+'\n')


def main():
    watch_parent()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--service', type=Path, default=ROOT/'reports/local-cpu-quant-agent-002')
    parser.add_argument('--wire', type=Path, action='append', required=True)
    args = parser.parse_args()
    out = args.output.resolve()
    if not out.is_relative_to(ROOT/'reports'):
        parser.error('Fresh report output required')
    out.mkdir(parents=True, exist_ok=False)
    if len(args.wire) != 1:
        raise ValueError('One exact structured CFPS campaign wire required')
    campaign = args.wire[0].resolve().parent
    admission = json.loads((campaign/'run.json').read_text())
    declared = admission['source_sha256']
    required = [str(Path(__file__).resolve().relative_to(ROOT)), 'labenv/cfps_structured_tokens_v1.py',
                'labenv/cfps_structured_actor_v1.py', 'labenv/cfps_structured_audit_v1.py']
    if not set(required).issubset(declared):
        raise ValueError('Structured reviewer must be part of the original admitted campaign sources')
    paths = [(ROOT/name).resolve() for name in declared]
    if any(not path.is_relative_to(ROOT) for path in paths):
        raise ValueError('Admitted source escaped repository')
    source_hashes = {}
    for p in paths:
        name = str(p.relative_to(ROOT))
        raw = p.read_bytes()
        if hashlib.sha256(raw).hexdigest() != declared[name] or (campaign/'frozen'/name).read_bytes() != raw:
            raise ValueError('Original admitted source changed before token review')
        target = out/'sources'/name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(raw)
        source_hashes[name] = hashlib.sha256(raw).hexdigest()
    def guard():
        if any(hashlib.sha256(path.read_bytes()).hexdigest() != sha
               for name, sha in source_hashes.items() for path in (ROOT/name, campaign/'frozen'/name)):
            raise ValueError('Token review source changed')
    native = NativeCPUModel(args.service, out/'service-proof', root=ROOT, guard=guard)
    if (native.model_id != 'qwen3-30b-a3b-cpu-q4km-native' or native.revision != 'e4d4bafdfb96a411a163846265362aceb0b9c63a'
        or native.runtime['model_sha256'] != '0d003f6662faee786ed5da3e31b29c978de5ae5d275c8794c606a7f3c01aa8f5'):
        raise ValueError('This qualification is explicitly pinned to the declared30B deployment')
    requests = []
    def call(method, path, payload=None):
        row = dict(index=len(requests), method=method, route=path, payload=deepcopy(payload), before=native.identity())
        requests.append(row)
        save(out/'tokenizer-requests.json', requests)
        if method == 'GET':
            with urlopen(native.base+path, timeout=30) as response:
                result = json.load(response)
        else:
            result = native.http(path, payload)
        row.update(response=result, after=native.identity())
        save(out/'tokenizer-requests.json', requests)
        if row['before'] != row['after']:
            raise ValueError('Tokenizer process generation changed across request')
        return result
    props = call('GET', '/props')
    models = call('GET', '/v1/models')
    entries = [m for m in models['data'] if m['id'] == native.model_id]
    if len(entries) != 1 or props['model_alias'] != native.model_id or props['model_path'] != native.runtime['native_command'][native.runtime['native_command'].index('-m')+1]:
        raise ValueError('Actual tokenizer metadata does not identify the pinned mapped model')
    n_vocab = entries[0]['meta']['n_vocab']
    eos_text = props['eos_token']
    eos = call('POST', '/tokenize', dict(content=eos_text, add_special=False, parse_special=True))['tokens']
    if not ids_in_vocabulary(eos, n_vocab) or len(eos) != 1:
        raise ValueError('Actual single-token EOS identity required')
    eos_id = eos[0]
    copied = []
    records = []
    for number, original in enumerate(args.wire):
        original = original.resolve()
        if not original.is_relative_to(ROOT/'reports'):
            raise ValueError('Explicit owned recorded wire directory required')
        folder = out/f'prefixes/prefix-{number:03d}'
        folder.mkdir(parents=True)
        metadata = {}
        for name in ('runtime.json', 'ready-proof.json', 'preparation.json'):
            raw = (original/name).read_bytes()
            (folder/name).write_bytes(raw)
            metadata[name] = hashlib.sha256(raw).hexdigest()
        runtime = json.loads((folder/'runtime.json').read_text())
        if (runtime['model'], runtime['revision'], runtime['model_sha256'], runtime['native_pid'], runtime['native_start_ticks']) != (
            native.model_id, native.revision, native.runtime['model_sha256'], native.proof['pid'], native.proof['start_ticks']):
            raise ValueError('Original call prefix belongs to a different model/process generation')
        selected = []
        for path in sorted(original.glob('call-*/record.json')):
            raw = path.read_bytes()
            row = json.loads(raw)
            if row['status'] != 'completed':
                break
            dest = folder/path.relative_to(original)
            dest.parent.mkdir(parents=True)
            dest.write_bytes(raw)
            if path.read_bytes() != raw:
                raise ValueError('Completed original call changed during prefix capture')
            rel = str(dest.relative_to(out))
            selected.append(dict(path=rel, source=str(path.relative_to(ROOT)), sha256=hashlib.sha256(raw).hexdigest()))
            records.append((rel, row))
        if not selected:
            raise ValueError('At least one actual completed call required per prefix')
        copied.append(dict(source=str(original.relative_to(ROOT)), metadata_sha256=metadata, completed_call_prefix=selected,
                           later_or_unfinished_calls_not_assessed=True))
    assessments = []
    for name, row in records:
        tokens = row['native_response']['tokens']
        if not ids_in_vocabulary(tokens, n_vocab):
            raise ValueError('Original record contains out-of-vocabulary tokens; no unsafe request sent')
        decoded = call('POST', '/detokenize', dict(tokens=tokens))['content']
        assessment = assess_text(row, decoded, vocabulary_size=n_vocab, eos_id=eos_id, eos_text=eos_text)
        assessments.append(dict(record=name, assessment=assessment))
    mutation_results = []
    original_name, original_row = records[0]
    for name, modified in mutation_rows(original_row, n_vocab, eos_id):
        folder = out/'mutations'/name
        folder.mkdir(parents=True)
        save(folder/'record.json', modified)
        in_range = ids_in_vocabulary(modified['native_response']['tokens'], n_vocab)
        if in_range:
            decoded = call('POST', '/detokenize', dict(tokens=modified['native_response']['tokens']))['content']
            try:
                assessed = assess_text(modified, decoded, vocabulary_size=n_vocab, eos_id=eos_id, eos_text=eos_text)
            except (ValueError, KeyError, TypeError) as exc:
                assessed = dict(status='failed', token_text_integrity_passed=False, reason=repr(exc))
        else:
            assessed = dict(status='failed', token_text_integrity_passed=False, locally_rejected_before_HTTP=True,
                            reason='Generated token IDs exceed the actual pinned vocabulary')
        save(folder/'assessment.json', assessed)
        mutation_results.append(dict(name=name, original_record=original_name, rejected=assessed['token_text_integrity_passed'] is False))
    guard()
    before = native.identity()
    checks = [dict(name='all_actual_completed_prefix_tokens_decode_exactly', passed=bool(assessments) and all(a['assessment']['token_text_integrity_passed'] for a in assessments)),
              dict(name='out_of_vocab_valid_ID_and_changed_text_mutations_rejected', passed=all(r['rejected'] for r in mutation_results)),
              dict(name='only_tokenizer_metadata_routes_no_generation', passed=all(r['route'] in ('/props', '/v1/models', '/tokenize', '/detokenize') and r['before'] == r['after'] for r in requests)),
              dict(name='no_inference_called_by_assessor', passed=native.records == [])]
    inputs = {str(p.relative_to(out)): hashlib.sha256(p.read_bytes()).hexdigest() for p in out.rglob('*') if p.is_file()}
    result = dict(status='passed' if all(c['passed'] for c in checks) else 'failed', token_text_integrity_passed=all(c['passed'] for c in checks),
                  model=native.model_id, revision=native.revision, model_sha256=native.runtime['model_sha256'],
                  vocabulary_size=n_vocab, eos_id=eos_id, eos_text=eos_text, original_prefixes=copied, assessments=assessments,
                  retained_mutations=mutation_results, checks=checks, input_sha256=inputs, final_identity=before,
                  inference_started=False, physics_started=False, scientific_success_qualified=False,
                  generation_authentication_qualified=False, scope=__doc__, finished_utc=datetime.now(timezone.utc).isoformat())
    save(out/'qualification.json', result)
    print(result['status'], len(records), 'actualcompletedcalls', len(mutation_results), 'retainedmutations', flush=True)
    return 0 if result['token_text_integrity_passed'] else 1


if __name__ == '__main__':
    raise SystemExit(main())

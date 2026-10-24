"""Prepare NEW ordinary-domain files only after separate root source admission.

Default is a dry transformation/AST plan. --execute still requires a real
root-reviewed approval binding both candidate002 manifests and this script.
No existing project file, source qualifier or original candidate is modified.
"""
import argparse
import ast
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent
PROVIDER = 'reports/native-corrected-provider-candidate-002/sources'
ROOM = 'reports/native-corrected-room-integration-candidate-002/sources'
MODULES = {
    'cpu_contact_contract_candidate_v1': 'labenv.cpu_contact_contract_v1',
    'owned_cpu_contact_jobs_candidate_v1': 'labenv.owned_cpu_contact_jobs_v1',
    'room_cpu_contact_adapter_candidate_v1': 'labenv.room_cpu_contact_adapter_v1',
    'fresh_cpu_numerical_worker_candidate_v1': 'scripts.fresh_cpu_numerical_worker_v1',
    'fresh_cpu_raw_assessor_candidate_v1': 'scripts.assess_fresh_cpu_contact_v1',
    'fresh_cpu_coordinator_candidate_v1': 'scripts.run_fresh_cpu_contact_v1',
    'native_solid_configuration_candidate_v1': 'integrations.arena.native_solid_configuration_v1',
    'native_async_scientific_core_candidate_v1': 'integrations.arena.native_async_scientific_core_v1',
    'native_solid_port_candidate_v1': 'integrations.arena.native_solid_port_v1',
    'stored_elastic_room_contract_candidate_v1': 'labenv.stored_elastic_room_contract_v1',
}
TESTS = {
    'test_cpu_contact_candidate_v1': (PROVIDER, 'tests/test_qualified_contact_cpu_v1.py'),
    'test_native_solid_room_candidate_v1': (ROOM, 'tests/test_native_solid_room_v1.py'),
}
sha = lambda data: hashlib.sha256(data).hexdigest()


def transform(source, target, text):
    # Source-inspection fixtures must read the promoted files, not themselves
    # in tests/ or an old candidate. Preserve every assertion and negative case.
    if source.stem == 'test_native_solid_room_candidate_v1':
        text = text.replace('HERE=Path(__file__).resolve().parent',
                            'HERE=Path(__file__).resolve().parents[1]')
        # HERE now denotes the repository root. Preserve the actual-base
        # composition fixture's target rather than walking above that root.
        text = text.replace("source=HERE.parents[2]/'integrations/arena/furnished_workflow_scene_v3.py'",
                            "source=HERE/'integrations/arena/furnished_workflow_scene_v3.py'")
        for old, qualified in MODULES.items():
            text = text.replace(old + '.py', qualified.replace('.', '/') + '.py')
    for old, qualified in MODULES.items():
        text = re.sub(r'\b' + re.escape(old) + r'\b', qualified, text)
    # Direct script execution starts with scripts/ (or tests/) on sys.path.
    # Insert the explicit repository root before the first project import.
    depth = len(Path(target).parts) - 1
    block = ('\n# Explicit project root for direct owned entrypoints.\n'
             'import sys as _project_sys\n'
             'from pathlib import Path as _ProjectPath\n'
             f'_project_sys.path.insert(0, str(_ProjectPath(__file__).resolve().parents[{depth}]))\n\n')
    lines = text.splitlines(keepends=True)
    for index, line in enumerate(lines):
        if re.match(r'(?:from|import) (?:labenv|scripts|integrations)\.', line):
            lines.insert(index, block)
            break
    else:
        # Pure contracts have no project imports; the root bootstrap is unused.
        pass
    result = ''.join(lines)
    ast.parse(result, filename=target)
    return result.encode()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--execute', action='store_true')
    parser.add_argument('--approval', type=Path)
    args = parser.parse_args()
    rows = []
    for old, qualified in MODULES.items():
        folder = PROVIDER if old in list(MODULES)[:6] else ROOM
        source = ROOT / folder / (old + '.py')
        target = qualified.replace('.', '/') + '.py'
        data = source.read_bytes()
        result = transform(source, target, data.decode())
        rows.append(dict(source=str(source.relative_to(ROOT)), source_sha256=sha(data),
                         target=target, target_sha256=sha(result), data=result))
    for old, (folder, target) in TESTS.items():
        source = ROOT / folder / (old + '.py')
        data = source.read_bytes()
        result = transform(source, target, data.decode())
        rows.append(dict(source=str(source.relative_to(ROOT)), source_sha256=sha(data),
                         target=target, target_sha256=sha(result), data=result))
    if any((ROOT / row['target']).exists() for row in rows):
        raise ValueError('Only new source paths are permitted; no overwrite/retry')
    plan = dict(status='prepared_source_transformation_only',
        utc=datetime.now(timezone.utc).isoformat(), script_sha256=sha(Path(__file__).read_bytes()),
        files=[{k: v for k, v in row.items() if k != 'data'} for row in rows],
        source_qualifier_modified=False, scientific_execution_authorized=False,
        transformation_scope='Qualified module names, explicit script root, source-inspection fixture paths. No physical method or test assertions changed.')
    if not args.execute:
        (OUT / 'promotion-dry-plan-v3.json').write_text(json.dumps(plan, indent=2) + '\n')
        print(json.dumps(dict(status=plan['status'], files=len(rows))))
        return
    if args.approval is None:
        raise ValueError('Separate real root promotion approval required')
    approval = json.loads(args.approval.read_text())
    if (approval['status'] != 'authorized_new_source_promotion_for175_once'
            or approval['promotion_script_sha256'] != plan['script_sha256']
            or approval['files'] != plan['files']):
        raise ValueError('Root did not admit this exact transformation')
    for name, digest in approval['review_input_sha256'].items():
        if sha((ROOT / name).read_bytes()) != digest:
            raise ValueError('Reviewed input changed: ' + name)
    for row in rows:
        destination = ROOT / row['target']
        destination.parent.mkdir(parents=True, exist_ok=True)
        with destination.open('xb') as stream:
            stream.write(row['data'])
    plan.update(status='new_sources_promoted_not_qualified', utc=datetime.now(timezone.utc).isoformat(),
                promotion_approval_sha256=sha(args.approval.read_bytes()))
    (OUT / 'actual-promotion-v3.json').write_text(json.dumps(plan, indent=2) + '\n')
    print(json.dumps(dict(status=plan['status'], files=len(rows))))


if __name__ == '__main__':
    main()

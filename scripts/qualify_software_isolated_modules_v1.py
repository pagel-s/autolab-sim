"""Qualify every software test module once in a fresh owned process."""
import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from labenv.owned_command import run_owned
from labenv.software_module_qualification_v1 import (
    MODE, clean_exit, coordinator, module_worker, prepare_campaign, read_admission, save,
)
from scripts.qualify_software import source_manifest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--coordinator', action='store_true', help=argparse.SUPPRESS)
    parser.add_argument('--module-worker', action='store_true', help=argparse.SUPPRESS)
    parser.add_argument('--module-index', type=int, help=argparse.SUPPRESS)
    parser.add_argument('--admission-sha256', help=argparse.SUPPRESS)
    args = parser.parse_args()
    output = args.output.resolve()
    if args.coordinator or args.module_worker:
        if args.coordinator == args.module_worker or not args.admission_sha256:
            parser.error('One exact internal role and original admission digest required')
        return (coordinator(output, args.admission_sha256) if args.coordinator
            else module_worker(output, args.admission_sha256, args.module_index))
    if args.module_index is not None or args.admission_sha256 is not None:
        parser.error('Internal worker coordinates are not production options')
    digest = prepare_campaign(ROOT, output, production=True)
    admission, sources = read_admission(output, digest)
    owner = None
    try:
        owner = run_owned([sys.executable, '-X', 'faulthandler', '-u', str(Path(__file__).resolve()),
            '--output', str(output), '--coordinator', '--admission-sha256', digest], output/'worker', cwd=ROOT)
        try:
            report = json.loads((output/'coordinator-result.json').read_text())
        except (OSError, ValueError):
            report = dict(status='failed', test_count=None, failures=None, errors=1, skipped=None,
                error='Coordinator exited without a final module result')
        if (not clean_exit(owner) or report.get('status') != 'passed' or report.get('source_sha256') != sources
                or report.get('qualification_mode') != MODE or report.get('production_scope') is not True
                or report.get('module_inventory') != admission['module_inventory']):
            report['status'] = 'failed'
    except BaseException as exc:
        report = dict(status='failed', test_count=None, failures=None, errors=1, skipped=None, error=repr(exc))
        if (output/'worker/owner.json').exists():
            owner = json.loads((output/'worker/owner.json').read_text())
    unchanged = source_manifest(ROOT) == sources
    report.update(source_sha256=sources,
        sources_unchanged_during_run=report.get('sources_unchanged_during_run') is True and unchanged,
        final_source_bytes_match=unchanged, supervision=owner,
        qualification_mode=MODE, production_scope=True, long_lived_runtime_repaired=False, root_cause_identified=False)
    if report['sources_unchanged_during_run'] is not True:
        report['status'] = 'failed'
    report['production_full_suite_qualified'] = report['status'] == 'passed'
    save(output/'qualification.json', report)
    print({key:report.get(key) for key in ('status', 'test_count', 'failures', 'errors', 'skipped',
        'qualification_mode', 'expected_module_workers', 'actual_module_workers_started',
        'completed_module_workers', 'sources_unchanged_during_run', 'production_full_suite_qualified',
        'long_lived_runtime_repaired', 'root_cause_identified', 'error')})
    return 0 if report['status'] == 'passed' else 1


if __name__ == '__main__':
    raise SystemExit(main())

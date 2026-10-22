"""Run the CPU/software regression suite and bind results to exact source bytes."""
import argparse
from contextlib import redirect_stdout,redirect_stderr
import hashlib
import json
from pathlib import Path
import sys
import traceback
import unittest

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from labenv.owned_command import run_owned,watch_parent


def worker(output,sources):
    watch_parent()
    if any(hashlib.sha256((ROOT/name).read_bytes()).hexdigest()!=sha for name,sha in sources.items()):
        raise RuntimeError('Software sources changed before worker startup')
    try:
        with (output/'unittest.log').open('w') as stream,redirect_stdout(stream),redirect_stderr(stream):
            suite=unittest.defaultTestLoader.discover(str(ROOT/'tests'))
            result=unittest.TextTestRunner(stream=stream,verbosity=2).run(suite)
    except Exception as exc:
        (output/'worker-result.json').write_text(json.dumps(dict(status='failed',test_count=0,error=repr(exc),traceback=traceback.format_exc(),source_sha256=sources),indent=2)+'\n')
        raise
    unchanged=all(hashlib.sha256((ROOT/name).read_bytes()).hexdigest()==sha for name,sha in sources.items())
    report=dict(status='passed' if result.wasSuccessful() and unchanged else 'failed',test_count=result.testsRun,
        failures=len(result.failures),errors=len(result.errors),skipped=len(result.skipped),
        sources_unchanged_during_run=unchanged,source_sha256=sources)
    (output/'worker-result.json').write_text(json.dumps(report,indent=2)+'\n')
    return 0 if report['status']=='passed'else 1


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',type=Path,required=True);p.add_argument('--worker',action='store_true',help=argparse.SUPPRESS);a=p.parse_args()
    output=a.output.resolve()
    if a.worker:return worker(output,json.loads((output/'source-snapshot.json').read_text()))
    output.mkdir(parents=True,exist_ok=False)
    paths=[*ROOT.glob('labenv/*.py'),*ROOT.glob('scripts/*.py'),*ROOT.glob('tests/test_*.py'),*ROOT.glob('integrations/arena/*.py'),*ROOT.glob('viewer/*')]
    sources={str(path.relative_to(ROOT)):hashlib.sha256(path.read_bytes()).hexdigest() for path in paths if path.is_file()}
    (output/'source-snapshot.json').write_text(json.dumps(sources,indent=2)+'\n')
    initial=dict(status='running',test_count=None,source_sha256=sources)
    (output/'qualification.json').write_text(json.dumps(initial,indent=2)+'\n')
    owner=None
    try:owner=run_owned([sys.executable,'-X','faulthandler',str(Path(__file__).resolve()),'--worker','--output',str(output)],output/'worker',cwd=ROOT)
    except BaseException as exc:
        report=dict(status='failed',test_count=None,failures=None,errors=1,skipped=None,error=repr(exc),source_sha256=sources)
    else:
        try:report=json.loads((output/'worker-result.json').read_text())
        except (OSError,ValueError):report=dict(status='failed',test_count=None,failures=None,errors=1,skipped=None,error='Worker exited without a final test result')
        if owner['returncode']!=0 or owner.get('interruption_signal')or report.get('status')!='passed':report['status']='failed'
        if report.get('source_sha256',sources)!=sources:report.update(status='failed',error='Worker source snapshot differs from supervisor')
    unchanged=all(hashlib.sha256((ROOT/name).read_bytes()).hexdigest()==sha for name,sha in sources.items())
    report.update(source_sha256=sources,sources_unchanged_during_run=unchanged,supervision=owner)
    if not unchanged:report['status']='failed'
    (output/'qualification.json').write_text(json.dumps(report,indent=2)+'\n')
    print({k:v for k,v in report.items() if k!='source_sha256'})
    return 0 if report['status']=='passed' else 1


if __name__=='__main__':raise SystemExit(main())

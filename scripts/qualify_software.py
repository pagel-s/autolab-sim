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


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    output=a.output.resolve();output.mkdir(parents=True,exist_ok=False)
    paths=[*ROOT.glob('labenv/*.py'),*ROOT.glob('scripts/*.py'),*ROOT.glob('tests/test_*.py'),*ROOT.glob('integrations/arena/*.py'),*ROOT.glob('viewer/*')]
    sources={str(path.relative_to(ROOT)):hashlib.sha256(path.read_bytes()).hexdigest() for path in paths if path.is_file()}
    try:
        with (output/'unittest.log').open('w') as stream,redirect_stdout(stream),redirect_stderr(stream):
            suite=unittest.defaultTestLoader.discover(str(ROOT/'tests'))
            result=unittest.TextTestRunner(stream=stream,verbosity=2).run(suite)
    except Exception as exc:
        (output/'qualification.json').write_text(json.dumps(dict(status='failed',test_count=0,error=repr(exc),traceback=traceback.format_exc(),source_sha256=sources),indent=2)+'\n')
        raise
    unchanged=all(hashlib.sha256((ROOT/name).read_bytes()).hexdigest()==sha for name,sha in sources.items())
    report=dict(status='passed' if result.wasSuccessful() and unchanged else 'failed',test_count=result.testsRun,
        failures=len(result.failures),errors=len(result.errors),skipped=len(result.skipped),
        sources_unchanged_during_run=unchanged,source_sha256=sources)
    (output/'qualification.json').write_text(json.dumps(report,indent=2)+'\n')
    print({k:v for k,v in report.items() if k!='source_sha256'})
    return 0 if report['status']=='passed' else 1


if __name__=='__main__':raise SystemExit(main())

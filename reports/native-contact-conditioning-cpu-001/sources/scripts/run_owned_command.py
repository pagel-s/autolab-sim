"""Supervise a local command, including failures before its own reports exist.

Exit records describe process lifetime only. They do not qualify the command's
software, physics or science. This CLI is not exposed as an operator API route.
"""
import argparse
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from labenv.owned_command import run_owned,watch_parent


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--cwd',type=Path,default=ROOT)
    parser.add_argument('command',nargs=argparse.REMAINDER)
    args=parser.parse_args();command=args.command
    if command and command[0]=='--':command=command[1:]
    if not command:parser.error('An explicit command after -- is required')
    watch_parent()
    result=run_owned(command,args.output,cwd=args.cwd.resolve())
    print({key:result[key]for key in('status','returncode','termination_signal','stopped')},flush=True)
    code=result['returncode']
    return code if code>=0 else 128-code


if __name__=='__main__':raise SystemExit(main())

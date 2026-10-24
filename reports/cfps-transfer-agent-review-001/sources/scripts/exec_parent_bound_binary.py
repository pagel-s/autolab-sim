"""Replace this owned child with a hash-pinned binary, retaining parent-death SIGTERM."""
import argparse
import ctypes
import hashlib
import os
from pathlib import Path
import signal
import sys


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--sha256',required=True);p.add_argument('command',nargs=argparse.REMAINDER);a=p.parse_args();command=a.command
    if command and command[0]=='--':command=command[1:]
    if not command:p.error('Explicit executable required')
    expected=os.environ.pop('AUTOLAB_OWNED_COMMAND_PARENT_PID',None)
    if expected is None or not expected.isdecimal()or int(expected)<=1 or os.getppid()!=int(expected):raise ValueError('Exact owning parent required')
    binary=Path(command[0]).resolve()
    if hashlib.sha256(binary.read_bytes()).hexdigest()!=a.sha256:raise ValueError('Pinned native executable digest changed')
    libc=ctypes.CDLL(None,use_errno=True)
    if libc.prctl(1,signal.SIGTERM,0,0,0)!=0:raise OSError(ctypes.get_errno(),'Cannot bind executable lifetime to owning parent')
    if os.getppid()!=int(expected):raise ValueError('Owning parent exited before native executable binding')
    os.execv(str(binary),[str(binary),*command[1:]])


if __name__=='__main__':main()

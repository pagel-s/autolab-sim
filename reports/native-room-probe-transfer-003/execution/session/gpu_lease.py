"""Process-lifetime GPU lease, explicitly inherited by owned GPU children.

Linux flock locks belong to an open file description. Closing a parent copy must
not unlock a live child's copy; never issue LOCK_UN on a shared inherited lease.
"""
import fcntl
import os
import select
import signal
import threading
from pathlib import Path

ENVIRONMENT_KEY='AUTOLAB_GPU_LEASE_FD'
PARENT_KEY='AUTOLAB_GPU_PARENT_PID'


def watch_owning_parent(on_exit=None):
    """Interrupt an owned worker if its coordinator dies; preserve finally logs."""
    value=os.environ.get(PARENT_KEY)
    if value is None:return None
    if not value.isdecimal() or int(value)<=1:raise ValueError('Invalid owning parent PID')
    expected=int(value)
    if os.getppid()!=expected:raise RuntimeError('Owning coordinator exited before worker startup')
    descriptor=os.pidfd_open(expected)
    def watch():
        try:
            poll=select.poll();poll.register(descriptor,select.POLLIN);poll.poll()
            if on_exit is None:os.kill(os.getpid(),signal.SIGINT)
            else:on_exit()
        finally:os.close(descriptor)
    thread=threading.Thread(target=watch,name='gpu-owning-parent-watch',daemon=True);thread.start()
    return thread


class GpuLease:
    def __init__(self,path,*,inherited_fd=None):
        self.path=Path(path).resolve();self.inherited_fd=inherited_fd;self.fd=None

    @classmethod
    def from_environment(cls,path,*,legacy_flock=False):
        path=Path(path).resolve();value=os.environ.get(ENVIRONMENT_KEY)
        if value is not None:
            if not value.isdecimal():raise ValueError('Invalid inherited GPU lease descriptor')
            return cls(path,inherited_fd=int(value))
        if legacy_flock and path.exists():
            # Standalone CLI compatibility with `flock path command` only.
            # Call before opening any own lease; generic users do not scan FDs.
            target=path.stat()
            for entry in Path('/proc/self/fd').iterdir():
                try:stat=os.fstat(int(entry.name))
                except (OSError,ValueError):continue
                if (stat.st_dev,stat.st_ino)==(target.st_dev,target.st_ino):
                    return cls(path,inherited_fd=int(entry.name))
        return cls(path)

    def acquire(self,*,blocking=True):
        if self.fd is not None:raise RuntimeError('GPU lease already acquired')
        self.path.parent.mkdir(parents=True,exist_ok=True)
        if self.inherited_fd is not None:
            target=self.path.stat();actual=os.fstat(self.inherited_fd)
            if (target.st_dev,target.st_ino)!=(actual.st_dev,actual.st_ino):
                raise ValueError('Inherited descriptor does not identify the GPU lease')
            fd=os.dup(self.inherited_fd)
            mode=fcntl.LOCK_EX|fcntl.LOCK_NB
        else:
            fd=os.open(self.path,os.O_RDWR|os.O_CREAT,0o600)
            mode=fcntl.LOCK_EX|(0 if blocking else fcntl.LOCK_NB)
        try:fcntl.flock(fd,mode)
        except BaseException:os.close(fd);raise
        self.fd=fd
        return self

    def child_options(self,environment=None,*,watch_parent=True):
        if self.fd is None:raise RuntimeError('Acquire the GPU lease before spawning a child')
        env={**(os.environ if environment is None else environment),ENVIRONMENT_KEY:str(self.fd)}
        if watch_parent:env[PARENT_KEY]=str(os.getpid())
        else:env.pop(PARENT_KEY,None)
        return dict(pass_fds=(self.fd,),env=env)

    def metadata(self):
        if self.fd is None:raise RuntimeError('GPU lease not acquired')
        return dict(path=str(self.path),holder_pid=os.getpid(),descriptor=self.fd,
                    inherited=self.inherited_fd is not None,release='Close descriptor; inherited children retain protection until exit')

    def close(self):
        if self.fd is not None:
            os.close(self.fd);self.fd=None

    def __enter__(self):return self.acquire()
    def __exit__(self,*args):self.close()

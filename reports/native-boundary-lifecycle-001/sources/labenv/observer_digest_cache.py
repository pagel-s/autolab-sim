"""Bounded read-only digest reuse for the local human evidence observer.

Every lookup checks current device/inode/size/mtime/ctime. Changed or missing
files never inherit a prior digest. Reads spanning a mutation are retried rather
than cached. This relies on normal local filesystem metadata, not an adversarial
filesystem or immutable storage. Scientific evaluators do not use this cache.
"""
from collections import OrderedDict
import hashlib
from pathlib import Path
import threading


class DigestCache:
    def __init__(self,capacity=8192):
        self.capacity=capacity;self._values=OrderedDict();self._lock=threading.Lock()
        self.hits=0;self.reads=0;self.bytes_read=0

    @staticmethod
    def identity(path):
        s=path.stat();return s.st_dev,s.st_ino,s.st_size,s.st_mtime_ns,s.st_ctime_ns

    def sha256(self,path):
        path=Path(path).absolute();key=str(path)
        for _ in range(3):
            before=self.identity(path)
            with self._lock:
                cached=self._values.get(key)
                if cached is not None and cached[0]==before:
                    self._values.move_to_end(key);self.hits+=1;return cached[1]
            raw=path.read_bytes();after=self.identity(path)
            with self._lock:self.reads+=1;self.bytes_read+=len(raw)
            if before!=after or len(raw)!=before[2]:continue
            digest=hashlib.sha256(raw).hexdigest()
            with self._lock:
                self._values[key]=(after,digest);self._values.move_to_end(key)
                while len(self._values)>self.capacity:self._values.popitem(last=False)
            return digest
        raise OSError('Observer evidence changed during repeated digest reads')

    def metrics(self):
        with self._lock:return dict(entries=len(self._values),capacity=self.capacity,hits=self.hits,reads=self.reads,bytes_read=self.bytes_read)


OBSERVER_DIGESTS=DigestCache()
sha256_file=OBSERVER_DIGESTS.sha256

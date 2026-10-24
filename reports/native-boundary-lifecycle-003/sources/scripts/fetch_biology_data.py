"""Fetch just the pinned authors' data file; no source repository checkout needed."""
import hashlib
from pathlib import Path
from urllib.request import urlopen
from recorded_biology import ROOT, MEMBER, SOURCE, SHA256
if __name__ == '__main__':
    with urlopen(SOURCE,timeout=60) as response: raw=response.read()
    if hashlib.sha256(raw).hexdigest()!=SHA256:raise ValueError('download checksum mismatch')
    out=ROOT/'.cache/active_learning_cell_free'/MEMBER
    out.parent.mkdir(parents=True,exist_ok=True);out.write_bytes(raw)
    print(out)

"""Fetch the pinned public OSF result file without executing downloaded content."""
import hashlib,os,tempfile,urllib.request
from pathlib import Path
from recorded_semiconductor import ROOT,SOURCE,SHA256

def main():
 target=ROOT/'.cache/datasets/Photocurrent_gains_MAPbBrI.csv'
 if target.exists():
  if hashlib.sha256(target.read_bytes()).hexdigest()!=SHA256:raise ValueError('existing cache checksum mismatch')
  print('Verified cached semiconductor measurements');return
 with urllib.request.urlopen(SOURCE,timeout=60) as response:raw=response.read(1_000_001)
 if len(raw)>1_000_000 or hashlib.sha256(raw).hexdigest()!=SHA256:raise ValueError('download size or checksum mismatch')
 target.parent.mkdir(exist_ok=True,parents=True)
 with tempfile.NamedTemporaryFile(dir=target.parent,delete=False) as f:f.write(raw);temporary=Path(f.name)
 os.replace(temporary,target);print('Downloaded and verified semiconductor measurements')
if __name__=='__main__':main()

"""Small, deterministic run-start manifest for development evidence."""
import hashlib,subprocess
from pathlib import Path

def source_manifest():
 root=Path(__file__).resolve().parents[1]
 paths=sorted(list((root/'labenv').glob('*.py'))+list((root/'scripts').glob('*.py'))+list((root/'configs').glob('*.json'))+list((root/'assets').glob('*.usda')))
 return dict(commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=root,text=True).strip(),
             source_sha256={str(p.relative_to(root)):hashlib.sha256(p.read_bytes()).hexdigest() for p in paths})

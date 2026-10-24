"""Restore exact large diagnostic SDK copies from an already installed runtime."""
import hashlib,json
from pathlib import Path
root=Path(__file__).resolve().parents[2]
manifest=json.loads(Path(__file__).with_name('external-runtime-artifacts.json').read_text())
for item in manifest['artifacts']:
 source=(root/item['restore_from']).resolve();target=root/item['path']
 if not source.is_relative_to(root/'vendor')or not target.resolve().is_relative_to(root/'reports'):raise ValueError('Runtime restoration path escaped checkout')
 if hashlib.file_digest(source.open('rb'),'sha256').hexdigest()!=item['sha256']:raise ValueError('Installed runtime differs from diagnostic pin')
 if target.exists():
  if hashlib.file_digest(target.open('rb'),'sha256').hexdigest()!=item['sha256']:raise ValueError('Refuse overwriting different retained evidence')
 else:
  target.parent.mkdir(parents=True,exist_ok=True)
  with source.open('rb')as src,target.open('xb')as dst:
   while chunk:=src.read(1048576):dst.write(chunk)
 print(item['path'])

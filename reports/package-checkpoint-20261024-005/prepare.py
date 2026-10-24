from pathlib import Path
import json,hashlib,datetime,subprocess
ROOT=Path(__file__).resolve().parents[2];OUT=Path(__file__).resolve().parent
app=['README.md','docs/expansion-status.md','docs/expansion-runbook.md','tests/test_parent_bound_binary.py','labenv/contact_cycle_observer_v1.py','scripts/serve_contact_cycles_v1.py','scripts/serve_contact_cycles_v2.py','viewer/contact-cycle-v1.html','viewer/contact-cycle-v1.js','viewer/contact-cycle-v2.html','viewer/vendor/three-r128.min.js','tests/test_contact_cycle_observer_v1.py','tests/test_contact_cycle_observer_v2.py','docs/contact-cycle-observer-v1.md','docs/contact-cycle-observer-v2.md','labenv/contact_short_cycle_construction_v3.py','scripts/probe_native_contact_construction_cpu_v3.py','scripts/probe_native_contact_short_cycle_cpu_v3.py','tests/test_contact_short_cycle_construction_v3.py','docs/contact-short-cycle-construction-v3.md','labenv/contact_short_cycle_audit_v3.py','scripts/assess_native_contact_short_cycle_cpu_v3.py','tests/test_contact_short_cycle_audit_v3.py','docs/contact-short-cycle-independent-audit-v3.md','labenv/software_module_qualification_v1.py','scripts/qualify_software_isolated_modules_v1.py','tests/test_software_module_qualification_v1.py','docs/python-module-isolated-qualification-v1.md','reports/package-checkpoint-20261024-004/delivery.json']
patterns=['contact-cycle-observer-*','contact-cycle-responsive-*','hackathon-frontier-readiness-review-001','native-contact-construction-*','native-contact-mass-construction-diagnosis-001','native-contact-short-cycle-audit-v3-*','native-contact-short-cycle-cpu-002','native-contact-short-cycle-cpu-v2-*','parent-proc-observation-repair-001','python-biology-source-panel-diagnostic-001','python-module-isolation-*','python-runtime-full-assessment-007','python-runtime-full-assessment-008','python-runtime-independent-review-007','python-runtime-independent-review-008','software-module-qualification-*','software-qualification-170','software-qualification-171','native-physics-queue-review-004']
paths={ROOT/p for p in app}
for pat in patterns:
 for folder in (ROOT/'reports').glob(pat):
  if folder.is_dir():paths.update(p for p in folder.rglob('*')if p.is_file())
for owner in ('143','146','147'):
 folder=ROOT/f'reports/development-owned-qualification-{owner}'
 paths.update(p for p in folder.rglob('*')if p.is_file() and 'command' not in p.relative_to(folder).parts)
files=[];excluded=[]
for p in sorted(paths):
 n=str(p.relative_to(ROOT));parts=p.parts
 if any(x in ('__pycache__','.git','warp-cpu-cache','kernel-cache')for x in parts)or p.suffix in ('.pyc','.so','.o','.a'):
  excluded.append(n);continue
 b=p.read_bytes()
 if b[:4]==b'\x7fELF':raise ValueError('ELF refused '+n)
 if len(b)>50_000_000:raise ValueError('Oversize refused '+n)
 for token in (b'-----BEGIN OPENSSH PRIVATE KEY-----',b'-----BEGIN RSA PRIVATE KEY-----',b'-----BEGIN EC PRIVATE KEY-----'):
  if token in b:raise ValueError('Private key marker refused '+n)
 files.append(dict(path=n,bytes=len(b),sha256=hashlib.sha256(b).hexdigest()))
manifest=dict(schema_version='reviewed-development-package-1',recorded_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),scope='Completed rejected143 CPUcycles and actual independent mass/host failure; retained170/171software failures and boundeddiagnostic; reviewed correctedconstructor/audit and isolatedqualifier source; actual responsive147read-only replay2601HTTP/13browser/2228independentchecks; point-timeGPUqueue004. Active172 and future144/145 outputs excluded. No scientific/numerical/runtime-repair success claimed.',file_count=len(files),total_bytes=sum(x['bytes']for x in files),files=files,excluded=excluded)
(OUT/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
(OUT/'paths.nul').write_bytes(b''.join(x['path'].encode()+b'\0'for x in files))
print(dict(files=len(files),bytes=manifest['total_bytes'],excluded=len(excluded)))

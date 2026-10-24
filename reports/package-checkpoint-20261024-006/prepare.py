from pathlib import Path
import json,hashlib,datetime
ROOT=Path(__file__).resolve().parents[2];OUT=Path(__file__).resolve().parent
app=['README.md','docs/expansion-status.md','docs/expansion-runbook.md','reports/package-checkpoint-20261024-005/delivery.json','labenv/contact_short_cycle_audit_v4.py','scripts/assess_native_contact_short_cycle_cpu_v4.py','tests/test_contact_short_cycle_audit_v4.py','docs/contact-short-cycle-independent-audit-v4.md','labenv/contact_cycle_observer_v2.py','scripts/serve_contact_cycles_v3.py','tests/test_contact_cycle_observer_v3.py','viewer/contact-cycle-v3.html','viewer/contact-cycle-v2.js','docs/contact-cycle-observer-v3.md']
app += ['labenv/contact_short_cycle_audit_v5.py','scripts/assess_native_contact_short_cycle_cpu_v5.py','tests/test_contact_short_cycle_audit_v5.py','docs/contact-short-cycle-independent-audit-v5.md','labenv/contact_cycle_observer_v3.py','scripts/serve_contact_cycles_v4.py','tests/test_contact_cycle_observer_v4.py','docs/contact-cycle-observer-v4.md']
patterns=['contact-cycle-provenance-*','native-contact-short-cycle-v4-*','native-contact-short-cycle-audit-v4-*','native-contact-short-cycle-cpu-003','native-contact-short-cycle-cpu-v3-*','native-contact-construction-cpu-001','native-contact-construction-independent-001','native-contact-construction-v3-admission-preflight-002','native-contact-construction-v3-independent-metadata-review-001','native-contact-v3-root-admission-001','native-contact-v3-owned-launch-design-001','python-runtime-full-assessment-009','python-runtime-independent-review-009','software-qualification-172','frontier-diffraction-next-capability-review-001','native-corrected-provider-integration-review-001','postterminal-v4-root-source-review-001']
patterns += ['python-runtime-full-assessment-010','python-runtime-independent-review-010','software-qualification-173','native-contact-short-cycle-cpu-v4-*','native-contact-short-cycle-v5-*','native-contact-short-cycle-audit-v5-*','contact-cycle-comparison-provenance-*','postterminal-v5-root-source-review-001','diffraction-physics-runtime-00[123]','diffraction-atomic-diagnostic-00[12]','diffraction-physics-readiness-001']
patterns += ['native-physics-queue-review-005','postterminal-v4-actual-admission-001']
patterns += ['python-runtime-full-assessment-011','python-runtime-independent-review-011','software-qualification-174']
patterns += ['native-contact-short-cycle-cpu-v5-*']
patterns += ['contact-cycle-observer-v4-service-*','contact-cycle-observer-v4-root-service-admission-001','contact-cycle-observer-service-003','contact-cycle-observer-catalog-002','contact-cycle-observer-http-003','contact-cycle-observer-browser-003']
paths={ROOT/n for n in app}
for pattern in patterns:
 for folder in (ROOT/'reports').glob(pattern):
  if folder.is_dir():paths.update(p for p in folder.rglob('*')if p.is_file())
for owner in ('144','145','148'):
 folder=ROOT/f'reports/development-owned-qualification-{owner}'
 paths.update(p for p in folder.rglob('*')if p.is_file())
files=[];excluded=[]
for path in sorted(paths):
 name=str(path.relative_to(ROOT))
 if path.is_symlink():raise ValueError('Unexpected symlink '+name)
 if any(x in ('__pycache__','.git','warp-cpu-cache','kernel-cache')for x in path.parts)or path.suffix in ('.pyc','.o','.a'):
  excluded.append(dict(path=name,reason='Generated cache/object, not reviewed source or raw experimental record'));continue
 data=path.read_bytes();digest=hashlib.sha256(data).hexdigest()
 if data[:4]==b'\x7fELF' or path.suffix=='.so':
  if '/frozen/vendor/'not in name and '/frozen/.cache/'not in name:raise ValueError('Unexpected executable/library '+name)
  excluded.append(dict(path=name,bytes=len(data),sha256=digest,reason='External installed runtime binary retained locally and hash-pinned by experiment; not redistributed in Git'));continue
 if len(data)>50_000_000:raise ValueError('Oversize nonruntime input '+name)
 for marker in (b'-----BEGIN OPENSSH PRIVATE KEY-----',b'-----BEGIN RSA PRIVATE KEY-----',b'-----BEGIN EC PRIVATE KEY-----'):
  if marker in data:raise ValueError('Private key marker refused '+name)
 files.append(dict(path=name,bytes=len(data),sha256=digest))
manifest=dict(schema_version='reviewed-development-package-1',recorded_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),scope='Complete172/173/174newarchitecture and independent144staticreadback; actual145rawcycles, originalV3/V4refusals and successful bounded postterminalV5 assessment; actual148/8812 read-only replay with2597HTTP/15browser/35independent checks; bounded diffraction geometry infrastructure. Owner148 is a point-in-time live-service snapshot, not terminal closure. Fullruntimebinary copies remainlocallyretained/hashrecorded, notredistributed. Later provider/diffraction-forward candidates excluded.',file_count=len(files),total_bytes=sum(r['bytes']for r in files),files=files,excluded=excluded)
(OUT/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n');(OUT/'paths.nul').write_bytes(b''.join(r['path'].encode()+b'\0'for r in files));print(dict(files=len(files),bytes=manifest['total_bytes'],excluded=len(excluded)))

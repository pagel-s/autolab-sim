from pathlib import Path
import json,hashlib,subprocess,datetime,stat
OUT=Path(__file__).resolve().parent;ROOT=OUT.parents[1]
d=json.loads((OUT/'manifest.json').read_text());rows={}
for line in subprocess.check_output(['git','ls-files','--stage','-z'],cwd=ROOT).split(b'\0'):
 if not line:continue
 metadata,name=line.split(b'\t',1);mode,oid,stage=metadata.decode().split();rows[name.decode()]=(mode,oid,stage)
errors=[]
for row in d['files']:
 p=ROOT/row['path'];b=p.read_bytes();gitsha=hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest();mode='100755'if p.stat().st_mode&0o111 else'100644'
 if hashlib.sha256(b).hexdigest()!=row['sha256'] or rows.get(row['path'])!=(mode,gitsha,'0'):errors.append(row['path'])
allowed={r['path']for r in d['files']}|{str(p.relative_to(ROOT))for p in OUT.iterdir()if p.is_file()}
staged=set(subprocess.check_output(['git','diff','--cached','--name-only','-z'],cwd=ROOT).decode().split('\0'))-{''};foreign=sorted(staged-allowed)
r={'status':'passed'if not errors and not foreign else'failed','utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'manifest_file_count':len(d['files']),'current_bytes_and_canonical_git_blob_mode_all_match':not errors,'mismatch_paths':errors,'foreign_staged_paths':foreign,'staged_changed_file_count':len(staged),'mutable_GPU_owner_roots_excluded':not any(p.startswith('reports/development-owned-qualification-'+owner+'/')for p in staged for owner in ('078','079','113','116','124'))}
(OUT/'staged-payload-check.json').write_text(json.dumps(r,indent=2)+'\n');print(r);raise SystemExit(0 if r['status']=='passed' else 1)

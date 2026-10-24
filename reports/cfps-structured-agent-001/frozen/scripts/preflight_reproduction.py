"""Read-only teammate preflight. Does not install software or change permissions."""
import argparse,hashlib,importlib.metadata,json,platform,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);a=p.parse_args()
def command(args):
    try:
        r=subprocess.run(args,cwd=ROOT,capture_output=True,text=True,timeout=20)
        return dict(returncode=r.returncode,stdout=r.stdout.strip(),stderr=r.stderr.strip())
    except (OSError,subprocess.TimeoutExpired) as e:return dict(error=str(e))
versions={}
for package in ('isaacsim','torch','transformers','warp-lang','imageio-ffmpeg','gymnasium'):
    try:versions[package]=importlib.metadata.version(package)
    except importlib.metadata.PackageNotFoundError:versions[package]=None
report=dict(python=platform.python_version(),executable=sys.executable,packages=versions,
            git=command(['git','rev-parse','HEAD']),isaaclab_revision=command(['git','-C','vendor/IsaacLab','rev-parse','HEAD']),
            gpus=command(['nvidia-smi','--query-gpu=name,memory.total,driver_version','--format=csv,noheader']),
            container_access=command(['docker','ps','--format','{{.Names}}']),
            files={})
for file in ('benchmarks/full-cell-measurement-validity-v1.json','benchmarks/vision-baseline-v1.json','configs/materials.multi.environment.json','configs/biology.multi.environment.json'):
    path=ROOT/file;report['files'][file]=dict(exists=path.exists(),sha256=hashlib.sha256(path.read_bytes()).hexdigest() if path.exists() else None)
report['ready_for_physical_smoke']=bool(versions['isaacsim'] and versions['torch'] and report['gpus'].get('returncode')==0)
report['limitations']='Preflight only. Another host must execute its own contract and physical smoke case before portability is established.'
a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report,indent=2))

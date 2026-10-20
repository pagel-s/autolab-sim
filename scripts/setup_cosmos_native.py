"""Install the isolated official native Cosmos reasoner runtime; refuse to replace a venv."""
import os,subprocess,json,re,argparse
from pathlib import Path
root=Path(__file__).resolve().parents[1];env={**os.environ,'UV_CACHE_DIR':str(root/'.cache/uv-cosmos'),'UV_PYTHON_INSTALL_DIR':str(root/'.cache/python-cosmos'),'UV_LINK_MODE':'copy'}
parser=argparse.ArgumentParser();parser.add_argument('--transformers-revision',default='4321355eeae7934bba83fce43269345c5f17feda');args=parser.parse_args()
revision=args.transformers_revision
assert re.fullmatch('[0-9a-f]{40}',revision)
venv=root/'.venv-cosmos3'
if venv.exists():raise SystemExit('Existing Cosmos environment preserved; inspect it before reinstalling')
subprocess.run(['uv','venv',str(venv),'--python','3.13','--seed','--managed-python'],env=env,check=True)
subprocess.run(['uv','pip','install','--python',str(venv/'bin/python'),'--torch-backend','cu130','accelerate','av','pillow','safetensors>=0.8.0','torch','torchvision==0.25.0','transformers @ https://github.com/huggingface/transformers/archive/'+revision+'.tar.gz'],env=env,check=True)
freeze=subprocess.check_output(['uv','pip','freeze','--python',str(venv/'bin/python')],env=env,text=True)
(root/'reports/cosmos-native-runtime.json').write_text(json.dumps(dict(transformers_revision=revision,environment=str(venv),dependencies=freeze,recipe='vendor/cosmos/cookbooks/cosmos3/reasoner/run_with_transformers.ipynb',status='installed_not_inference_qualified'),indent=2)+'\n')
print('NATIVE_COSMOS_INSTALLED',revision,flush=True)

"""Download a pinned open model for reproducible local policy evaluation."""
from pathlib import Path
from huggingface_hub import snapshot_download
ROOT=Path(__file__).resolve().parents[1]
if __name__=='__main__':
 print(snapshot_download('Qwen/Qwen2.5-1.5B-Instruct',revision='989aa7980e4cf806f80c7fef2b1adb7bc71aa306',
    allow_patterns=['*.json','*.safetensors','*.txt','*.jinja'],cache_dir=str(ROOT/'.cache/models')))

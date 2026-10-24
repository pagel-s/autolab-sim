"""Serve a portable recorded replay using only the Python standard library."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from labenv.portable_replay import serve_main

if __name__ == '__main__':
    raise SystemExit(serve_main())

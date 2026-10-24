"""Serve actual development evidence; no model, GPU or device operations."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT))
from labenv.development_observatory_v1 import ASSETS, load_catalog, server
from labenv.owned_command import watch_parent


def main():
    watch_parent(); p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--output', type=Path, required=True); p.add_argument('--port', type=int, default=8806)
    p.add_argument('--catalog', type=Path)
    a = p.parse_args(); out = a.output.resolve()
    if not out.is_relative_to(ROOT/'reports') or not 1024 <= a.port <= 65535:
        p.error('Fresh reports output and unprivileged port required')
    out.mkdir(parents=True, exist_ok=False)
    paths = [Path(__file__), ROOT/'labenv/development_observatory_v1.py', ROOT/'labenv/owned_command.py',
             *[ROOT/name for name, _ in ASSETS.values()]]
    catalog = None
    if a.catalog is not None:
        path = a.catalog.resolve()
        if not path.is_relative_to(ROOT): p.error('Catalog must be inside this checkout')
        catalog = load_catalog(path); paths.append(path)
    hashes = {}
    for path in paths:
        raw = path.read_bytes(); relative = path.relative_to(ROOT)
        target = out/'sources'/relative; target.parent.mkdir(parents=True, exist_ok=True); target.write_bytes(raw)
        hashes[str(relative)] = hashlib.sha256(raw).hexdigest()
    def guard():
        if any(hashlib.sha256((ROOT/name).read_bytes()).hexdigest() != sha for name, sha in hashes.items()):
            raise ValueError('An admitted observatory source changed')
    web = server(a.port, source_guard=guard, catalog=catalog)
    (out/'service.json').write_text(json.dumps(dict(status='bound', port=a.port, source_sha256=hashes,
        read_only=True, starts_model_or_physics=False), indent=2)+'\n')
    web.serve_forever()


if __name__ == '__main__': main()

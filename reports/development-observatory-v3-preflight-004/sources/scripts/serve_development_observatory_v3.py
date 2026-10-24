"""Fresh owned evidence-state observer; no model, GPU, instrument or mutable controls."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT))
from labenv.development_observatory_v1 import ASSETS as V1_ASSETS, load_catalog
from labenv.development_observatory_v3 import ASSETS, server
from labenv.development_observatory_v2 import ASSETS as V2_ASSETS
from labenv.owned_command import watch_parent


def main():
    watch_parent()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--catalog', type=Path, required=True)
    parser.add_argument('--port', type=int, default=8809)
    args = parser.parse_args()
    out, catalog_path = args.output.resolve(), args.catalog.resolve()
    if not out.is_relative_to(ROOT/'reports') or not catalog_path.is_relative_to(ROOT) or not 1024 <= args.port <= 65535:
        parser.error('Fresh reports output, in-checkout catalog and unprivileged port required')
    catalog = load_catalog(catalog_path)
    out.mkdir(parents=True, exist_ok=False)
    paths = [Path(__file__), ROOT/'labenv/development_observatory_v3.py', ROOT/'labenv/public_evidence_view_v1.py', ROOT/'labenv/development_observatory_v2.py',
        ROOT/'labenv/development_observatory_v1.py', ROOT/'labenv/owned_command.py',
        catalog_path, *[ROOT/name for name, _ in ASSETS.values()],
        *[ROOT/name for name, _ in V1_ASSETS.values()], *[ROOT/name for name, _ in V2_ASSETS.values()]]
    hashes = {}
    for path in paths:
        raw = path.read_bytes(); relative = path.relative_to(ROOT)
        target = out/'sources'/relative
        target.parent.mkdir(parents=True, exist_ok=True); target.write_bytes(raw)
        hashes[str(relative)] = hashlib.sha256(raw).hexdigest()
    def guard():
        if any(hashlib.sha256((ROOT/name).read_bytes()).hexdigest() != expected for name, expected in hashes.items()):
            raise ValueError('An admitted observer source changed')
    web = server(args.port, ROOT, source_guard=guard, catalog=catalog)
    (out/'service.json').write_text(json.dumps(dict(status='bound', port=args.port,
        source_sha256=hashes, read_only=True, starts_model_or_physics=False,
        renderer='development-observatory-3', evidence_contract='development-observatory-3'), indent=2)+'\n')
    web.serve_forever()


if __name__ == '__main__': main()

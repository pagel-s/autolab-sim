"""Start the facility operational-contract API; does not start Isaac."""
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from labenv.facility import Facility, load_facility
from labenv.facility_api import FacilityAPI, action_schema
from labenv.http_api import serve


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--config', default='configs/facilities/materials.facility.json')
    p.add_argument('--port', type=int, default=8783)
    a = p.parse_args()
    env = Facility(load_facility(a.config))
    api = FacilityAPI(env)
    out = ROOT/'reports/facility-server'/datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
    out.mkdir(parents=True)
    (out/'configuration.json').write_text(json.dumps(env.c, indent=2)+'\n')
    episode = 0

    def save():
        (out/f'episode-{episode:04d}.json').write_text(json.dumps(env.report(), indent=2)+'\n')

    def reset():
        nonlocal episode
        save()
        episode += 1
        result = api.reset()
        save()
        return result

    print('Evidence mode: operational_contract; mobile physics is not connected.', flush=True)
    try:
        save()
        serve(api, reset, a.port, save, action_schema)
    finally:
        save()


if __name__ == '__main__':
    main()

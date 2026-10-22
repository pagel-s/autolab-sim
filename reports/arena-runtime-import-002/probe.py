"""Import the installed, explicitly approved upstream runner without a simulation app."""
from datetime import datetime, timezone
import hashlib
import inspect
import json
import os
from pathlib import Path
import sys
import traceback

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / 'vendor/IsaacLab-Arena'))
report = dict(status='running', physical_qualification=False,
              simulation_app_requested=False, cuda_devices_hidden=os.environ.get('CUDA_VISIBLE_DEVICES') == '',
              eula_approval_sha256=hashlib.sha256((OUT / 'approval.json').read_bytes()).hexdigest(),
              started_utc=datetime.now(timezone.utc).isoformat(), source_sha256={})
try:
    assert os.environ.get('OMNI_KIT_ACCEPT_EULA') == 'YES'
    from isaaclab_arena.evaluation.policy_runner import rollout_policy
    from isaaclab_arena.policy.policy_base import PolicyBase
    from integrations.arena.furnished_room import ArenaRoomBatch, FurnishedRoomReferencePolicy
    for value in (rollout_policy, PolicyBase, ArenaRoomBatch, FurnishedRoomReferencePolicy):
        path = Path(inspect.getfile(value)).resolve()
        report['source_sha256'][str(path.relative_to(ROOT))] = hashlib.sha256(path.read_bytes()).hexdigest()
    report.update(status='imported', upstream_runner=rollout_policy.__module__ + '.' + rollout_policy.__name__,
                  bridge_policy_is_upstream_subclass=issubclass(FurnishedRoomReferencePolicy, PolicyBase))
except BaseException as exc:
    report.update(status='failed', error=repr(exc), traceback=traceback.format_exc())
    raise
finally:
    report['finished_utc'] = datetime.now(timezone.utc).isoformat()
    (OUT / 'qualification.json').write_text(json.dumps(report, indent=2) + '\n')
    print('ARENA IMPORT', report['status'], flush=True)

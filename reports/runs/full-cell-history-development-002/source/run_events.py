"""Atomic human-facing progress snapshots; never an input to benchmark agents."""
from datetime import datetime, timezone
import json
from pathlib import Path


def publish_progress(directory, *, phase, command=None, feedback=None, model_calls=0, **fields):
    directory = Path(directory)
    data = dict(updated_at_utc=datetime.now(timezone.utc).isoformat(), phase=phase,
                command=command, feedback=feedback, model_calls=model_calls, **fields)
    temporary = directory/'live.tmp'
    temporary.write_text(json.dumps(data, allow_nan=False)+'\n')
    temporary.replace(directory/'live.json')

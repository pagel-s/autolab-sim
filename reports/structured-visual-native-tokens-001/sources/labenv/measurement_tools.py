"""Bounded access to measurements already released by the public environment.

No backend or dataset access. Handles denote stored results, never new physical
replicates. Analysis agents can page these values without receiving the entire
series in a prompt. This store is scoped to an agent session, not a filesystem.
"""
from copy import deepcopy
import json
import hashlib

class PublicMeasurementStore:
    FIELDS = frozenset(('curve', 'wells', 'formulations', 'groups'))

    def __init__(self, *, max_results=128, max_bytes=64*1024*1024):
        if any(type(v) is not int or v <= 0 for v in (max_results, max_bytes)):
            raise ValueError('measurement storage limits must be positive integers')
        self._results = {}
        self._digests = {}
        self._bytes = 0
        self.max_results, self.max_bytes = max_results, max_bytes

    def capture(self, result):
        if not isinstance(result, dict):
            raise ValueError('public result must be an object')
        if any(not isinstance(value, list) for key, value in result.items() if key in self.FIELDS):
            raise ValueError('measurement series must be a list')
        try:
            encoded = json.dumps(result, sort_keys=True, allow_nan=False).encode()
        except (TypeError, ValueError) as exc:
            raise ValueError('measurement must contain finite JSON data') from exc
        digest = hashlib.sha256(encoded).hexdigest()
        handle = self._digests.get(digest, f'measurement-{len(self._results)}')
        summary = {}
        for key, value in result.items():
            if key in self.FIELDS:
                summary[key] = dict(measurement_handle=handle, field=key, rows=len(value),
                                    access='read_page', independent_replicate=False)
            else:
                summary[key] = deepcopy(value)
        if len(json.dumps(summary).encode()) > 8192:
            raise ValueError('measurement metadata exceeds prompt byte budget')
        if digest not in self._digests:
            if len(self._results) >= self.max_results or self._bytes+len(encoded) > self.max_bytes:
                raise ValueError('measurement storage budget exhausted')
            self._results[handle] = deepcopy(result)
            self._digests[digest] = handle
            self._bytes += len(encoded)
        return summary

    def read_page(self, handle, field, *, offset=0, limit=16):
        if not isinstance(handle, str) or handle not in self._results:
            raise ValueError('unknown released measurement')
        if not isinstance(field, str) or field not in self.FIELDS or field not in self._results[handle]:
            raise ValueError('unknown measurement series')
        if type(offset) is not int or offset < 0 or type(limit) is not int or not 1 <= limit <= 32:
            raise ValueError('offset must be nonnegative; limit must be 1..32')
        series = self._results[handle][field]
        if offset > len(series):
            raise ValueError('offset beyond end of series')
        rows = []
        for row in series[offset:offset+limit]:
            if len(json.dumps(rows+[row], allow_nan=False).encode()) > 8192:
                if not rows:
                    raise ValueError('single row exceeds page byte budget')
                break
            rows.append(deepcopy(row))
        end = offset+len(rows)
        return dict(measurement_handle=handle, field=field, offset=offset,
                    total_rows=len(series), rows=rows,
                    next_offset=end if end < len(series) else None)

    def feedback(self, info):
        """Compact operation-only model feedback; full API results are untouched."""
        if 'result' not in info:
            return deepcopy(info)
        return {**info, 'result': self.capture(info['result'])}

"""Persist selected actions before delivery, without inventing execution results."""
from copy import deepcopy
import json
from pathlib import Path


SCOPE='Policy selections and reset notifications only. Selection does not establish delivery, operational completion or scientific validity; compare native client journals separately.'


class PolicyTrace:
    def __init__(self,output=None):
        self.output=Path(output).resolve()if output is not None else None
        self.decisions=[];self.reset_events=[]
        if self.output is not None and self.output.exists():raise FileExistsError(self.output)
        self.save()

    def reset(self,ids):
        self.reset_events.append(deepcopy(ids));self.save()

    def select(self,rows):
        self.decisions.append(deepcopy(rows));self.save()

    def save(self):
        if self.output is None:return
        report=dict(schema_version='native-policy-selection-trace-1',scope=SCOPE,
            selections_establish_delivery=False,decisions=self.decisions,reset_events=self.reset_events)
        raw=json.dumps(report,indent=2,allow_nan=False)+'\n'
        temporary=self.output.with_name(self.output.name+'.tmp');temporary.write_text(raw);temporary.replace(self.output)

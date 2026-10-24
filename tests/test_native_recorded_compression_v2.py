"""Trace unchanged interlock inputs; no native physics inferred from fixtures."""
import json
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch
import numpy as np
from labenv.native_recorded_compression_v2 import TracedRecordedCompressionInstrument


class TracedRecordedCompressionTests(unittest.TestCase):
    def test_trace_preserves_actual_inputs_and_delegates_invalid_loading(self):
        with tempfile.TemporaryDirectory() as tmp:
            bridge=object.__new__(TracedRecordedCompressionInstrument)
            bridge.output=Path(tmp);bridge.report=dict(steps=80,recorded_loading_readbacks=[])
            bridge.config=dict(station='compression');bridge.network=dict(stations=[dict(id='compression',sample_position_m=[0.,0.,0.])])
            bridge.torch=SimpleNamespace(linalg=SimpleNamespace(vector_norm=np.linalg.norm))
            events=[];bridge.event=lambda world,**values:events.append(dict(world=world,**values))
            contacts=np.zeros((6,3));contacts[5,2]=.03
            state=dict(loaded_station='compression',recorded_cycle=dict(phase='verify_open',job_id='world-0-epoch-2-job-1'))
            # Verify-open before and after an actual loss are both retained.
            for step,contact in ((80,.03),(88,0.)):
                bridge.report['steps']=step;contacts[5,2]=contact
                with patch('labenv.native_recorded_compression_v1.NativeRecordedCompressionInstrument.handle',return_value=('refused','fixture-original-gate')) as parent:
                    result=bridge.handle(0,state,{'kind':'assay','recorded_compression':True},
                        sample_position=np.zeros(3),hand_position=np.array([-.3,0.,0.]),
                        contacts=contacts,jobs=object(),epoch=2)
                self.assertEqual(result,('refused','fixture-original-gate'))
                self.assertIs(parent.call_args.kwargs['contacts'],contacts)
                parent.assert_called_once()
            rows=bridge.report['recorded_loading_readbacks']
            self.assertEqual([r['pad_contact_N']for r in rows],[.03,0.])
            self.assertEqual([r['step']for r in rows],[80,88])
            self.assertEqual(len(events),2)
            for row in rows:
                retained=json.loads((bridge.output/row['artifact']['path']).read_bytes())
                self.assertEqual(retained,{k:v for k,v in row.items()if k!='artifact'})
            contacts[5,2]=99.
            self.assertEqual(rows[0]['raw_contact_vectors_N'][5][2],.03)


if __name__=='__main__':unittest.main()

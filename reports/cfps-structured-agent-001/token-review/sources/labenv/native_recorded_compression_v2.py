"""Retain actual loading inputs at every source/guard release boundary.

The source provider, physical interlocks and guard motion remain v1. This new
adapter makes their inputs independently inspectable; it generates no new
compression response or substitute contact observation.
"""
import math
from pathlib import Path
from .native_recorded_compression_v1 import (
    NativeRecordedCompressionInstrument, source_specimen_contract,
    write_json, relative_artifact)


class RecordedCompressionFactory:
    def __init__(self, specimens):
        self.contract=source_specimen_contract(specimens)

    def __call__(self, **context):
        return TracedRecordedCompressionInstrument(contract=self.contract, **context)


class TracedRecordedCompressionInstrument(NativeRecordedCompressionInstrument):
    def __init__(self, **context):
        super().__init__(**context)
        self.report['recorded_loading_readbacks']=[]

    def handle(self, i, state, command, *, sample_position, hand_position, contacts, jobs, epoch):
        cycle=state.get('recorded_cycle', {})
        phase=cycle.get('phase', 'initial_loading')
        if phase in ('initial_loading', 'verify_guard', 'wait', 'verify_open'):
            station=next(s for s in self.network['stations'] if s['id']==self.config['station'])
            row=dict(world=i,epoch=epoch,step=self.report['steps'],phase=phase,
                job_id=cycle.get('job_id') or cycle.get('parameters',{}).get('native_job_id'),
                loaded_station=state.get('loaded_station'),
                sample_position_m=sample_position.tolist(), hand_position_m=hand_position.tolist(),
                raw_contact_vectors_N=contacts.tolist(),
                position_error_m=math.dist(sample_position.tolist(),station['sample_position_m']),
                finger_contact_N=float(self.torch.linalg.vector_norm(contacts[:2])),
                pad_contact_N=float(self.torch.linalg.vector_norm(contacts[5])),
                robot_clear=bool(float(hand_position[0])<station['sample_position_m'][0]-.2),
                scope='Actual inputs supplied to the unchanged physical loading gate; not published curve forces')
            path=Path(self.output)/'recorded-loading-readbacks'/f'world-{i}-epoch-{epoch}-step-{self.report["steps"]}-{phase}.json'
            write_json(path,row)
            artifact=relative_artifact(path,self.output)
            self.report['recorded_loading_readbacks'].append(dict(**row,artifact=artifact))
            self.event(i,outcome='recorded_loading_readback',phase=phase,artifact=artifact,job_id=row['job_id'])
        return super().handle(i,state,command,sample_position=sample_position,
                              hand_position=hand_position,contacts=contacts,jobs=jobs,epoch=epoch)

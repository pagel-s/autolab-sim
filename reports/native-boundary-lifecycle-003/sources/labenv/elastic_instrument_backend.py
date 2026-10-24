"""Couple a numerically verified axial solver to a physically loaded device job.

Robot handling remains rigid-body physics. The instrument solves quasistatic
small-strain elasticity; it does not deform the rendered specimen or claim
fracture, dissipated energy, or experimental validation.
"""
from copy import deepcopy
from .balance_diagnostic_backend import BalanceDiagnosticBackend
from .elastic_process import solve_specimens

class ElasticInstrumentBackend(BalanceDiagnosticBackend):
    def reset(self,config,seed,fault,advance,record):
        self.elastic_specs=deepcopy(config['providers']['compress']['specimens'])
        if set(self.elastic_specs)!={s['id'] for s in config['samples']}:raise ValueError('Every physical specimen needs exactly one elastic specification')
        # Existing loader supports a no-source placeholder. The actual runtime
        # provider and public configuration remain the explicit elastic binding.
        internal=deepcopy(config);internal['providers']['compress']={'kind':'programmed_exposure','duration_s':2.,'temperature_C':20.}
        for sample in internal['samples']:sample.get('providers',{}).pop('compress',None)
        super().reset(internal,seed,fault,advance,record)
        self.config=deepcopy(config)
        self.process_events=[]

    def duration(self,step):
        return 2. if step=='compress' else super().duration(step)

    def result(self,sid,step,jid,device):
        if step!='compress':return super().result(sid,step,jid,device)
        if device!='compression':raise ValueError('Elastic assay requires the compression station')
        evidence=self.placement(sid,device,device)
        if not evidence.settled or not evidence.robot_clear or evidence.position_error_m>.002:raise RuntimeError('Elastic assay rejected: sample not physically loaded and clear')
        result=solve_specimens([self.elastic_specs[sid]],elements=64)[0]
        if not result['within_declared_small_strain_domain']:raise ValueError('Elastic assay outside verified small-strain domain')
        event=dict(sample_id=sid,job_id=jid,provenance='simulated_sensor',provider='warp_linear_axial_fem_v1',parameters=deepcopy(self.elastic_specs[sid]),**{k:v for k,v in result.items() if k!='provider'},physical_loading_evidence=vars(evidence),physics_step=self.physics_steps,
          interpretation='Simulated axial instrument readout; numerical verification only, no fracture or material discovery')
        self.process_events.append(deepcopy(event));return event

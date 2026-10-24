"""Fast contract-level training backend. Explicitly NOT contact physics."""
from workflow_runtime import Evidence

class SymbolicBackend:
    evidence_mode='contract_test'
    def reset(self,config,seed,fault,advance,record):
        self.config=config;self.fault=fault;self.advance=advance;self.injected=False
    def inspect(self,sid):return None if self.fault=='identity_uncertain' else sid
    def pick(self,*args):pass
    def place(self,sid,source,station,destination):
        failed=self.fault=='misaligned_load' and not self.injected
        self.injected=True
        return Evidence(sid,destination,True,True,.012 if failed else 0.,'symbolic_training')
    def readiness(self,sid,device,completed):return {g:True for g in self.config['devices'][device]['gates']}
    def duration(self,step):return self.config['providers'][step].get('duration_s',10.)
    def await_job(self,seconds):self.advance(seconds)
    def result(self,sid,step,jid,device):return dict(sample_id=sid,job_id=jid,provenance='synthetic_debug')
    def report(self):return {'backend':'symbolic_training','physics_validated':False}
    def close(self):pass

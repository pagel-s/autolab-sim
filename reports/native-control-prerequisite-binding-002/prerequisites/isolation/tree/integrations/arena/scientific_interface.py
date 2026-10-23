"""Public instrument commands over an Arena balance fixture.

This is instrument-level control, not a robot policy. Readings use simulated
contact sensors. Ground-truth mass is accessed only by ``evaluate``. A support
intervention invalidates previous readings, even if the physical predicate has
become true. The task reset event clears lineage for normal and automatic resets.
"""
import torch

class ScientificBalanceInterface:
    ACTIONS=('inspect_support','withdraw_support','reweigh','accept')
    def __init__(self,env):
        self.env=env
        self.reset()

    def reset(self,env_ids=None):
        if hasattr(self,'revision'):
            ids=slice(None) if env_ids is None else env_ids
            self.revision[ids]=0;self.reading_revision[ids]=-1;self.mass[ids]=float('nan');self.accepted[ids]=False
            return
        n=self.env.num_envs;device=self.env.device
        self.revision=torch.zeros(n,dtype=torch.long,device=device)
        self.reading_revision=torch.full((n,),-1,dtype=torch.long,device=device)
        self.mass=torch.full((n,),float('nan'),device=device)
        self.accepted=torch.zeros(n,dtype=torch.bool,device=device)

    def _forces(self):
        raw=self.env.scene.sensors['sample_contact'].data.normal_force_matrix_w
        if raw is None:raise RuntimeError('Contact sensor has no measurement')
        return raw.torch.sum(dim=1)

    def command(self,action,env_ids=None):
        """Command a selected set; omitted IDs preserve the batch-wide API."""
        if action not in self.ACTIONS:raise ValueError('Unknown instrument command')
        if env_ids is None:ids=torch.arange(self.env.num_envs,device=self.env.device)
        else:
            values=list(env_ids)
            if not values or any(type(i)is not int or i<0 or i>=self.env.num_envs for i in values) or len(set(values))!=len(values):
                raise ValueError('Environment IDs must be unique in-range integers')
            ids=torch.tensor(values,dtype=torch.long,device=self.env.device)
        if action=='inspect_support':
            return dict(external_contact_force_N=torch.linalg.vector_norm(self._forces()[ids,1],dim=-1).cpu().tolist())
        if action=='withdraw_support':
            support=self.env.scene['support']
            pose=support.data.root_pose_w.torch[ids].clone()
            pose[:,2]=self.env.scene.env_origins[ids,2]-.09
            support.write_root_pose_to_sim(pose,env_ids=ids)
            self.revision[ids]+=1;self.accepted[ids]=False
            return dict(outcome='commanded',measurement_invalidated=True,requires_settling=True)
        if action=='reweigh':
            self.mass[ids]=self._forces()[ids,0,2]/9.81
            self.reading_revision[ids]=self.revision[ids];self.accepted[ids]=False
            return dict(measured_mass_kg=self.mass[ids].cpu().tolist(),measurement_current=True)
        fresh=(self.reading_revision[ids]==self.revision[ids])&torch.isfinite(self.mass[ids])
        self.accepted[ids]=fresh
        return dict(accepted=fresh.cpu().tolist(),reason='Only fresh readings can be accepted; physical accuracy is scored independently')

    def evaluate(self,true_mass_kg):
        """Private evaluator evidence; never merge into the agent observation."""
        relative_error=torch.abs(self.mass/true_mass_kg-1)
        return dict(scientifically_valid=(self.accepted&(relative_error<=.05)).cpu().tolist(),relative_mass_error=relative_error.cpu().tolist(),accepted=self.accepted.cpu().tolist())

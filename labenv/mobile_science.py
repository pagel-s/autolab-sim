"""Same-world mobile delivery to a contact balance and numerical elastic assay.

The elastic instrument is an event-level GPU solver, not deformable contact.
Authored parameters are engineering inputs, not fitted material properties.
"""
import math
from .elastic_process import solve_specimens
PARAMETERS=dict(young_Pa=2e9,area_m2=.035*.03,length_m=.04,area_taper=0.)
class MobileScientificStation:
 def __init__(self,measure,choose=None,finish=None,inspect=None,intervene=None):
  self.measure=measure;self.choose=choose;self.finish=finish;self.inspect=inspect;self.intervene=intervene;self.mass=None;self.assay=None;self.events=[];self.accepted=False
 def observation(self):
  return dict(instrument='Contact load pad and numerical axial assay',parameters=PARAMETERS,measured_mass_kg=self.mass,assay=self.assay,validity_domain='Quasistatic axial elasticity, maximum strain <= 0.01; not fracture or energy absorption',completion='Obtain a valid mass and assay, then accept the specific elastic strain energy')
 def execute(self,command):
  action=command['action']
  if action=='inspect_support':
   if self.inspect is None:raise ValueError('Support inspection unavailable')
   return dict(outcome='accepted',inspection=self.inspect())
  if action=='withdraw_support':
   if self.intervene is None:raise ValueError('Support actuator unavailable')
   self.mass=None;self.assay=None;self.accepted=False
   return dict(outcome='accepted',intervention=self.intervene())
  if action=='weigh':
   self.mass=None;self.accepted=False
   measurement=self.measure()
   if not measurement['settled'] or not measurement['robot_clear']:return dict(outcome='rejected',reason='Sample must be settled and free of gripper support')
   self.mass=measurement['mass_kg'];self.accepted=False
   return dict(outcome='accepted',measurement=measurement)
  if action=='elastic_test':
   self.accepted=False
   result=solve_specimens([{**PARAMETERS,'force_N':command['force_N']}])[0]
   if not result['within_declared_small_strain_domain']:
    self.assay=None;return dict(outcome='rejected',reason='Outside declared small-strain domain',max_axial_strain=result['max_axial_strain'])
   self.assay=dict(**result,force_N=command['force_N']);self.accepted=False
   return dict(outcome='accepted',assay=self.assay)
  if action=='accept_result':
   if self.mass is None or self.mass<=0 or self.assay is None:raise ValueError('Current mass and valid assay required')
   self.accepted=True;return dict(outcome='accepted',specific_elastic_energy_J_per_kg=self.assay['elastic_strain_energy_J']/self.mass)
  raise ValueError('Unknown scientific station command')
 def run(self):
  for _ in range(12):
   options=[dict(action='weigh'),dict(action='elastic_test',force_N=-10.),dict(action='elastic_test',force_N=-100000.)]
   if self.mass is not None and self.assay is not None:options.append(dict(action='accept_result'))
   command=self.choose(options) if self.choose else (options[0] if self.mass is None else options[1] if self.assay is None else options[-1])
   result=self.execute(command);self.events.append(dict(command=command,feedback=result))
   if self.finish:self.finish(result)
   if self.accepted:return
  raise RuntimeError('Scientific station exhausted command budget')
 def evaluate(self,true_mass_kg):
  mass_error=abs(self.mass/true_mass_kg-1) if self.mass else None
  if self.assay:
   expected=.5*self.assay['force_N']**2*PARAMETERS['length_m']/(PARAMETERS['young_Pa']*PARAMETERS['area_m2'])
   energy_error=abs(self.assay['elastic_strain_energy_J']/expected-1)
  else:energy_error=None
  return dict(scientifically_valid=bool(self.accepted and mass_error is not None and mass_error<=.05 and energy_error is not None and energy_error<=5e-5),relative_mass_error=mass_error,relative_energy_error=energy_error,scope='Authored linear-elastic engineering assay, not a materials discovery',events=self.events)

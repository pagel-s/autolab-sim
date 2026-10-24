"""Retain actual balance acquisition inputs without changing acceptance.

This trace is private evidence for an independent terminal assessor. It does not
enter the scientific agent's observations or replace a native sensor readout.
"""
from .balance_acquisition import BalanceAcquisition


class TracedBalanceAcquisition(BalanceAcquisition):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.inputs = []

    def observe(self, position, force, finger_force, solver_speed, enabled=True, *, step):
        if type(step) is not int or step < 0 or (self.inputs and step != self.inputs[-1]['step'] + 8):
            raise ValueError('Balance evidence requires actual contiguous eight-physics-step samples')
        result = super().observe(position, force, finger_force, solver_speed, enabled)
        self.inputs.append(dict(step=step, position_m=list(position), force_N=force,
                                finger_force_N=finger_force, solver_speed_m_s=solver_speed,
                                enabled=enabled))
        return result

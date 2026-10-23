"""Explicit read-only Torch/Warp array conversion for native SDK observations.

Warp arrays returned directly by a PhysX root view do not provide Tensor.cpu().
Conversion uses Warp's public zero-copy Torch adapter; the caller controls any
subsequent host copy. No array, device state, sample mass or physics is changed.
"""


def tensor(value):
    import torch
    if isinstance(value, torch.Tensor):
        return value
    wrapped = getattr(value, 'torch', None)
    if isinstance(wrapped, torch.Tensor):
        return wrapped
    import warp as wp
    if isinstance(value, wp.array):
        return wp.to_torch(value)
    raise TypeError('Expected an actual Torch tensor, a Torch-backed SDK facade or a native Warp array')


def array_type(value):
    return type(value).__module__ + '.' + type(value).__qualname__

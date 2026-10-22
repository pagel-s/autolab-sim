"""Deterministic native model-property provisioning before physical motion.

The installed SDK's setters launch Warp kernels, copy to pinned CPU buffers and
immediately hand those buffers to PhysX. Retained explicit CPU parameter arrays
avoid relying on that asynchronous GPU-to-host handoff for the final model write.
Actual SDK readbacks and subsequent physical weighing still establish correctness.
"""
import hashlib
import inspect
from pathlib import Path


def provision(sample,masses,inertias,device,output):
    import torch
    import warp as wp
    # Preserve the SDK's own device-side body-property cache, then finish its
    # work before the documented CPU PhysX model-property calls below.
    gpu_masses=torch.tensor([[value] for value in masses],dtype=torch.float32,device=device)
    gpu_inertias=torch.tensor([[value] for value in inertias],dtype=torch.float32,device=device)
    torch.cuda.synchronize(device)
    sample.set_masses_index(masses=gpu_masses);sample.set_inertias_index(inertias=gpu_inertias)
    wp.synchronize()
    cpu_masses=wp.array([[value] for value in masses],dtype=wp.float32,device='cpu')
    cpu_inertias=wp.array(inertias,dtype=wp.float32,device='cpu')
    cpu_ids=wp.array(list(range(len(masses))),dtype=wp.int32,device='cpu')
    sample.root_view.set_masses(cpu_masses,indices=cpu_ids)
    sample.root_view.set_inertias(cpu_inertias.flatten(),indices=cpu_ids)
    wp.synchronize()
    snapshots={};folder=Path(output)/'dynamics-sdk-sources';folder.mkdir(exist_ok=True)
    for label,kind in [('rigid_object.py',type(sample)),('tensor_api.py',type(sample.root_view))]:
        source=Path(inspect.getfile(kind));raw=source.read_bytes();(folder/label).write_bytes(raw)
        snapshots[label]=dict(path=str(source),sha256=hashlib.sha256(raw).hexdigest())
    return dict(method='Retained device cache updates, Warp synchronization, explicit retained CPU model-property arrays, native PhysX setters; no readback substitution',sdk_sources=snapshots)

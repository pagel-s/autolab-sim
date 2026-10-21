"""Pin one Isaac process to one GPU when a parallel batch worker assigns it.

The batch runner sets AUTOLAB_GPU (physical index) and CUDA_VISIBLE_DEVICES to
the same GPU. CUDA then sees it as device 0, but Kit's Vulkan renderer ignores
CUDA_VISIBLE_DEVICES, so rendering is selected by physical index and multi-GPU
rendering is disabled. Without AUTOLAB_GPU the configuration is unchanged.
"""
import os


def simulation_app_config(config):
    gpu = os.environ.get('AUTOLAB_GPU')
    if gpu is None:
        return config
    return {**config, 'active_gpu': int(gpu), 'physics_gpu': 0, 'multi_gpu': False}

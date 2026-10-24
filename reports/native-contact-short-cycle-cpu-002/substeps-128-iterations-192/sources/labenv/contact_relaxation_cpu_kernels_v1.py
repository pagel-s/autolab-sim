"""Explicit numerical underrelaxation stage for a new local CPU diagnostic.

This changes the iteration method. It is not a passive observer or an unchanged
SDK solve. The native original iteration still executes exactly once per loop.
"""
import warp as wp


@wp.kernel
def underrelax_cumulative_displacement(
    factor: float,
    previous_displacement: wp.array[wp.vec3],
    original_displacement: wp.array[wp.vec3],
    collision_reference: wp.array[wp.vec3],
    relaxed_displacement: wp.array[wp.vec3],
    relaxed_position: wp.array[wp.vec3],
):
    node = wp.tid()
    delta = original_displacement[node] - previous_displacement[node]
    displacement = previous_displacement[node] + factor * delta
    relaxed_displacement[node] = displacement
    relaxed_position[node] = collision_reference[node] + displacement

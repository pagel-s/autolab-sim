"""Read-only observers for the bounded CPU VBD stationarity diagnostic.

These kernels write only newly allocated observation arrays. They do not change
the SDK solver, its force/Hessian buffers, constraints, histories or step count.
The residual is evaluated at a simultaneous frozen postiteration state, not at
the different positions consumed by the native sequential color sweeps.
"""
import warp as wp
from newton._src.solvers.vbd.particle_vbd_kernels import (
    evaluate_volumetric_neo_hookean_force_and_hessian,
)


@wp.kernel
def observe_tetrahedral_force(
    previous: wp.array[wp.vec3],
    positions: wp.array[wp.vec3],
    tetrahedra: wp.array2d[wp.int32],
    rest_inverse: wp.array[wp.mat33],
    materials: wp.array2d[float],
    dt: float,
    elastic_force: wp.array[wp.vec3],
    damped_force: wp.array[wp.vec3],
    damped_hessian: wp.array[wp.mat33],
):
    particle = wp.tid()
    elastic = wp.vec3(0.0)
    damped = wp.vec3(0.0)
    hessian = wp.mat33(0.0)
    for tet in range(tetrahedra.shape[0]):
        for corner in range(4):
            if tetrahedra[tet, corner] == particle:
                fe, he = evaluate_volumetric_neo_hookean_force_and_hessian(
                    tet, corner, previous, positions, tetrahedra,
                    rest_inverse[tet], materials[tet, 0], materials[tet, 1], 0.0, dt,
                )
                fd, hd = evaluate_volumetric_neo_hookean_force_and_hessian(
                    tet, corner, previous, positions, tetrahedra,
                    rest_inverse[tet], materials[tet, 0], materials[tet, 1], materials[tet, 2], dt,
                )
                elastic += fe
                damped += fd
                hessian += hd
    elastic_force[particle] = elastic
    damped_force[particle] = damped
    damped_hessian[particle] = hessian

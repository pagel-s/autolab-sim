"""Independent checks of spatial tetrahedral deformation (SI units).

Matches the pinned Newton VBD stable Neo-Hookean energy, with the rest-energy
constant removed. This is a bounded synthetic elastic material, not a calibrated
printed polymer, fracture model, or a claim of experimental predictive fidelity.
"""
import numpy as np


def lame_parameters(young_pa, poisson):
    if not np.isfinite(young_pa) or young_pa <= 0 or not -1 < poisson < .49:
        raise ValueError('Positive modulus and -1 < Poisson ratio < .49 required')
    return young_pa / (2 * (1 + poisson)), young_pa * poisson / ((1 + poisson) * (1 - 2 * poisson))


def deformation(rest, positions, tets):
    rest = np.asarray(rest, dtype=float); positions = np.asarray(positions, dtype=float)
    tets = np.asarray(tets, dtype=int)
    if rest.ndim != 2 or rest.shape[1] != 3 or positions.shape != rest.shape or not np.isfinite(positions).all():
        raise ValueError('Finite matching Nx3 nodal positions required')
    if tets.ndim != 2 or tets.shape[1] != 4 or np.any(tets < 0) or np.any(tets >= len(rest)):
        raise ValueError('Valid tetrahedral connectivity required')
    r = rest[tets]; p = positions[tets]
    dm = np.swapaxes(r[:, 1:] - r[:, :1], 1, 2)
    ds = np.swapaxes(p[:, 1:] - p[:, :1], 1, 2)
    det = np.linalg.det(dm)
    if not np.isfinite(rest).all() or np.any(np.abs(det) < 1e-15):
        raise ValueError('Finite nondegenerate rest tetrahedra required')
    return ds @ np.linalg.inv(dm), np.abs(det) / 6


def elastic_evidence(rest, positions, tets, young_pa, poisson):
    f, volumes = deformation(rest, positions, tets)
    mu, lam = lame_parameters(young_pa, poisson); lam_nh = lam + mu
    alpha = 1 + mu / lam_nh
    j = np.linalg.det(f)
    density = .5 * (mu * (np.sum(f * f, axis=(1, 2)) - 3) + lam_nh * ((j - alpha) ** 2 - (1 - alpha) ** 2))
    # Cofactors remain defined at singular F; do not hide inverted elements.
    cof = np.stack((np.cross(f[:, :, 1], f[:, :, 2]), np.cross(f[:, :, 2], f[:, :, 0]), np.cross(f[:, :, 0], f[:, :, 1])), axis=2)
    stress = mu * f + (lam_nh * (j - alpha))[:, None, None] * cof
    return dict(energy_J=float(np.sum(volumes * density)), min_volume_ratio=float(j.min()),
                max_volume_ratio=float(j.max()), mean_first_piola_pa=np.average(stress, weights=volumes, axis=0).tolist(),
                rest_volume_m3=float(volumes.sum()))


def boundary_triangles(tets):
    """Extract the actual tetrahedral boundary, not an unrelated display mesh."""
    faces = {}
    for a, b, c, d in np.asarray(tets, dtype=int):
        for face in ((a, c, b), (b, c, d), (a, b, d), (a, d, c)):
            key = tuple(sorted(face))
            if key in faces: del faces[key]
            else: faces[key] = face
    return np.asarray(list(faces.values()), dtype=int)

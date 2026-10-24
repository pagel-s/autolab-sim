"""Explicit scientific domains for the new native motor controller.

The first implementation is historical BEAR compression after physical loading.
Its numerator is author-reported absorbed energy, never fresh elastic energy.
Private source mass and simulator truth cannot enter its public projection.
"""
from copy import deepcopy
import math

from .native_specimens import validate_specimens, DIMENSIONS_M
from .native_recorded_process import specimen_record
from .native_recorded_compression_v1 import MEASUREMENT_KIND
from .room_scientific import compile_room_plan


def positive(value):
    return type(value) in (int, float) and math.isfinite(value) and value > 0


def nonnegative(value):
    return type(value) in (int, float) and math.isfinite(value) and value >= 0


def verify_handling_geometry(dimensions, com_poses, count):
    """Check actual uniform-envelope dimensions and centered native COM readouts.

    Principal-axis quaternions are retained with unit-norm checks. Their axes
    may be permuted by native inertia diagonalization; identity is not assumed.
    """
    if len(dimensions) != count or len(com_poses) != count:
        raise ValueError("One physical envelope/COM readback per source world required")
    for dims, pose in zip(dimensions, com_poses):
        if (len(dims) != 3 or len(pose) != 7
                or not all(type(v) in (int, float) and math.isfinite(v) for v in list(dims)+list(pose))
                or any(abs(a-b) > 1e-8 for a, b in zip(dims, DIMENSIONS_M))
                or any(abs(v) > 1e-8 for v in pose[:3])
                or abs(sum(v*v for v in pose[3:])-1.) > 1e-5):
            raise ValueError("Actual physical envelope or centered COM differs from its source proxy contract")


class RecordedCompressionDomain:
    domain_id = "bear-published-absorbed-energy-1"
    descriptor = {
        "id": domain_id, "source_kind": "recorded_data",
        "numerator": "author-reported absorbed energy", "numerator_unit": "J",
        "denominator": "physically acquired balance mass", "denominator_unit": "kg",
        "objective_unit": "J/kg", "new_material_response": False,
        "handling_geometry": "uniform rigid cuboid proxy; not the printed crossed-barrel mechanics",
    }

    def __init__(self, specimens, output):
        validate_specimens(specimens, len(specimens["specimens"]))
        # Validate exact source identity and source/body-mass correspondence now.
        for row in specimens["specimens"]:
            specimen_record(row)
        self.specimens = deepcopy(specimens["specimens"])
        self.output = output

    def compile_plan(self, plan):
        if (not isinstance(plan, dict) or set(plan) != {"schema_version", "commands"}
                or plan["schema_version"] != "native-source-scientific-plan-1"):
            raise ValueError("Explicit recorded-source scientific plan required")
        commands = plan["commands"]
        if (not isinstance(commands, list) or not 1 <= len(commands) <= 20
                or any(not isinstance(c, dict) for c in commands)
                or commands[-1].get("action") != "accept_result"
                or sum(c.get("action") == "accept_result" for c in commands) != 1):
            raise ValueError("Bounded source plan with one terminal acceptance required")
        out = []
        permitted = {"weigh", "inspect_support", "withdraw_support", "move_sample", "accept_result"}
        for command in commands:
            action = command.get("action")
            if action == "retrieve_published_compression":
                if set(command) != {"action"}:
                    raise ValueError("Published retrieval has no simulated strain or force parameter")
                out.append(dict(kind="assay", recorded_compression=True))
            elif action in permitted:
                legacy = dict(schema_version="native-scientific-plan-1",
                              commands=[command] if action == "accept_result"
                              else [command, dict(action="accept_result")])
                out.append(compile_room_plan(legacy)[0])
            else:
                raise ValueError("This domain does not execute an elastic/compression simulation")
        return out

    def public_projection(self, assay):
        if assay is None:
            return None
        if (assay.get("schema_version") != "native-recorded-compression-observation-1"
                or assay.get("measurement_kind") != MEASUREMENT_KIND
                or assay.get("source_kind") != "recorded_data"
                or not nonnegative(assay.get("author_reported_energy_J"))
                or "elastic_strain_energy_J" in assay or "within_declared_domain" in assay):
            raise ValueError("An acquired, explicitly historical energy result is required")
        return dict(energy_J=assay["author_reported_energy_J"],
                    quantity="author-reported absorbed energy", unit="J",
                    provider="BEAR published compression record", source_kind="recorded_data",
                    measurement_domain=self.domain_id, job_id=assay["job_id"],
                    specimen_id=assay["specimen_id"],
                    curve_artifact={key: assay["curve_artifact"][key] for key in ("path", "sha256")},
                    scope="Published machine-coordinate curve after physical loading. No new compression, specimen-strain reconstruction or constitutive prediction.")

    def evaluate(self, *, assay, mass_measurement, support_revision, body_mass_kg,
                 world, epoch, job_id):
        from .native_recorded_compression_v1 import verify_observation
        if type(world) is not int or not 0 <= world < len(self.specimens):
            raise ValueError("Exact owned source world required")
        if (not isinstance(mass_measurement, dict)
                or not positive(mass_measurement.get("kg"))
                or mass_measurement.get("revision") != support_revision
                or not positive(body_mass_kg)):
            raise ValueError("Current acquired mass and actual body readback required")
        binding = verify_observation(assay, specimen=self.specimens[world], world=world,
                                     epoch=epoch, job_id=job_id, output=self.output)
        if binding.get("source_binding_verified") is not True:
            raise ValueError("Historical source observation failed its typed binding")
        source_mass = self.specimens[world]["mass_kg"]
        if not math.isclose(body_mass_kg, source_mass, rel_tol=1e-5, abs_tol=1e-9):
            raise ValueError("Actual physical body does not correspond to the bound source specimen")
        acquired_mass = mass_measurement["kg"]
        error = abs(acquired_mass / body_mass_kg - 1.)
        energy = assay["author_reported_energy_J"]
        return dict(scientifically_valid=error <= .05, relative_mass_error=error,
                    true_body_mass_kg=body_mass_kg, measured_mass_kg=acquired_mass,
                    revision=support_revision, measurement_domain=self.domain_id,
                    source_kind="recorded_data", source_binding_verified=True,
                    author_reported_energy_J=energy, accepted_score_J_per_kg=energy/acquired_mass,
                    job_id=job_id, specimen_id=self.specimens[world]["id"],
                    new_material_response=False,
                    scope="Evaluator-only source/body lineage and balance validity; independent terminal assessment remains required.")

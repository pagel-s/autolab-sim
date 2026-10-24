"""REPORTS-ONLY native solid provision/measurement contract; no SDK imports.

CPU point-lumped144 inertia is NOT copied onto the uniform rigid handling box.
The models share intended geometry/mass, not an asserted dynamic equivalence.
"""
from copy import deepcopy
import math
import re
import struct


# Explicit project root for direct owned entrypoints.
import sys as _project_sys
from pathlib import Path as _ProjectPath
_project_sys.path.insert(0, str(_ProjectPath(__file__).resolve().parents[1]))

from labenv.cpu_contact_contract_v1 import DOMAIN, MEASUREMENT, PROFILE_ID, finite, integer, require


def f32(value):
    return struct.unpack("f", struct.pack("f", value))[0]


def solid_handling_intent():
    x, y, z = DOMAIN["dimensions_m"]
    mass = .008
    diagonal = [mass*(y*y+z*z)/12., mass*(x*x+z*z)/12., mass*(x*x+y*y)/12.]
    actual = [[f32(diagonal[i]) if i == j else 0. for j in range(3)] for i in range(3)]
    return {"intended_mass_kg": mass, "expected_float32_mass_kg": f32(mass),
        "dimensions_m": [x, y, z], "expected_COM_m": [0., 0., 0.],
        "expected_float32_rigid_inertia_kg_m2": actual,
        "handling_representation": "rigid_solid_envelope; CPU tetrahedral specimen is separate",
        "material_binding_kind": "qualified_coupon_metadata; rigid PhysX proxy has no elastic modulus",
        "CPU_gravity_m_s2": [0., 0., 0.], "native_handling_gravity_m_s2": [0., 0., -9.81],
        "CPU_continuum_nodal_rigid_inertia_equivalence_qualified": False,
        "dynamic_coupling": False, "full_native_lab_qualified": False}


def verify_native_properties(mass, inertia9, com7, dimensions):
    intent = solid_handling_intent()
    require(abs(finite(mass, positive=True)/.008-1) < 1e-5, "Actual native mass is not the intended8g")
    require(len(inertia9) == 9 and len(com7) == 7 and len(dimensions) == 3, "Actual root-view properties required")
    expected = [v for row in intent["expected_float32_rigid_inertia_kg_m2"] for v in row]
    require(all(abs(finite(a)-b) <= max(1e-12, abs(b)*2e-5) for a,b in zip(inertia9,expected)),
            "Native proxy uses an undeclared inertia tensor")
    require(all(abs(finite(a)-b) <= 2e-8 for a,b in zip(dimensions, intent["dimensions_m"]))
            and all(abs(finite(v)) <= 1e-8 for v in com7[:3])
            and abs(math.fsum(finite(v)**2 for v in com7[3:])-1.) < 1e-5,
            "Actual unit-cube dimensions/centered COM/principal axes changed")
    return {"actual_body_mass_kg": mass, "actual_dimensions_m": list(dimensions),
        "actual_COM_m": list(com7[:3]), "actual_rigid_inertia_kg_m2": [list(inertia9[i:i+3]) for i in range(0,9,3)],
        "actual_principal_axes_pose_xyzw": list(com7[3:]),
        "continuum_nodal_inertia_scope": "distinct; no exact dynamic correspondence claim"}


class StoredElasticEnergyDomain:
    domain_id = "synthetic-solid-stored-elastic-energy-candidate-1"
    descriptor = {"id": domain_id, "source_kind": "fresh_Newton_CPU_instrument",
        "numerator": "stored elastic strain energy under declared accelerated synthetic path",
        "numerator_unit": "J", "denominator": "physically acquired balance mass", "denominator_unit": "kg",
        "objective_unit": "J/kg", "empirical_material_validity": False,
        "provider_time_s": .09375, "room_and_wall_clocks_are_separate": True,
        "BEAR_absorbed_energy_alias": False, "full_native_lab_qualified": False}

    def __init__(self, registry, specimen_ids, output):
        require(type(specimen_ids) is list and specimen_ids and len(set(specimen_ids)) == len(specimen_ids)
                and all(type(v) is str and re.fullmatch(r"[A-Za-z0-9_-]{1,96}",v) for v in specimen_ids),
                "One unique explicit solid-coupon identity per world required")
        self.registry, self.specimen_ids, self.output = registry, list(specimen_ids), output

    def compile_plan(self, plan):
        require(type(plan) is dict and set(plan) == {"schema_version", "commands"}
                and plan["schema_version"] == "native-stored-elastic-plan-candidate-1",
                "Stored-elastic plan must be explicitly separate from BEAR/crush/legacy strain interfaces")
        commands = plan["commands"]
        require(type(commands) is list and 1 <= len(commands) <= 20 and all(type(c) is dict for c in commands)
                and commands[-1].get("action") == "accept_result"
                and sum(c.get("action") == "accept_result" for c in commands) == 1,
                "Bounded flexible plan with one final acceptance required")
        mapping = {"weigh": "weigh", "inspect_support": "inspect", "withdraw_support": "withdraw", "accept_result": "accept"}
        result=[]; weighs=0; interventions=0
        for command in commands:
            action = command.get("action")
            if action == "move_sample":
                require(set(command) == {"action","destination"} and type(command["destination"]) is str
                        and re.fullmatch(r"[A-Za-z][A-Za-z0-9_]{0,63}",command["destination"]), "Named station required")
                result.append(dict(kind="move_sample",destination=command["destination"],requested_action=deepcopy(command)))
            elif action == "acquire_stored_elastic_energy":
                require(set(command) == {"action"}, "This calibrated solid has no adjustable strain/material parameter")
                result.append(dict(kind="assay",stored_elastic_energy=True))
            else:
                require(action in mapping and set(command) == {"action"}, "Unsupported scientific command")
                row=dict(kind=mapping[action],requested_action=deepcopy(command))
                if action == "weigh":
                    weighs += 1; row["label"] = "initial" if weighs == 1 else "fresh" if interventions else "repeat"
                if action == "withdraw_support": interventions += 1
                result.append(row)
        # Syntax deliberately does not insert a diagnostic or reject bad science.
        # Device gates and independent episode scoring judge the chosen plan.
        return result

    def assay_command(self, world, command, *, epoch, operation_index):
        integer(world); integer(epoch); integer(operation_index)
        require(world < len(self.specimen_ids) and command.get("stored_elastic_energy") is True,
                "Domain-bound solid assay required")
        return {"kind":"assay", "profile_id":PROFILE_ID, "measurement_kind":MEASUREMENT,
            "specimen_id":self.specimen_ids[world], "attempt_id":f"world-{world}-epoch-{epoch}-operation-{operation_index}"}

    def public_projection(self, assay):
        if assay is None: return None
        require(assay.get("fresh_acquisition_verified") is True and assay.get("profile_sha256") == self.registry.profile_sha256,
                "Only an actually acquired, independently verified fresh result may be projected")
        energy=finite(assay["metrics"]["energy_J"],positive=True)
        return {"energy_J":energy, "quantity":"stored elastic strain energy", "unit":"J",
            "measurement_domain":self.domain_id, "source_kind":"fresh_Newton_CPU_instrument",
            "job_id":assay["job_id"], "specimen_id":assay["specimen_id"],
            "curve":{"id":assay["job_id"],"sha256":assay["public_curve"]["sha256"]},
            "provider_time_s":.09375, "empirical_material_validity":False,
            "scope":"Separate accelerated synthetic CPU instrument; no BEAR absorbed energy or two-way coupling"}

    def evaluate(self, *, assay, mass_measurement, support_revision, body_mass_kg, world, epoch, job_id):
        observed=self.public_projection(assay)
        require(assay["world"] == world and assay["epoch"] == epoch and assay["job_id"] == job_id
                and assay["specimen_id"] == self.specimen_ids[world]
                and assay["support_revision"] == support_revision
                and mass_measurement["revision"] == support_revision,
                "Acceptance requires the same current specimen/job/support revision")
        require(abs(finite(body_mass_kg,positive=True)/.008-1.)<1e-5, "Actual native body outside solid domain")
        measured=finite(mass_measurement["kg"],positive=True)
        error=abs(measured/body_mass_kg-1.)
        return {"scientifically_valid":error<=.05,"relative_mass_error":error,
            "true_body_mass_kg":body_mass_kg,"measured_mass_kg":measured,"revision":support_revision,
            "stored_elastic_energy_J":observed["energy_J"],"accepted_score_J_per_kg":observed["energy_J"]/measured,
            "job_id":job_id,"specimen_id":assay["specimen_id"],"measurement_domain":self.domain_id,
            "source_kind":"fresh_Newton_CPU_instrument","empirical_material_validity":False,
            "scope":"Evaluator-only online consistency; independent raw native episode assessment remains required"}

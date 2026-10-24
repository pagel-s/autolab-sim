"""Public skills for a recorded-source assay; no hidden mass or elastic alias."""
from copy import deepcopy

from .native_skill_protocol import (
    SKILLS as LEGACY_SKILLS, decode_skill as legacy_decode,
    public_state as base_public_state, refusal, vector_schema as base_vector_schema,
    vector_observation, validate_world, acknowledge, complete_operation, terminal_kind,
)

SKILLS = (*LEGACY_SKILLS[:7],
          ("retrieve_published_compression", {"kind": "assay", "recorded_compression": True}),
          *LEGACY_SKILLS[8:])


def decode_skill(value, network):
    name, command = legacy_decode(value, network)
    return deepcopy(SKILLS[7]) if value == 7 else (name, command)


def public_state(state, events, network, measurement_domain):
    # Reuse the established sensor/custody projection with the assay omitted;
    # the domain alone defines the scientific quantity. Neither input mutates.
    value = base_public_state({**state, "assay": None}, events, network)
    value["schema_version"] = "native-source-scientific-observation-1"
    value["assay"] = measurement_domain.public_projection(state.get("assay"))
    value["measurement_domain"] = deepcopy(measurement_domain.descriptor)
    value["actions"] = [dict(id=i, name=name) for i, (name, _) in enumerate(SKILLS)]
    if value["external_support_sensor"] is not None:
        sensor = value["external_support_sensor"]
        sensor["station"] = network["transfer"]["destination"]
        sensor["sample_at_sensor_station"] = value["physically_verified_station"] == sensor["station"]
        sensor["current"] = sensor["current"] and sensor["sample_at_sensor_station"]
        sensor["currentness_basis"] += "; applicability also requires verified current sample custody at this balance fixture"
    return value


def vector_schema(network):
    value = base_vector_schema(network)
    value["measurement_domain"] = "bear-published-absorbed-energy-1"
    value["assay_energy_scope"] = "Acquired author-reported absorbed energy, J; not simulated elastic energy"
    return value

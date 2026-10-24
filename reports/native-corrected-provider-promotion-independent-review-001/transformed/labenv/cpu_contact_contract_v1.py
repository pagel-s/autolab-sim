"""REPORTS-ONLY CANDIDATE: exact solid-CPU profile and private job contract.

No simulator, numerical solver or model import. These are proposed future175
interfaces, not an assertion that175/the provider/the room has been qualified.
The historical145 result may establish a domain; it is never a live result.
"""
from dataclasses import dataclass
from fractions import Fraction
import hashlib
import json
import math
from pathlib import Path, PurePosixPath
import re


PROFILE_ID = "solid-8g-cpu-216x625-shortcycle-alpha025-v1"
MEASUREMENT = "stored_elastic_strain_energy_J"
PROFILE_SCHEMA = "qualified-solid-cpu-profile-candidate-1"
REQUEST_SCHEMA = "fresh-solid-cpu-job-candidate-1"
ASSESSMENT_SCHEMA = "fresh-solid-cpu-job-independent-assessment-candidate-1"
PUBLIC_SCHEMA = "acquired-solid-elastic-observation-candidate-1"
LIMITATIONS = (
    "Accelerated 0.09375 s synthetic solid-coupon elastic loading; no empirical rate validation.",
    "Newton CPU instrument and rigid PhysX handling are separate models, not two-way coupled deformation.",
    "Stored elastic energy is not author-reported BEAR crush/absorbed energy.",
    "No BCC/Schwarz-P, GPU, learned-control or complete-room qualification is inherited.",
)
DOMAIN = {
    "profile_id": PROFILE_ID, "geometry": "solid_rectangular_coupon",
    "dimensions_m": [0.035, 0.030, 0.040], "mass_kg": 0.008,
    "particle_count": 216, "tetrahedron_count": 625,
    "young_pa": 50000.0, "poisson": 0.3, "metric_damping": 0.2,
    "gravity_m_s2": [0.0, 0.0, 0.0], "target_true_height_strain": 0.08,
    "total_provider_s": 0.09375, "numerical_factor": 0.25,
    "substeps": 128, "solver_iterations": 192, "steps": 720,
    "contact_penalty_N_m": 1e6, "contact_damping": 0.001,
    "friction": 0.05, "friction_epsilon": 0.01, "contact_capacity": 512,
    "particle_radius_m": 0.0003, "device": "cpu",
    "body_input_notification": "public_BODY_Q", "graph_capture": False,
    "mass_construction": "SDK_add_soft_mesh_volume_lumped_at_creation",
    "post_construction_mass_rewrite": False,
    "measurement_kind": MEASUREMENT,
}
RUNTIME = {"newton": "1.5.2", "warp-lang": "1.16.0", "numpy": "2.3.1"}
QUALIFIED_V5_PATH = "reports/native-contact-short-cycle-cpu-v5-independent-assessment-001/qualification.json"
QUALIFIED_V5_SHA = "a9c8017fd17875f3f3a61aaa18e7cf388ac4746a7a6dac535ad843d2d88bb073"
CONSTRUCTION_REVIEW_SHA = "2cd3fdf7a8eb9f8095086471c8a1c8513bbc80fb659c6a2a6aee11457ac4c5b4"
JOB_PATTERN = re.compile(r"world-(0|[1-9][0-9]*)-epoch-(0|[1-9][0-9]*)-job-([1-9][0-9]*)$")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def finite(value, *, positive=False):
    require(type(value) in (int, float) and math.isfinite(value)
            and (not positive or value > 0), "Finite numeric value required")
    return float(value)


def integer(value, *, minimum=0):
    require(type(value) is int and value >= minimum, "Bounded integer required")
    return value


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def digest(value):
    return hashlib.sha256(canonical(value)).hexdigest()


def confined(root, name):
    root = Path(root).resolve()
    require(type(name) is str and name and "\\" not in name, "Canonical relative artifact name required")
    p = PurePosixPath(name)
    require(not p.is_absolute() and all(part not in ("..", ".", "") for part in p.parts)
            and p.as_posix() == name, "Artifact path traversal or noncanonical alias refused")
    resolved = (root / name).resolve()
    require(resolved.is_relative_to(root), "Artifact escaped its declared boundary")
    return resolved


@dataclass(frozen=True)
class Artifact:
    path: str
    sha256: str

    @classmethod
    def parse(cls, value):
        require(isinstance(value, dict) and set(value) == {"path", "sha256"}, "Typed artifact required")
        require(type(value["sha256"]) is str and re.fullmatch(r"[0-9a-f]{64}", value["sha256"]), "SHA256 required")
        return cls(value["path"], value["sha256"])

    def read(self, root):
        data = confined(root, self.path).read_bytes()
        require(hashlib.sha256(data).hexdigest() == self.sha256, "Changed artifact bytes: " + self.path)
        return data

    def json(self, root):
        return json.loads(self.read(root))

    def as_dict(self):
        return {"path": self.path, "sha256": self.sha256}


def pin_map(root, mapping):
    require(isinstance(mapping, dict) and mapping, "Nonempty retained input/source closure required")
    for name, sha in mapping.items():
        Artifact.parse({"path": name, "sha256": sha}).read(root)


def validate_profile_payload(payload, *, qualified_receipt, construction_receipt):
    require(payload["schema_version"] == PROFILE_SCHEMA and payload["domain"] == DOMAIN,
            "Only the exact 8g216/625 CPU short-cycle domain is supported")
    require(payload["runtime_versions"] == RUNTIME and payload["historical_producer_software_gate"] == 172,
            "Pinned numerical runtime and historical172 boundary required")
    require(payload["future_provider_software_gate"] == 175
            and payload["profile_assessment_posthoc"] is True,
            "Future175 provider and disclosed historical posthoc V5 boundary required")
    q = qualified_receipt
    require(q["schema_version"] == "native-contact-short-cycle-independent-audit-5"
            and q["status"] == "qualified_bounded_cpu_short_cycle"
            and q["bounded_cpu_short_cycle_numerical_qualified"] is True
            and q["force_acquisition_qualified"] is True
            and q["numerical_method_and_limits_unchanged"] is True
            and q["posthoc_operational_audit"] is True
            and q["original_refusal_preserved"] is True
            and q["prior_operational_refusal_preserved"] is True
            and q["prior_operational_assessment_status"] == "not_qualified"
            and q["prior_operational_assessment_sha256"] == "6652cdcc9efa32b6b87859422561ec404cabcc5ac8671137fb02cb61c4e9733a",
            "Exact terminal V5 qualification and original V3/V4 refusal preservation required")
    require(all(q.get(key) is False for key in ("full_native_lab_qualified", "GPU_qualification",
        "empirical_material_qualified", "original107_protocol_qualified")), "Profile scope was broadened")
    require(q["refinement"]["passed"] is True and len(q["cases"]) == 4,
            "All four predeclared numerical conditions and refinement required")
    c = construction_receipt
    require(c["schema_version"] == "native-contact-short-cycle-construction-independent-audit-3"
            and c["status"] == "passed_construction_readback"
            and c["construction_readback_qualified"] is True,
            "Independent zero-step144 construction receipt required")
    return True


class ProfileRegistry:
    """One closed domain. Actual V5 hash is supplied only after terminal closure.

    Production activation additionally requires NEW175 source qualification.
    Tests use an explicit temporary-fixture marker; fixture registries can never
    create an executable launch specification. Registry loading may be expensive
    and belongs before the native step loop, not in a rendering callback.
    """
    def __init__(self, root, profile_artifact, *, fixture=False):
        self.root = Path(root).resolve()
        self.artifact = profile_artifact
        self.fixture = fixture
        if fixture:
            require((self.root / ".candidate-fixture-root").read_text() == "fixture-only\n",
                    "Fixture registry requires an explicit separate temporary root")
        p = profile_artifact.json(self.root)
        self.payload = p
        require(p.get("fixture_only") is fixture, "Fixture/production profile scope mismatch")
        q_ref = Artifact.parse(p["historical_v5_assessment"])
        c_ref = Artifact.parse(p["construction_assessment"])
        q, c = q_ref.json(self.root), c_ref.json(self.root)
        if not fixture:
            require(q_ref.path == QUALIFIED_V5_PATH and q_ref.sha256 == QUALIFIED_V5_SHA
                    and c_ref.sha256 == CONSTRUCTION_REVIEW_SHA,
                    "Only the actual independently qualified145/144 receipts can establish this profile")
        validate_profile_payload(p, qualified_receipt=q, construction_receipt=c)
        # Pin the actual receipt readsets, not just their passed/status fields.
        pin_map(self.root, q["input_sha256"])
        pin_map(self.root, c["input_sha256"])
        pin_map(self.root, p["source_sha256"])
        pin_map(self.root, p["sdk_source_sha256"])
        pin_map(self.root, p["runtime_file_sha256"])
        self.model = Artifact.parse(p["construction_model"])
        self.model.read(self.root)
        self.geometry = Artifact.parse(p["geometry_contract"])
        g = self.geometry.json(self.root)
        require(g["dimensions_m"] == DOMAIN["dimensions_m"]
                and g["particle_count"] == 216 and g["tetrahedron_count"] == 625,
                "Exact independently read-back geometry contract required")
        self.geometry_payload = g
        context_ref = Artifact.parse(p["construction_context_template"])
        context_ref.read(self.root)
        if not fixture:
            require(context_ref.path == "reports/native-contact-short-cycle-cpu-003/admission.json"
                    and q["input_sha256"].get(context_ref.path) == context_ref.sha256
                    and all(q["input_sha256"].get(name) == sha for name, sha in p["sdk_source_sha256"].items())
                    and all(q["input_sha256"].get(name) == sha for name, sha in p["runtime_file_sha256"].items())
                    and q["construction_readback_binding"]["model_path"] == self.model.path
                    and q["construction_readback_binding"]["model_sha256"] == self.model.sha256,
                    "Native law/binary/constructor metadata must derive from actualV5, not an arbitrary new domain")
        self.worker = Artifact.parse(p["fresh_coordinator_entry"])
        self.worker.read(self.root)
        self.assessor = Artifact.parse(p["fresh_job_assessor_entry"])
        self.assessor.read(self.root)
        numerical_worker = Artifact.parse(p["fresh_numerical_worker_entry"])
        numerical_worker.read(self.root)
        supervisor = Artifact.parse(p["owned_supervisor_entry"])
        required_sources = {self.worker.path, self.assessor.path, numerical_worker.path,
                            supervisor.path, *p["required_provider_sources"]}
        require(required_sources <= set(p["source_sha256"]), "Executed/independent provider source omitted")
        executable = Artifact.parse(p["python_executable"])
        require(p["runtime_file_sha256"].get(executable.path) == executable.sha256,
                "Actual executable must belong to the pinned runtime readset")
        if not fixture:
            require(executable.path == ".cache/python-stability-001/install/bin/python3.12"
                    and executable.sha256 == "87835382d3750b86dd9a014e527e0d1720875934b21053447e0fe0602d383d82",
                    "Only the separately qualified isolated GCC/native runtime can execute this profile")
        if not fixture:
            gate_ref = Artifact.parse(p["provider_software_qualification"])
            require(gate_ref.path == "reports/software-qualification-175/qualification.json",
                    "New provider requires its own175 gate;174/173/172 cannot activate it")
            gate = gate_ref.json(self.root)
            require(gate["status"] == "passed" and gate["production_full_suite_qualified"] is True
                    and gate["qualification_mode"] == "fresh_process_per_test_module_v1"
                    and gate["sources_unchanged_during_run"] is True
                    and gate["failures"] == gate["errors"] == gate["skipped"] == 0,
                    "Current future175 software qualification required")
            require(gate["supervision"]["status"] == "exited" and gate["supervision"]["returncode"] == 0
                    and gate["supervision"]["stopped"] is True
                    and not any(gate["supervision"].get(key) for key in
                        ("interruption_signal", "termination_signal", "forced_kill")),
                    "Interrupted provider software qualification cannot activate a job")
            require(all(gate["source_sha256"].get(name) == sha for name, sha in p["source_sha256"].items()
                        if name != p["native_bootstrap"]["path"]),
                    "Ordinary provider/assessor sources must belong to175")
        # The native bootstrap is a separate actual-native evidence boundary.
        b = Artifact.parse(p["native_bootstrap"])
        require(b.path == "integrations/contact_cpu_bootstrap_v1/sitecustomize.py"
                and b.sha256 == "b6959dd9d3629ece5b383ec197eb5e0b97338b6bdf2ea0134d62822c5bfb901c",
                "Exact separately qualified native bootstrap required")
        if not fixture:
            b.read(self.root)
        self.profile_sha256 = profile_artifact.sha256

    def verify_unchanged(self):
        require(self.artifact.json(self.root) == self.payload, "In-memory profile changed after admission")
        pin_map(self.root, self.payload["source_sha256"])
        pin_map(self.root, self.payload["sdk_source_sha256"])
        pin_map(self.root, self.payload["runtime_file_sha256"])
        self.model.read(self.root)
        self.geometry.read(self.root)

    def require_request(self, parameters):
        require(set(parameters) == {"profile_id", "measurement_kind", "specimen_id", "custody"},
                "Unsupported strain/material/architecture/BEAR/source parameters refused")
        require(parameters["profile_id"] == PROFILE_ID and parameters["measurement_kind"] == MEASUREMENT,
                "Only bounded stored elastic energy is supported")
        require(type(parameters["specimen_id"]) is str and re.fullmatch(r"[A-Za-z0-9_-]{1,96}", parameters["specimen_id"]),
                "Explicit specimen identity required")


def validate_custody(c, registry, *, world, epoch, specimen_id, guard_closed=True):
    """Private actual simulator inputs. Never an LLM observation or denominator."""
    integer(world); integer(epoch)
    integer(c["world"]); integer(c["epoch"])
    require(type(c["native_session_id"]) is str and re.fullmatch(r"[0-9a-f]{32}", c["native_session_id"]),
            "Admission-bound native session identity required")
    require(c["world"] == world and c["epoch"] == epoch and c["specimen_id"] == specimen_id,
            "Cross-world/stale specimen custody refused")
    integer(c["physics_step"]); integer(c["support_revision"])
    require(c["station"] == "compression" and c["released"] is True and c["guard_closed"] is guard_closed
            and c["robot_clear"] is True,
            "Actual released loading/interlock/clearance required")
    require(c["handling_representation"] == "rigid_solid_envelope; CPU tetrahedral specimen is separate"
            and c["material_binding_kind"] == "qualified_coupon_metadata; rigid PhysX proxy has no elastic modulus"
            and c["instrument_fixture_isolated"] is True and c["cpu_mesh_collision_enabled"] is False
            and c["newton_physx_two_way_coupling"] is False,
            "The uncoupled CPU assay needs an isolated fixture and noncolliding display mesh")
    orientation = c["actual_orientation_xyzw"]
    require(type(orientation) is list and len(orientation) == 4,
            "Actual oriented native fixture specimen required")
    orientation = [finite(v) for v in orientation]
    norm = math.sqrt(math.fsum(v*v for v in orientation))
    require(abs(norm - 1.) < 1e-5 and 2*math.acos(min(1.,abs(orientation[3])/norm)) <= .0001,
            "Actual coupon is not aligned with the qualified loading axis")
    require(abs(finite(c["actual_body_mass_kg"], positive=True) / .008 - 1) < 1e-5,
            "Actual native body mass is outside the qualified8g domain")
    require(type(c["actual_dimensions_m"]) is list and len(c["actual_dimensions_m"]) == 3
            and all(abs(finite(a) - b) <= 2e-8 for a, b in zip(c["actual_dimensions_m"], DOMAIN["dimensions_m"]))
            and c["material"] == {k: DOMAIN[k] for k in ("young_pa", "poisson", "metric_damping")}
            and c["geometry_contract_sha256"] == registry.geometry.sha256
            and c["construction_model_sha256"] == registry.model.sha256,
            "Actual geometry/material/body provisioning identity changed")
    for name in ("actual_COM_m", "actual_rigid_inertia_kg_m2"):
        require(c[name] == registry.geometry_payload[name], "Actual PhysX rigid mass properties changed: " + name)
    require(c["continuum_nodal_inertia_scope"] == "distinct; no exact dynamic correspondence claim",
            "Rigid/continuum/nodal inertia correspondence must be disclosed")
    require(finite(c["position_error_m"]) <= .001 and c["position_error_m"] >= 0
            and 0 <= finite(c["finger_contact_N"]) <= .001,
            "Released position/finger custody gate failed")
    weight = finite(c["actual_body_mass_kg"]) * 9.81
    require(.90 * weight <= finite(c["pad_contact_N"]) <= 1.10 * weight,
            "Actual full supported body weight required at the instrument pad")
    require(c["crosshead_proxy_filtered_pair_observed"] is True
            and c["robot_guard_collision_monitoring_enabled"] is True,
            "Actual cloned-world filter/guard collision coverage required")
    validate_custody_readbacks(c, registry)
    return digest(c)


def validate_custody_readbacks(c, registry):
    """Reopen actual Port artifacts and recompute scalar sensor summaries.

    This is an evidence consistency guard, not a replacement for actual native
    Port/source/episode qualification. In particular a test fixture which
    writes a body JSON is not an SDK readback. Production175 must prove those
    artifacts really come from the actual root view/contact sensors.
    """
    body = Artifact.parse(c["actual_body_properties"]).json(registry.root)
    sensor = Artifact.parse(c["actual_sensor_inputs"]).json(registry.root)
    filters = Artifact.parse(c["actual_collision_filters"]).json(registry.root)
    for raw, schema in ((body, "native-solid-body-readback-candidate-1"),
                        (sensor, "native-solid-loading-sensor-readback-candidate-1"),
                        (filters, "native-solid-filter-readback-candidate-1")):
        require(raw["schema_version"] == schema, "Typed actual native readback artifact required")
        for name in ("native_session_id", "world", "epoch", "physics_step", "specimen_id", "support_revision"):
            require(type(raw[name]) is type(c[name]) and raw[name] == c[name],
                    "Stale/cross-world actual readback: " + name)
    for name in ("actual_body_mass_kg", "actual_dimensions_m", "actual_COM_m", "actual_rigid_inertia_kg_m2",
                 "actual_orientation_xyzw", "material", "material_binding_kind", "handling_representation",
                 "geometry_contract_sha256", "construction_model_sha256"):
        require(body[name] == c[name], "Private body summary differs from actual retained readback: " + name)
    def vector(value):
        require(type(value) is list and len(value) == 3, "Actual three-vector required")
        return [finite(v) for v in value]
    fingers = sensor["finger_contact_vectors_N"]
    require(type(fingers) is list and len(fingers) == 2, "Both actual finger contact vectors required")
    fingers = [vector(v) for v in fingers]
    pad = vector(sensor["pad_contact_vector_N"])
    observed = vector(sensor["sample_position_m"])
    station = vector(sensor["station_position_m"])
    hand = vector(sensor["hand_position_m"])
    require(abs(math.sqrt(math.fsum(x*x for v in fingers for x in v)) - c["finger_contact_N"]) <= 1e-10
            and abs(math.sqrt(math.fsum(x*x for x in pad)) - c["pad_contact_N"]) <= 1e-10
            and abs(math.dist(observed, station) - c["position_error_m"]) <= 1e-10
            and c["robot_clear"] is (hand[0] < station[0] - .2),
            "Force/placement/robot-clearance summary differs from actual input vectors")
    for name in ("released", "guard_closed", "crosshead_retracted_or_at_initial", "actual_upper_platen_center_m"):
        require(sensor[name] == c[name], "Actual interlock/crosshead input differs from private summary")
    prefix = f"/World/envs/env_{c['world']}/"
    a, b = filters["actual_crosshead_prim"], filters["actual_sample_prim"]
    require(type(a) is str and type(b) is str and a != b and a.startswith(prefix) and b.startswith(prefix)
            and filters["assay_filtered_pairs"] in ([[a, b]], [[b, a]])
            and filters["active_assay_collision_monitors"] == ["robot", "guard", "room_obstacles"]
            and filters["cpu_display_mesh_collision_enabled"] is False
            and filters["two_way_Newton_PhysX_coupling"] is False,
            "Cloned-world fixture isolation/filter/monitor readback is incomplete or overbroad")


def job_lineage(key, world, epoch):
    match = JOB_PATTERN.fullmatch(key)
    require(match is not None and int(match[1]) == world and int(match[2]) == epoch,
            "Stale/cross-world job lineage refused")
    return int(match[3])


def independent_metrics(series):
    """Candidate publication guard arithmetic; raw mechanics needs its own assessor.

    All720 fresh saved substeps are mandatory. This guard cannot certify raw
    contact/constitutive forces; an independent pinned per-job raw audit must
    already bind this exact series and actual model before publication.
    """
    require(type(series) is list and len(series) == 720, "Whole fresh720-step path required")
    dt = Fraction(1, 7680)
    energies, works, forces, volume = [], [], [], []
    for k, row in enumerate(series):
        integer(row["step"])
        require(row["step"] == k and math.isclose(finite(row["provider_time_s"]), float((k + 1) * dt), rel_tol=0, abs_tol=1e-14),
                "Exact acquisition clock and ordered complete history required")
        energies.append(finite(row["elastic_J"]))
        works.append(finite(row["external_work_J"]))
        volume.append(finite(row["minimum_J"]))
        force = row["body_wrench_N_Nm"]
        require(type(force) is list and len(force) == 2 and all(type(v) is list and len(v) == 6 for v in force),
                "Both actual six-dimensional reaction wrenches required")
        forces.append([[finite(v) for v in body] for body in force])
    common = [tick * 8 - 1 for tick in range(38, 51)]
    dense = range(38 * 8 - 1, 50 * 8)
    energy = math.fsum(energies[i] for i in common) / 13
    work = math.fsum(works[i] for i in common) / 13
    reaction = math.fsum(forces[i][1][2] for i in common) / 13
    balance_vector = [math.fsum(forces[i][0][j] + forces[i][1][j] for i in common) / 13 for j in range(3)]
    imbalance = math.sqrt(math.fsum(x * x for x in balance_vector)) / max(abs(reaction), 1e-12)
    axial = max(abs(forces[i][0][2] + forces[i][1][2]) / max(abs(forces[i][1][2]), 1e-12) for i in dense)
    ratio = work / energy if energy > 0 else None
    accepted = bool(energy > 0 and reaction > 1e-8 and ratio is not None and .8 < ratio < 1.2
                    and imbalance <= .05 and axial <= .05 and min(volume) > .1)
    return {"energy_J": energy, "work_J": work, "reaction_N": reaction,
            "work_energy_ratio": ratio, "mean_vector_force_imbalance": imbalance,
            "maximum_all_substep_axial_imbalance": axial, "minimum_all_step_J": min(volume),
            "accepted": accepted}


def public_observation(*, key, specimen, energy, public_curve):
    """An allowlist, never a sanitized copy of the evaluator job or receipt."""
    require(finite(energy, positive=True) > 0, "Acquired positive energy required")
    return {"schema_version": PUBLIC_SCHEMA, "job_id": key, "specimen_id": specimen,
            "measurement_kind": MEASUREMENT, "value": energy, "unit": "J",
            "source_kind": "fresh_Newton_CPU_instrument", "provider_duration_s": .09375,
            "curve": {"id": key, "sha256": public_curve.sha256,
                      "access": "acquired_public_projection_only"}, "limitations": list(LIMITATIONS)}

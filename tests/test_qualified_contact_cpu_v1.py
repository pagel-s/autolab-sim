"""REPORTS-ONLY pure fixtures. No process, Newton/Warp, GPU, model or Isaac.

Passed fixtures do not qualify a numerical profile, fresh solver entry, native
port, scientific episode or future175 provider. All fake receipts say fixture.
"""
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import sys
import tempfile
import unittest
from concurrent.futures import Future
from unittest.mock import patch
from types import SimpleNamespace

# Explicit project root for direct owned entrypoints.
import sys as _project_sys
from pathlib import Path as _ProjectPath
_project_sys.path.insert(0, str(_ProjectPath(__file__).resolve().parents[1]))

import labenv.owned_cpu_contact_jobs_v1 as owned_jobs

sys.path.insert(0, str(Path(__file__).resolve().parent))
from labenv.cpu_contact_contract_v1 import (
    Artifact, DOMAIN, MEASUREMENT, PROFILE_ID, PROFILE_SCHEMA, RUNTIME,
    ProfileRegistry, canonical, confined, independent_metrics, public_observation, validate_custody,
)
from labenv.owned_cpu_contact_jobs_v1 import (
    FreshOwnedContactJobs, OwnedProcessBackend, clean_terminal, clean_owned_child,
    verify_outer_ownership,
)
from labenv.room_cpu_contact_adapter_v1 import SavedFrameClock, RoomCPUContactAdapter
from scripts.fresh_cpu_numerical_worker_v1 import prepare_shared_context


def artifact(root, name, value):
    path = root / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(canonical(value) + b"\n")
    return Artifact(name, hashlib.sha256(path.read_bytes()).hexdigest())


class Fixture:
    def __init__(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="contact-provider-fixture-")
        self.root = Path(self.tmp.name)
        (self.root / ".candidate-fixture-root").write_text("fixture-only\n")
        proof = artifact(self.root, "fixture/proof.json", {"fixture": True})
        sdk = artifact(self.root, "fixture/sdk-law.json", {"fixture": "no SDK code executes"})
        model = artifact(self.root, "fixture/model-not-real-npz.json", {"fixture": "not a numerical model"})
        geometry = artifact(self.root, "fixture/geometry.json", {
            "dimensions_m": DOMAIN["dimensions_m"], "particle_count": 216, "tetrahedron_count": 625,
            "actual_COM_m": [0., 0., .02],
            "actual_rigid_inertia_kg_m2": [[1.8e-6, 0., 0.], [0., 2.03e-6, 0.], [0., 0., 1.53e-6]]})
        sources = {name: artifact(self.root, name, {"fixture": name}).sha256 for name in
            ("fixture/coordinator.py", "fixture/numerical.py", "fixture/independent.py", "fixture/owned.py", "fixture/python-not-executable")}
        q = artifact(self.root, "fixture/V5-NOT-REAL.json", {
            "schema_version": "native-contact-short-cycle-independent-audit-5",
            "status": "qualified_bounded_cpu_short_cycle", "bounded_cpu_short_cycle_numerical_qualified": True,
            "force_acquisition_qualified": True, "numerical_method_and_limits_unchanged": True,
            "posthoc_operational_audit": True, "original_refusal_preserved": True,
            "prior_operational_refusal_preserved": True, "prior_operational_assessment_status": "not_qualified",
            "prior_operational_assessment_sha256": "6652cdcc9efa32b6b87859422561ec404cabcc5ac8671137fb02cb61c4e9733a",
            "full_native_lab_qualified": False, "GPU_qualification": False, "empirical_material_qualified": False,
            "original107_protocol_qualified": False, "refinement": {"passed": True},
            "cases": {str(k): {"fixture": True} for k in range(4)}, "input_sha256": {proof.path: proof.sha256}})
        construction = artifact(self.root, "fixture/144-NOT-REAL.json", {
            "schema_version": "native-contact-short-cycle-construction-independent-audit-3",
            "status": "passed_construction_readback", "construction_readback_qualified": True,
            "input_sha256": {model.path: model.sha256}})
        context = artifact(self.root, "fixture/constructor-context.json", {
            "declaration": {"fixture": True}, "construction_job": {"dimensions_m": DOMAIN["dimensions_m"],
                "mass_kg": .008, "young_pa": 50000., "poisson": .3, "cells": 5},
            "construction_geometry_input": {"path": model.path, "sha256": model.sha256},
            "construction_readback_binding": {"model_path": model.path, "model_sha256": model.sha256},
            "native_bootstrap_source_binding": {"fixture": True}, "input_sha256": {model.path: model.sha256}})
        profile = {"schema_version": PROFILE_SCHEMA, "domain": deepcopy(DOMAIN), "fixture_only": True,
            "runtime_versions": RUNTIME, "historical_producer_software_gate": 172,
            "future_provider_software_gate": 175, "profile_assessment_posthoc": True,
            "historical_v5_assessment": q.as_dict(), "construction_assessment": construction.as_dict(),
            "source_sha256": sources, "runtime_file_sha256": {"fixture/python-not-executable": sources["fixture/python-not-executable"]},
            "sdk_source_sha256": {sdk.path: sdk.sha256}, "construction_context_template": context.as_dict(),
            "construction_model": model.as_dict(), "geometry_contract": geometry.as_dict(),
            "fresh_coordinator_entry": {"path": "fixture/coordinator.py", "sha256": sources["fixture/coordinator.py"]},
            "fresh_job_assessor_entry": {"path": "fixture/independent.py", "sha256": sources["fixture/independent.py"]},
            "fresh_numerical_worker_entry": {"path": "fixture/numerical.py", "sha256": sources["fixture/numerical.py"]},
            "required_provider_sources": ["fixture/owned.py"],
            "python_executable": {"path": "fixture/python-not-executable", "sha256": sources["fixture/python-not-executable"]},
            "owned_supervisor_entry": {"path": "fixture/owned.py", "sha256": sources["fixture/owned.py"]},
            "native_bootstrap": {"path": "integrations/contact_cpu_bootstrap_v1/sitecustomize.py",
                "sha256": "b6959dd9d3629ece5b383ec197eb5e0b97338b6bdf2ea0134d62822c5bfb901c"}}
        self.profile = artifact(self.root, "fixture/profile.json", profile)
        self.registry = ProfileRegistry(self.root, self.profile, fixture=True)
        self.counter = 0

    def nonce(self):
        self.counter += 1
        return f"{self.counter:032x}"

    def custody(self, world=0, epoch=0, step=0, guard=True):
        r = self.registry
        proof = r.payload["historical_v5_assessment"]
        value = {"native_session_id": "1" * 32, "world": world, "epoch": epoch, "specimen_id": f"sample-{world}", "physics_step": step,
            "support_revision": 2, "station": "compression", "released": True, "guard_closed": guard,
            "robot_clear": True, "crosshead_retracted_or_at_initial": True,
            "handling_representation": "rigid_solid_envelope; CPU tetrahedral specimen is separate",
            "material_binding_kind": "qualified_coupon_metadata; rigid PhysX proxy has no elastic modulus",
            "instrument_fixture_isolated": True, "cpu_mesh_collision_enabled": False,
            "newton_physx_two_way_coupling": False, "actual_orientation_xyzw": [0., 0., 0., 1.],
            "actual_body_mass_kg": .00800000123195, "actual_dimensions_m": deepcopy(DOMAIN["dimensions_m"]),
            "actual_COM_m": deepcopy(r.geometry_payload["actual_COM_m"]),
            "actual_rigid_inertia_kg_m2": deepcopy(r.geometry_payload["actual_rigid_inertia_kg_m2"]),
            "material": {k: DOMAIN[k] for k in ("young_pa", "poisson", "metric_damping")},
            "geometry_contract_sha256": r.geometry.sha256, "construction_model_sha256": r.model.sha256,
            "continuum_nodal_inertia_scope": "distinct; no exact dynamic correspondence claim",
            "position_error_m": 0., "finger_contact_N": 0., "pad_contact_N": .00800000123195 * 9.81,
            "crosshead_proxy_filtered_pair_observed": True, "robot_guard_collision_monitoring_enabled": True,
            "actual_sensor_inputs": proof, "actual_body_properties": proof, "actual_collision_filters": proof,
            "actual_upper_platen_center_m": [0., 0., .04]}
        common = {name: value[name] for name in ("native_session_id", "world", "epoch", "physics_step", "specimen_id", "support_revision")}
        folder = f"fixture/custody/world-{world}-epoch-{epoch}-step-{step}"
        body = {"schema_version": "native-solid-body-readback-candidate-1", **common,
            **{name: value[name] for name in ("actual_body_mass_kg", "actual_dimensions_m", "actual_COM_m",
                "actual_rigid_inertia_kg_m2", "actual_orientation_xyzw", "material", "material_binding_kind",
                "handling_representation", "geometry_contract_sha256", "construction_model_sha256")}}
        sensor = {"schema_version": "native-solid-loading-sensor-readback-candidate-1", **common,
            "finger_contact_vectors_N": [[0., 0., 0.], [0., 0., 0.]], "pad_contact_vector_N": [0., 0., value["pad_contact_N"]],
            "sample_position_m": [0., 0., 0.], "station_position_m": [0., 0., 0.], "hand_position_m": [-.3, 0., 0.],
            **{name: value[name] for name in ("released", "guard_closed", "crosshead_retracted_or_at_initial", "actual_upper_platen_center_m")}}
        a, b = f"/World/envs/env_{world}/Fixture/Crosshead", f"/World/envs/env_{world}/Cell/PickSample"
        collision = {"schema_version": "native-solid-filter-readback-candidate-1", **common,
            "actual_crosshead_prim": a, "actual_sample_prim": b, "assay_filtered_pairs": [[a, b]],
            "active_assay_collision_monitors": ["robot", "guard", "room_obstacles"],
            "cpu_display_mesh_collision_enabled": False, "two_way_Newton_PhysX_coupling": False}
        value["actual_body_properties"] = artifact(self.root, folder + "/body.json", body).as_dict()
        value["actual_sensor_inputs"] = artifact(self.root, folder + "/sensor.json", sensor).as_dict()
        value["actual_collision_filters"] = artifact(self.root, folder + "/filters.json", collision).as_dict()
        return value

    def parameters(self, world=0, epoch=0, step=0):
        return {"profile_id": PROFILE_ID, "measurement_kind": MEASUREMENT, "specimen_id": f"sample-{world}",
                "custody": self.custody(world, epoch, step)}

    def jobs(self, worlds=2):
        backend = FakeBackend(self)
        jobs = FreshOwnedContactJobs(worlds, self.registry, backend, "attempts", nonce_factory=self.nonce)
        backend.jobs = jobs
        return jobs, backend


def good_series():
    # Artificial fixture; not output from any material solver.
    return [{"step": k, "provider_time_s": (k + 1) / 7680., "elastic_J": .007,
             "external_work_J": .0071, "minimum_J": .95,
             "body_wrench_N_Nm": [[0., 0., -4.4, 0., 0., 0.], [0., 0., 4.4, 0., 0., 0.]]}
            for k in range(720)]


def frames():
    return [{"index": k, "provider_acquisition_time_s": (k + 1) / 7680., "provider_drive_time_s": k / 7680.,
             "node_positions_m": [[0., 0., .04] for _ in range(216)],
             "upper_platen_center_m": [0., 0., .04]} for k in range(720)]


class FakeBackend:
    """Never creates a process. All positive ownership/assessment is a fixture."""
    def __init__(self, fixture):
        self.fixture = fixture
        self.spawned = []
        self.invalidated = []
        self.ready = {}
        self.jobs = None

    def spawn(self, spec):
        self.spawned.append(spec)
        return {"job_id": spec.job_id, "fixture_only": True}

    def poll(self, identity):
        return self.ready.get(identity["job_id"])

    def invalidate(self, identity, reason):
        self.invalidated.append((identity["job_id"], reason))

    def complete(self, key, mutate=None):
        root = self.fixture.root
        job = self.jobs.jobs[key]
        request = job["request"]
        coordinator_owner = {"status": "exited", "returncode": 0, "stopped": True,
            "owned_pid": 123, "owned_start_ticks": 456, "coordinator_pid": 321,
            "started_utc": "2000-01-01T00:00:00+00:00", "finished_utc": "2000-01-01T00:00:10+00:00",
            "command": list(job["spec"].coordinator_command)}
        def frame(owner, command, parent):
            fields = ["S", str(parent)] + ["0"] * 17 + [str(owner["owned_start_ticks"])]
            stat = str(owner["owned_pid"]) + " (FIXTURE_NOT_ACTUAL_PROC) " + " ".join(fields)
            return {"pid": owner["owned_pid"], "start_ticks": owner["owned_start_ticks"],
                "argv": list(command), "cwd": str(root), "environment": dict(job["spec"].environment),
                "executable": str(root / self.fixture.registry.payload["python_executable"]["path"]),
                "maps": "FIXTURE_ONLY_NOT_ACTUAL_HOST_MAPS",
                "executable_sha256": self.fixture.registry.payload["python_executable"]["sha256"],
                "stat_before": stat, "stat_after": stat, "observed_utc_start": "2000-01-01T00:00:04+00:00",
                "observed_utc_end": "2000-01-01T00:00:05+00:00"}
        r = self.fixture.registry
        python = str(root / r.payload["python_executable"]["path"])
        commands = {
            "numerical": [python, "-X", "faulthandler", "-u", str(root / "fixture/numerical.py"),
                "--request", str(root / job["request_artifact"].path), "--output", str(root / job["folder"] / "numerical"),
                "--profile", str(root / r.artifact.path)],
            "assessor": [python, "-X", "faulthandler", "-u", str(root / "fixture/independent.py"),
                "--request", str(root / job["request_artifact"].path), "--numerical-output", str(root / job["folder"] / "numerical"),
                "--worker-owner", str(root / job["folder"] / "numerical-owner/owner.json"),
                "--output", str(root / job["folder"] / "independent")],
        }
        children = {}
        for role, pid, ticks in (("numerical", 1001, 111), ("assessor", 1002, 222)):
            owner = {**coordinator_owner, "owned_pid": pid, "owned_start_ticks": ticks,
                     "coordinator_pid": 123, "command": commands[role]}
            children[role] = {"owner": artifact(root, job["folder"] + f"/{role}-owner.json", owner).as_dict(),
                "live_frame": artifact(root, job["folder"] + f"/{role}-live.json", frame(owner, commands[role], 123)).as_dict(),
                "postterminal": artifact(root, job["folder"] + f"/{role}-post.json",
                    {"pid": pid, "start_ticks": ticks, "same_generation_running": False,
                     "observed_utc": "2000-01-01T00:00:11+00:00", "proc_exists": False}).as_dict()}
        coordinator_live = artifact(root, job["folder"] + "/coordinator-live.json",
                                   frame(coordinator_owner, coordinator_owner["command"], 321))
        child_closure = artifact(root, job["folder"] + "/child-closure.json", {
            "schema_version": "fresh-solid-owned-children-terminal-candidate-1",
            "request_sha256": job["request_artifact"].sha256, "children": children,
            "coordinator_live_frame": coordinator_live.as_dict()})
        series = good_series()
        series_ref = artifact(root, job["folder"] + "/series.json", series)
        frame_ref = artifact(root, job["folder"] + "/frames.json", frames())
        public_ref = artifact(root, job["folder"] + "/public-curve.json", {
            "schema_version": "public-solid-elastic-curve-candidate-1", "job_id": key,
            "quantity": "stored_elastic_energy_J", "rows": [{"provider_time_s": row["provider_time_s"],
                "elastic_J": row["elastic_J"], "upper_reaction_N": row["body_wrench_N_Nm"][1][2]} for row in series]})
        assessment = {"schema_version": "fresh-solid-cpu-job-independent-assessment-candidate-1",
            "status": "passed_fresh_bounded_cpu_job", **{k: request[k] for k in
                ("job_id", "native_session_id", "world", "epoch", "specimen_id", "nonce", "support_revision", "profile_sha256")},
            "request_sha256": job["request_artifact"].sha256,
            "qualified_profile": self.fixture.registry.artifact.as_dict(),
            "constructor_model_sha256": self.fixture.registry.model.sha256,
            "source_sha256": self.fixture.registry.payload["source_sha256"], "runtime_versions": RUNTIME,
            "sdk_source_sha256": self.fixture.registry.payload["sdk_source_sha256"],
            "actual_device": "cpu", "CUDA_VISIBLE_DEVICES": "", "gpu_used": False,
            "model_constructions": 1, "SDK_steps_issued": 720, "SDK_steps_returned": 720,
            "original_iteration_calls": 138240, "relaxation_stage_calls": 138240,
            "post_construction_mass_rewrite": False, "cancel_requested": False, "cached_measurement_used": False,
            "actual_total_mass_kg": .00800000123195,
            "actual_job_wall_elapsed_s": .3,
            **{name: True for name in ("actual_volume_lumped_model_identity_verified",
                "raw_all_step_contact_history_and_constitutive_evidence_verified",
                "public_corrected_independent_contact_force_agreement_verified", "actual_method_guard_and_clock_verified",
                "numerical_worker_generation_evidence_bound",
                "raw_readset_hashes_verified")},
            "numerical_worker_owner": children["numerical"]["owner"],
            "numerical_worker_live_frame": children["numerical"]["live_frame"],
            "input_sha256": {r.path: r.sha256 for r in (series_ref, frame_ref, public_ref)},
            "complete_series": series_ref.as_dict(), "saved_frames": frame_ref.as_dict(),
            "public_curve": public_ref.as_dict(), "independently_rederived_metrics": independent_metrics(series)}
        if mutate:
            mutate(assessment)
        a = artifact(root, job["folder"] + "/independent.json", assessment)
        publication = artifact(root, job["folder"] + "/publication.json", {
            "schema_version": "fresh-solid-owned-publication-candidate-1", "job_id": key,
            "request_sha256": job["request_artifact"].sha256, "assessment": a.as_dict(),
            "completed_child_ownership": child_closure.as_dict()})
        outer_frame = frame({"owned_pid": 321, "owned_start_ticks": 654},
                            job["spec"].supervisor_command, 999)
        outer = {
            "launch": artifact(root, job["folder"] + "/process-launch.json", {
                "schema_version": "fresh-solid-owned-launch-candidate-2", "job_id": key,
                "supervisor_pid": 321, "supervisor_parent_pid": 999,
                "supervisor_command": list(job["spec"].supervisor_command),
                "coordinator_command": list(job["spec"].coordinator_command),
                "request": job["request_artifact"].as_dict(), "environment": dict(job["spec"].environment),
                "launch_started_utc": "2000-01-01T00:00:00+00:00", "recorded_utc": "2000-01-01T00:00:01+00:00",
                "live_generation_artifact_required": True, "post_wait_inactivity_artifact_required": True}).as_dict(),
            "live_frame": artifact(root, job["folder"] + "/supervisor-live.json", outer_frame).as_dict(),
            "postterminal": artifact(root, job["folder"] + "/supervisor-post.json", {
                "pid": 321, "start_ticks": 654, "same_generation_running": False, "proc_exists": False,
                "observed_utc": "2000-01-01T00:00:11+00:00", "actual_Popen_returncode": 0}).as_dict(),
            "witness_errors": artifact(root, job["folder"] + "/supervisor-witness-errors.json", []).as_dict()}
        self.ready[key] = {"supervisor_returncode": 0, "supervisor_pid": 321, "owner": coordinator_owner,
            "publication": publication.path, "supervisor_host_evidence": outer,
            "request": job["request_artifact"].as_dict()}


class FakePort:
    fixture_only = True

    def __init__(self, fixture):
        self.fixture = fixture
        self.guard = True
        self.released = True
        self.revision = 2
        self.applied = []
        self.events = []
        self.resets = []

    def observe(self, world, epoch, specimen, step):
        value = self.fixture.custody(world, epoch, step, self.guard)
        value["released"] = self.released
        value["support_revision"] = self.revision
        return value

    def advance(self, world, phase):
        if phase == "open_guard":
            self.guard = False
        if phase == "close_guard":
            self.guard = True
        return True

    def apply_saved_frame(self, world, frame, clock):
        self.applied.append((world, frame["index"], clock))
        return {"node_positions_m": frame["node_positions_m"], "upper_platen_center_m": frame["upper_platen_center_m"]}

    def reset_representation(self, world):
        self.resets.append(world)

    def event(self, world, payload):
        self.events.append((world, payload))


class CandidateTests(unittest.TestCase):
    def setUp(self):
        self.f = Fixture()

    def tearDown(self):
        self.f.tmp.cleanup()

    def test_profile_does_not_accept_wrong_geometry_or_unqualified_receipt(self):
        p = deepcopy(self.f.registry.payload)
        p["domain"]["geometry"] = "Schwarz-P"
        ref = artifact(self.f.root, "fixture/bad-profile.json", p)
        with self.assertRaises(ValueError):
            ProfileRegistry(self.f.root, ref, fixture=True)
        q = Artifact.parse(p["historical_v5_assessment"]).json(self.f.root)
        q["force_acquisition_qualified"] = False
        p["domain"] = deepcopy(DOMAIN)
        p["historical_v5_assessment"] = artifact(self.f.root, "fixture/refused.json", q).as_dict()
        ref = artifact(self.f.root, "fixture/refused-profile.json", p)
        with self.assertRaises(ValueError):
            ProfileRegistry(self.f.root, ref, fixture=True)

    def test_fixture_cannot_activate_production_or_spawn_process(self):
        with self.assertRaises(ValueError):
            ProfileRegistry(self.f.root, self.f.profile, fixture=False)
        jobs, _ = self.f.jobs()
        key = jobs.submit(0, self.f.parameters(), 0)
        spec = jobs._spec(jobs.jobs[key])
        with self.assertRaises(ValueError):
            OwnedProcessBackend(self.f.root).spawn(spec)

    def test_unsupported_crush_architecture_strain_and_source_mass_refused(self):
        jobs, _ = self.f.jobs()
        for field, value in (("strain", .08), ("geometry", "BCC"), ("recorded_mass_kg", .003),
                             ("author_reported_energy_J", 7.)):
            p = self.f.parameters()
            p[field] = value
            with self.assertRaises(ValueError):
                jobs.submit(0, p, 0)
        p = self.f.parameters(); p["measurement_kind"] = "absorbed_crush_energy_J"
        with self.assertRaises(ValueError):
            jobs.submit(0, p, 0)

    def test_private_actual_mass_custody_material_filters_and_crosshead_required(self):
        for field, value in (("actual_body_mass_kg", .013824), ("released", False),
            ("actual_dimensions_m", [.035, .030, .041]), ("crosshead_proxy_filtered_pair_observed", False),
            ("pad_contact_N", .001), ("robot_clear", False), ("finger_contact_N", .01)):
            c = self.f.custody(); c[field] = value
            with self.assertRaises(ValueError):
                validate_custody(c, self.f.registry, world=0, epoch=0, specimen_id="sample-0")
        for field, value in (("actual_orientation_xyzw", [0., .1, 0., .99498743710662]),
                             ("cpu_mesh_collision_enabled", True), ("newton_physx_two_way_coupling", True)):
            c = self.f.custody(); c[field] = value
            with self.assertRaises(ValueError):
                validate_custody(c, self.f.registry, world=0, epoch=0, specimen_id="sample-0")
        jobs, _ = self.f.jobs()
        p = self.f.parameters(); p["custody"]["crosshead_retracted_or_at_initial"] = False
        with self.assertRaises(ValueError):
            jobs.submit(0, p, 0)

    def test_current_step_and_typed_world_epoch_guard(self):
        jobs, _ = self.f.jobs()
        for world in (True, -1, 2):
            with self.assertRaises(ValueError):
                jobs.submit(world, self.f.parameters(), 0)
        with self.assertRaises(ValueError):
            jobs.submit(0, self.f.parameters(epoch=1), 0)
        with self.assertRaises(ValueError):
            jobs.submit(0, self.f.parameters(), 8)
        p = self.f.parameters(); p["custody"]["native_session_id"] = "2" * 32
        with self.assertRaises(ValueError): jobs.submit(0, p, 0)

    def test_whole_series_clock_force_work_volume_gates(self):
        self.assertTrue(independent_metrics(good_series())["accepted"])
        for field, index, value in (("external_work_J", 303, 10.), ("minimum_J", 0, .05),
                                    ("provider_time_s", 200, .3)):
            rows = good_series(); rows[index][field] = value
            if field == "provider_time_s":
                with self.assertRaises(ValueError): independent_metrics(rows)
            else:
                self.assertFalse(independent_metrics(rows)["accepted"])
        rows = good_series(); rows[310]["body_wrench_N_Nm"][0][2] = -1.
        self.assertFalse(independent_metrics(rows)["accepted"])
        with self.assertRaises(ValueError): independent_metrics(good_series()[:-1])

    def test_async_only_launches_once_and_never_runs_synchronous_solve(self):
        jobs, backend = self.f.jobs()
        key = jobs.submit(0, self.f.parameters(), 0)
        self.assertEqual(backend.spawned, [])
        jobs.dispatch(8); jobs.dispatch(16)
        self.assertEqual(len(backend.spawned), 1)
        self.assertIsNone(jobs.result(0, key))
        with self.assertRaises(ValueError): jobs.dispatch(24, lambda x: x)
        backend.complete(key)
        self.assertEqual(jobs.dispatch(32), [key])
        self.assertTrue(jobs.result(0, key)["fresh_acquisition_verified"])

    def test_busy_refusal_and_atomic_world_lineage(self):
        jobs, backend = self.f.jobs()
        first = jobs.submit(0, self.f.parameters(), 0)
        with self.assertRaises(ValueError): jobs.submit(0, self.f.parameters(), 0)
        second = jobs.submit(1, self.f.parameters(1), 0)
        jobs.dispatch(8)
        self.assertEqual(len(backend.spawned), 1)
        with self.assertRaises(ValueError): jobs.result(1, first)
        backend.complete(first); jobs.dispatch(16)
        self.assertEqual(backend.spawned[1].job_id, second)

    def test_reset_never_abandons_active_owner_or_publishes_stale_reply(self):
        jobs, backend = self.f.jobs()
        first = jobs.submit(0, self.f.parameters(), 0)
        jobs.dispatch(8); jobs.reset(0)
        self.assertEqual(jobs.epochs, [1, 0])
        second = jobs.submit(0, self.f.parameters(epoch=1, step=16), 16)
        jobs.dispatch(16)
        self.assertEqual(len(backend.spawned), 1)
        backend.complete(first); jobs.dispatch(24)
        self.assertNotIn(first, jobs.results)
        self.assertEqual(backend.spawned[1].job_id, second)
        with self.assertRaises(ValueError): jobs.result(0, first)
        self.assertEqual(backend.invalidated, [(first, "world_reset")])

    def test_altered_nonce_epoch_cached_flag_and_incomplete_owner_fail_closed(self):
        for field, value in (("nonce", "f" * 32), ("epoch", 17), ("cached_measurement_used", True),
                             ("SDK_steps_returned", 719), ("gpu_used", True)):
            with self.subTest(field=field):
                f = Fixture()
                try:
                    jobs, backend = f.jobs()
                    key = jobs.submit(0, f.parameters(), 0); jobs.dispatch(8)
                    backend.complete(key, lambda a: a.update({field: value}))
                    self.assertEqual(jobs.dispatch(16), [])
                    self.assertEqual(jobs.state(0, key), "failed")
                    jobs.dispatch(24); self.assertEqual(len(backend.spawned), 1)
                finally: f.tmp.cleanup()

    def test_interrupted_zero_exit_is_not_a_clean_terminal(self):
        terminal = {"supervisor_returncode": 0, "supervisor_pid": 3,
            "owner": {"status": "exited", "returncode": 0, "coordinator_pid": 3,
            "stopped": True, "owned_pid": 1, "owned_start_ticks": 2, "command": ["python"], "interruption_signal": 2}}
        with self.assertRaises(ValueError): clean_terminal(terminal, ["python"])

    def test_post_child_exit_envelope_rejects_coordinated_assessor_generation_swap(self):
        jobs, backend = self.f.jobs()
        key = jobs.submit(0, self.f.parameters(), 0); jobs.dispatch(8); backend.complete(key)
        terminal = backend.ready[key]
        publication = json.loads((self.f.root / terminal["publication"]).read_bytes())
        closure = Artifact.parse(publication["completed_child_ownership"]).json(self.f.root)
        frame_ref = Artifact.parse(closure["children"]["assessor"]["live_frame"])
        frame = frame_ref.json(self.f.root)
        fields = frame["stat_after"].rsplit(")", 1)[1].split(); fields[19] = "999999"
        frame["stat_after"] = "1002 (FIXTURE_NOT_ACTUAL_PROC) " + " ".join(fields)
        closure["children"]["assessor"]["live_frame"] = artifact(self.f.root, frame_ref.path, frame).as_dict()
        closure_ref = Artifact.parse(publication["completed_child_ownership"])
        publication["completed_child_ownership"] = artifact(self.f.root, closure_ref.path, closure).as_dict()
        artifact(self.f.root, terminal["publication"], publication)
        self.assertEqual(jobs.dispatch(16), [])
        self.assertEqual(jobs.state(0, key), "failed")

    def test_changed_registry_or_source_cannot_launch_a_job(self):
        jobs, backend = self.f.jobs()
        key = jobs.submit(0, self.f.parameters(), 0)
        self.f.registry.payload["domain"]["mass_kg"] = .009
        self.assertEqual(jobs.dispatch(8), [])
        self.assertEqual(backend.spawned, [])
        self.assertEqual(jobs.state(0, key), "failed")

    def test_shutdown_keeps_active_owner_until_terminal_and_never_retries(self):
        jobs, backend = self.f.jobs()
        key = jobs.submit(0, self.f.parameters(), 0); jobs.dispatch(8)
        jobs.request_shutdown()
        self.assertEqual(jobs.active_owned_work, [key])
        with self.assertRaises(ValueError): jobs.submit(1, self.f.parameters(1), 0)
        jobs.dispatch(16); self.assertEqual(jobs.active_owned_work, [key])
        backend.complete(key); jobs.dispatch(24)
        self.assertEqual(jobs.active_owned_work, [])
        self.assertEqual(jobs.results, {})
        self.assertEqual(len(backend.spawned), 1)

    def test_fresh_engine_context_is_new175_lineage_not_a_copied145_result(self):
        jobs, _ = self.f.jobs()
        key = jobs.submit(0, self.f.parameters(), 0)
        ref = jobs.jobs[key]["request_artifact"]
        shared = self.f.root / "fresh-context"
        context = prepare_shared_context(self.f.root, self.f.registry, ref, shared, monotonic=lambda: 123.)
        self.assertEqual(context["new_provider_software_gate"], 175)
        self.assertEqual(context["historical_numerical_engine_gate"], 172)
        self.assertEqual(context["native_job_id"], key)
        self.assertEqual(context["native_nonce"], jobs.jobs[key]["request"]["nonce"])
        self.assertFalse(context["cached_measurement_used"])
        self.assertNotIn("energy_J", context)
        self.assertNotIn("cases", context)
        for name, sha in context["input_sha256"].items():
            self.assertEqual(hashlib.sha256((shared / "frozen" / name).read_bytes()).hexdigest(), sha)
        with self.assertRaises(FileExistsError):
            prepare_shared_context(self.f.root, self.f.registry, ref, shared)

    def test_all_fixture_execution_remains_without_SDK_models_or_native_imports(self):
        prefixes = ("newton", "warp", "torch", "isaacsim", "isaaclab", "transformers")
        self.assertFalse(any(name == prefix or name.startswith(prefix + ".")
                             for name in sys.modules for prefix in prefixes))

    def test_actual_body_and_raw_force_artifacts_overrule_approved_scalar_summaries(self):
        c = self.f.custody()
        ref = Artifact.parse(c["actual_body_properties"])
        body = ref.json(self.f.root); body["actual_body_mass_kg"] = .013824
        c["actual_body_properties"] = artifact(self.f.root, ref.path, body).as_dict()
        with self.assertRaises(ValueError):
            validate_custody(c, self.f.registry, world=0, epoch=0, specimen_id="sample-0")
        c = self.f.custody()
        ref = Artifact.parse(c["actual_sensor_inputs"])
        sensor = ref.json(self.f.root); sensor["pad_contact_vector_N"] = [0., 0., .001]
        c["actual_sensor_inputs"] = artifact(self.f.root, ref.path, sensor).as_dict()
        with self.assertRaises(ValueError):
            validate_custody(c, self.f.registry, world=0, epoch=0, specimen_id="sample-0")

    def test_cross_world_filter_prim_cannot_hide_behind_same_world_summary(self):
        c = self.f.custody()
        ref = Artifact.parse(c["actual_collision_filters"])
        filters = ref.json(self.f.root)
        filters["actual_crosshead_prim"] = "/World/envs/env_1/Fixture/Crosshead"
        filters["assay_filtered_pairs"][0][0] = filters["actual_crosshead_prim"]
        c["actual_collision_filters"] = artifact(self.f.root, ref.path, filters).as_dict()
        with self.assertRaises(ValueError):
            validate_custody(c, self.f.registry, world=0, epoch=0, specimen_id="sample-0")

    def test_reset_during_file_verification_discards_late_future_without_abandoning_it(self):
        jobs, backend = self.f.jobs()
        key = jobs.submit(0, self.f.parameters(), 0); jobs.dispatch(8)
        pending = Future()
        jobs.jobs[key].update(status="validating", verification=pending)
        jobs.reset(0)
        self.assertEqual(jobs.active_owned_work, [key])
        pending.set_result({"fixture_late_reply": True})
        self.assertEqual(jobs.dispatch(16), [])
        self.assertEqual(jobs.active_owned_work, [])
        self.assertNotIn(key, jobs.results)

    def test_owner_poll_error_invalidates_but_retains_actual_attempt_until_terminal(self):
        jobs, backend = self.f.jobs()
        key = jobs.submit(0, self.f.parameters(), 0); jobs.dispatch(8)
        poll = backend.poll
        def broken(identity): raise ValueError("fixture owner observation failure")
        backend.poll = broken
        jobs.dispatch(16)
        self.assertEqual(jobs.active_owned_work, [key])
        self.assertTrue(jobs.jobs[key]["poll_errors"])
        backend.poll = poll; backend.complete(key); jobs.dispatch(24)
        self.assertEqual(jobs.active_owned_work, [])
        self.assertEqual(jobs.results, {})
        self.assertEqual(len(backend.spawned), 1)

    def test_changed_acquired_series_bytes_refused_and_no_retry(self):
        jobs, backend = self.f.jobs()
        key = jobs.submit(0, self.f.parameters(), 0); jobs.dispatch(8); backend.complete(key)
        (self.f.root / jobs.jobs[key]["folder"] / "series.json").write_bytes(b"[]")
        self.assertEqual(jobs.dispatch(16), [])
        self.assertEqual(jobs.state(0, key), "failed")
        jobs.dispatch(24); self.assertEqual(len(backend.spawned), 1)

    def test_clock_maps_exact_saved_states_not_interpolation_or_real_time(self):
        clock = SavedFrameClock(100)
        self.assertIsNone(clock.index(107))
        self.assertEqual(clock.index(108), 0)
        self.assertEqual(clock.index(115), 0)
        self.assertEqual(clock.index(116), 1)
        last = clock.evidence(100 + 5760)
        self.assertEqual(last["saved_frame_index"], 719)
        self.assertEqual(last["provider_acquisition_time_s"], .09375)
        self.assertEqual(last["room_elapsed_s"], 48.)
        self.assertFalse(last["interpolation"])
        self.assertFalse(last["two_way_coupling"])
        with self.assertRaises(ValueError): clock.index(99)

    def test_public_projection_never_exposes_actual_denominator_or_private_paths(self):
        c = Artifact("private/jobs/source-mass.json", "f" * 64)
        observation = public_observation(key="world-0-epoch-0-job-1", specimen="sample-0", energy=.007, public_curve=c)
        raw = canonical(observation).decode()
        for word in ("mass_kg", "private/", "source_parameters", "within_declared_domain", "true_body_mass"):
            self.assertNotIn(word, raw)
        self.assertEqual(observation["unit"], "J")
        self.assertEqual(observation["measurement_kind"], MEASUREMENT)

    def test_path_traversal_and_symlink_escape_refused(self):
        for name in ("../foo", "/tmp/foo", "fixture/../foo", "fixture\\foo", "./fixture/proof.json"):
            with self.assertRaises(ValueError): confined(self.f.root, name)
        with tempfile.TemporaryDirectory() as outside:
            (self.f.root / "escape").symlink_to(outside, target_is_directory=True)
            with self.assertRaises(ValueError): confined(self.f.root, "escape/file.json")

    def _through_acquisition(self):
        jobs, backend = self.f.jobs()
        port = FakePort(self.f)
        adapter = RoomCPUContactAdapter(self.f.registry, jobs, port)
        state = {"epoch": 0}
        command = {"kind": "assay", "profile_id": PROFILE_ID, "measurement_kind": MEASUREMENT,
                   "specimen_id": "sample-0", "attempt_id": "attempt-one"}
        for step in (0, 8, 16):
            self.assertEqual(adapter.handle(0, state, command, epoch=0, step=step)[0], "pending")
        key = state["assay_job_id"]
        self.assertEqual(adapter.handle(0, state, command, epoch=0, step=24)[0], "pending")
        jobs.dispatch(24); backend.complete(key); jobs.dispatch(32)
        self.assertEqual(adapter.handle(0, state, command, epoch=0, step=32)[0], "pending")
        return adapter, jobs, port, state, command

    def test_adapter_rechecks_support_before_presenting_an_actual_frame(self):
        adapter, jobs, port, state, command = self._through_acquisition()
        port.revision = 3
        result = adapter.handle(0, state, command, epoch=0, step=40)
        self.assertEqual(result[0], "refused")
        self.assertIsNone(state["assay"])
        self.assertEqual(port.applied, [])
        self.assertIsNone(jobs.result(0, state["assay_job_id"]))

    def test_post_open_custody_loss_never_releases_assay(self):
        adapter, jobs, port, state, command = self._through_acquisition()
        for step in range(40, 32 + 5761, 8):
            self.assertEqual(adapter.handle(0, state, command, epoch=0, step=step)[0], "pending")
        adapter.handle(0, state, command, epoch=0, step=32 + 5768)
        adapter.handle(0, state, command, epoch=0, step=32 + 5776)
        port.released = False
        outcome = adapter.handle(0, state, command, epoch=0, step=32 + 5784)
        self.assertEqual(outcome[0], "refused")
        self.assertIsNone(state["assay"])
        self.assertNotIn("public_assay", state)

    def test_complete_typed_fixture_applies_all720_frames_then_rechecks_open_guard(self):
        adapter, jobs, port, state, command = self._through_acquisition()
        for step in range(40, 32 + 5761, 8):
            self.assertEqual(adapter.handle(0, state, command, epoch=0, step=step)[0], "pending")
        adapter.handle(0, state, command, epoch=0, step=32 + 5768)
        adapter.handle(0, state, command, epoch=0, step=32 + 5776)
        outcome = adapter.handle(0, state, command, epoch=0, step=32 + 5784)
        self.assertEqual(outcome, ("completed", None))
        self.assertEqual([row[1] for row in port.applied], list(range(720)))
        self.assertEqual(state["public_assay"]["unit"], "J")
        self.assertNotIn("mass_kg", canonical(state["public_assay"]).decode())

    def test_skipped_native_tick_cannot_jump_crosshead_to_final_frame(self):
        adapter, jobs, port, state, command = self._through_acquisition()
        outcome = adapter.handle(0, state, command, epoch=0, step=5792)
        self.assertEqual(outcome, ("refused", "missed_or_reversed_native_control_boundary"))
        self.assertEqual(port.applied, [])
        self.assertIsNone(state["assay"])

    def test_same_tick_repeat_is_idempotent_and_reset_clears_only_world_presentation(self):
        adapter, jobs, port, state, command = self._through_acquisition()
        adapter.handle(0, state, command, epoch=0, step=40)
        adapter.handle(0, state, command, epoch=0, step=40)
        self.assertEqual(len(port.applied), 1)
        adapter.render_requests.append({"world": 1, "epoch": 0})
        jobs.reset(0); adapter.reset(0)
        self.assertEqual(adapter.render_requests, [{"world": 1, "epoch": 0}])
        self.assertEqual(jobs.epochs, [1, 0])


    def test_child_completion_never_asserts_live_parent_returncode(self):
        owner = {"status": "exited", "returncode": 0, "stopped": True,
            "owned_pid": 1001, "owned_start_ticks": 111, "coordinator_pid": 123,
            "command": ["fixture-python"]}
        clean_owned_child(owner, ["fixture-python"], supervisor_pid=123)
        for key in ("interruption_signal", "termination_signal", "forced_kill"):
            with self.subTest(key=key), self.assertRaises(ValueError):
                clean_owned_child({**owner, key: 2}, ["fixture-python"], supervisor_pid=123)
        with self.assertRaises(ValueError):
            clean_owned_child(owner, ["fixture-python"], supervisor_pid=999)

    def test_actual_outer_returncode_none_nonzero_and_signal_refused(self):
        owner = {"status": "exited", "returncode": 0, "stopped": True,
            "owned_pid": 123, "owned_start_ticks": 456, "coordinator_pid": 321,
            "command": ["fixture-python"]}
        for code in (None, 1, -9, True):
            with self.subTest(code=code), self.assertRaises(ValueError):
                clean_terminal({"owner": owner, "supervisor_pid": 321,
                    "supervisor_returncode": code}, ["fixture-python"])
        clean_terminal({"owner": owner, "supervisor_pid": 321,
            "supervisor_returncode": 0}, ["fixture-python"])

    def test_no_supervisor_positive_frame_fails_without_retry(self):
        jobs, backend = self.f.jobs()
        key = jobs.submit(0, self.f.parameters(), 0); jobs.dispatch(8); backend.complete(key)
        del backend.ready[key]["supervisor_host_evidence"]["live_frame"]
        self.assertEqual(jobs.dispatch(16), [])
        self.assertEqual(jobs.state(0, key), "failed")
        jobs.dispatch(24); self.assertEqual(len(backend.spawned), 1)

    def test_foreign_supervisor_raw_generation_refused_even_after_rehash(self):
        jobs, backend = self.f.jobs()
        key = jobs.submit(0, self.f.parameters(), 0); jobs.dispatch(8); backend.complete(key)
        proof = backend.ready[key]["supervisor_host_evidence"]
        ref = Artifact.parse(proof["live_frame"]); frame = ref.json(self.f.root)
        fields = frame["stat_after"].rsplit(")", 1)[1].split(); fields[19] = "999999"
        frame["stat_after"] = "321 (FIXTURE_NOT_ACTUAL_PROC) " + " ".join(fields)
        proof["live_frame"] = artifact(self.f.root, ref.path, frame).as_dict()
        self.assertEqual(jobs.dispatch(16), [])
        self.assertEqual(jobs.state(0, key), "failed")

    def test_no_supervisor_after_exit_proof_refused(self):
        jobs, backend = self.f.jobs()
        key = jobs.submit(0, self.f.parameters(), 0); jobs.dispatch(8); backend.complete(key)
        del backend.ready[key]["supervisor_host_evidence"]["postterminal"]
        self.assertEqual(jobs.dispatch(16), [])
        self.assertEqual(jobs.state(0, key), "failed")

    def test_supervisor_post_before_child_exit_or_still_live_refused(self):
        jobs, backend = self.f.jobs()
        key = jobs.submit(0, self.f.parameters(), 0); jobs.dispatch(8); backend.complete(key)
        proof = backend.ready[key]["supervisor_host_evidence"]
        ref = Artifact.parse(proof["postterminal"]); post = ref.json(self.f.root)
        for change in ({"observed_utc": "2000-01-01T00:00:09+00:00"},
                       {"same_generation_running": True}, {"start_ticks": 999},
                       {"actual_Popen_returncode": 1}):
            with self.subTest(change=change):
                proof["postterminal"] = artifact(self.f.root, ref.path, {**post, **change}).as_dict()
                with self.assertRaises(ValueError):
                    verify_outer_ownership(self.f.root, jobs.jobs[key], backend.ready[key], self.f.registry)

    def test_outer_monitor_preserves_missing_generation_without_any_process_spawn(self):
        jobs, backend = self.f.jobs()
        key = jobs.submit(0, self.f.parameters(), 0); jobs.dispatch(8)
        actual = OwnedProcessBackend(self.f.root)
        spec = jobs.jobs[key]["spec"]
        # An already-terminal fake Popen has no live generation. This method
        # never starts a process/thread or reads /proc in this pure fixture.
        process = SimpleNamespace(pid=321, poll=lambda: 1)
        state = {"parent_pid": 999}
        actual._witness_outer(process, spec, None, state)
        self.assertIn("No positive outer generation", state["witness_error"])
        errors = Artifact.parse(state["errors_artifact"]).json(self.f.root)
        self.assertTrue(errors)
        self.assertFalse((self.f.root / spec.folder / "supervisor-live.json").exists())

    def test_outer_monitor_binds_actual_poll_value_with_pure_readback_fixture(self):
        jobs, backend = self.f.jobs()
        key = jobs.submit(0, self.f.parameters(), 0); jobs.dispatch(8); backend.complete(key)
        terminal = backend.ready[key]
        proof = terminal["supervisor_host_evidence"]
        sample_frame = Artifact.parse(proof["live_frame"]).json(self.f.root)
        sample_post = Artifact.parse(proof["postterminal"]).json(self.f.root)
        spec = jobs.jobs[key]["spec"]
        # Existing positive fixture artifacts are moved aside; the monitor must
        # create its own new outputs, never overwrite an earlier attempt.
        for field in ("live_frame", "postterminal", "witness_errors"):
            path = self.f.root / proof[field]["path"]
            path.rename(path.with_suffix(".fixture-original"))
        owner_path = self.f.root / spec.folder / "owner/owner.json"
        owner_path.parent.mkdir()
        owner_path.write_bytes(canonical(terminal["owner"]))
        polls = iter((None, None, 0, 0))
        process = SimpleNamespace(pid=321, poll=lambda: next(polls, 0))
        state = {"parent_pid": 999}
        actual = OwnedProcessBackend(self.f.root)
        with patch.object(owned_jobs, "capture_process_generation", return_value=sample_frame), \
             patch.object(owned_jobs, "observe_inactive_generation", return_value=sample_post):
            actual._witness_outer(process, spec, None, state)
        self.assertNotIn("witness_error", state)
        observed = state["terminal"]
        observed["supervisor_host_evidence"]["witness_errors"] = state["errors_artifact"]
        self.assertEqual(observed["supervisor_returncode"], 0)
        self.assertEqual(verify_outer_ownership(self.f.root, jobs.jobs[key], observed, self.f.registry),
                         observed["supervisor_host_evidence"])

    def test_host_capture_and_artifact_checks_are_outside_poll_callback(self):
        import inspect
        spawn_source = inspect.getsource(OwnedProcessBackend.spawn)
        poll_source = inspect.getsource(OwnedProcessBackend.poll)
        self.assertIn("thread.start()", spawn_source)
        self.assertNotIn("capture_process_generation(", spawn_source)
        self.assertNotIn(".join(", poll_source)
        self.assertNotIn(".read_bytes(", poll_source)
        self.assertNotIn("hashlib", poll_source)


if __name__ == "__main__":
    unittest.main(verbosity=2)

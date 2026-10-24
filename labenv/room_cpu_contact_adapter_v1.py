"""REPORTS-ONLY CANDIDATE: private instrument state machine and exact clock map.

The native Port must read actual scene/sensor/body inputs and apply/read back
actual saved solver frames. Tests use a fake port; no Isaac/USD/Torch/solver
import is present. Rendering only consumes already acquired saved states.
"""
from copy import deepcopy
from dataclasses import dataclass
from fractions import Fraction
import json


# Explicit project root for direct owned entrypoints.
import sys as _project_sys
from pathlib import Path as _ProjectPath
_project_sys.path.insert(0, str(_ProjectPath(__file__).resolve().parents[1]))

from labenv.cpu_contact_contract_v1 import (
    Artifact, DOMAIN, MEASUREMENT, PROFILE_ID, digest, finite, integer,
    public_observation, require, validate_custody,
)


@dataclass(frozen=True)
class SavedFrameClock:
    """One actual720-substep record displayed at control boundaries.

    Provider acquisition=(index+1)/7680 s, room frame application occurs every
    eight1/120s native steps. The48s display is512x provider time: an explicit
    replay of this FRESH completed instrument job, not co-simulation or a new
    numerical solve. No interpolated/invented nodes or platen states.
    """
    start_room_step: int
    room_physics_dt: Fraction = Fraction(1, 120)
    room_steps_per_saved_frame: int = 8

    def __post_init__(self):
        integer(self.start_room_step)
        require(self.room_physics_dt == Fraction(1, 120)
                and self.room_steps_per_saved_frame == 8, "Only explicit qualified-future clock mapping supported")

    def index(self, room_step):
        integer(room_step)
        require(room_step >= self.start_room_step, "Room clock moved backwards")
        elapsed = room_step - self.start_room_step
        return None if elapsed < 8 else min(719, elapsed // 8 - 1)

    def evidence(self, room_step):
        index = self.index(room_step)
        require(index is not None, "No acquired frame belongs to this room boundary yet")
        return {"saved_frame_index": index, "provider_acquisition_time_s": float(Fraction(index + 1, 7680)),
                "provider_drive_time_s": float(Fraction(index, 7680)),
                "room_application_step": room_step,
                "room_elapsed_s": float((room_step - self.start_room_step) * self.room_physics_dt),
                "display_time_scale": 512,
                "representation": "actual_saved_frame_from_fresh_completed_CPU_job",
                "interpolation": False, "two_way_coupling": False}


def validate_frame(frame, index):
    require(set(frame) == {"index", "provider_acquisition_time_s", "provider_drive_time_s",
                         "node_positions_m", "upper_platen_center_m"}, "Explicit saved frame schema required")
    require(frame["index"] == index
            and abs(finite(frame["provider_acquisition_time_s"]) - float(Fraction(index + 1, 7680))) < 1e-14
            and abs(finite(frame["provider_drive_time_s"]) - float(Fraction(index, 7680))) < 1e-14,
            "Acquisition and consumed-drive clocks must not be interchanged")
    require(type(frame["node_positions_m"]) is list and len(frame["node_positions_m"]) == 216,
            "Exactly216 acquired node positions required")
    for point in frame["node_positions_m"]:
        require(type(point) is list and len(point) == 3, "Three coordinates per actual node required")
        for value in point:
            finite(value)
    require(type(frame["upper_platen_center_m"]) is list and len(frame["upper_platen_center_m"]) == 3,
            "Actual acquired upper-platen pose required")
    for value in frame["upper_platen_center_m"]:
        finite(value)


class RoomCPUContactAdapter:
    """Factory-returned instrument over a NEW explicit native Port.

    Port interface: observe(world,epoch,specimen,step)->private custody;
    advance(world,phase)->bool (actual motor/interlock readback, no solve);
    apply_saved_frame(world,frame,clock)->actual mesh/platen readback;
    reset_representation(world), event(world,payload).

    Future source qualification must inspect actual Port implementation and
    prove body/filter/sensor APIs. A fake port is never room qualification.
    """
    def __init__(self, registry, jobs, port):
        self.registry, self.jobs, self.port = registry, jobs, port
        self.cycles = {}
        self.render_requests = []
        self.meshes = {}  # Actual USD handles belong to the future native Port.

    def solve(self, parameters, batch_index):
        raise ValueError("Synchronous numerical solve is forbidden; inject FreshOwnedContactJobs into NEW core")

    def _observe(self, world, epoch, specimen, step, *, guard_closed=True, expected_platen=None):
        snapshot = self.port.observe(world, epoch, specimen, step)
        require(snapshot["physics_step"] == step, "Actual current-step sensor/body observation required")
        # The same raw private interlock inputs are checked in either phase;
        # opening never gets disguised as a closed-guard observation.
        require(snapshot["guard_closed"] is guard_closed, "Physical guard position differs from phase")
        validate_custody(snapshot, self.registry, world=world, epoch=epoch,
                         specimen_id=specimen, guard_closed=guard_closed)
        if expected_platen is None:
            require(snapshot["crosshead_retracted_or_at_initial"] is True,
                    "Actual initial/retracted crosshead readback required")
        else:
            actual = snapshot["actual_upper_platen_center_m"]
            require(type(actual) is list and len(actual) == 3
                    and all(abs(finite(a) - b) <= 5e-6 for a, b in zip(actual, expected_platen)),
                    "Actual process crosshead changed from the last applied saved frame")
        return snapshot

    def _same_loaded_identity(self, initial, current):
        for field in ("native_session_id", "world", "epoch", "specimen_id", "support_revision", "actual_body_mass_kg",
            "actual_dimensions_m", "actual_COM_m", "actual_rigid_inertia_kg_m2", "material",
            "geometry_contract_sha256", "construction_model_sha256", "actual_orientation_xyzw"):
            require(current[field] == initial[field], "Loaded identity/revision changed during acquisition: " + field)

    def _refuse(self, world, cycle, reason):
        if cycle.get("job_id"):
            self.jobs.invalidate(world, cycle["job_id"], reason)
        cycle["phase"] = "refused"
        self.port.reset_representation(world)
        self.port.event(world, {"outcome": "cpu_elastic_assay_refused", "reason": reason,
                                "job_id": cycle.get("job_id"), "room_qualified": False})
        return "refused", reason

    def handle(self, world, state, command, *, epoch, step, **unused_native_inputs):
        """One nonblocking native control tick. No wait/solver/auditor here."""
        integer(world); integer(epoch); integer(step)
        require(state.get("epoch") == epoch and self.jobs.epochs[world] == epoch,
                "Controller/jobs epoch mismatch")
        require("jobs" not in unused_native_inputs or unused_native_inputs["jobs"] is self.jobs,
                "Core and instrument must share the NEW asynchronous jobs object")
        require(set(command) == {"kind", "profile_id", "measurement_kind", "specimen_id", "attempt_id"}
                and command["kind"] == "assay" and command["profile_id"] == PROFILE_ID
                and command["measurement_kind"] == MEASUREMENT,
                "Only the typed elastic solid assay command is supported")
        cycle = self.cycles.get(world)
        if cycle is None:
            cycle = {"epoch": epoch, "command_sha256": digest(command), "specimen": command["specimen_id"],
                     "phase": "close_guard", "last_room_step": step, "last_frame": None}
            self.cycles[world] = cycle
            state["assay"] = None
            state.pop("public_assay", None)
        require(cycle["epoch"] == epoch and cycle["command_sha256"] == digest(command),
                "An in-flight assay cannot change epoch/request/specimen")
        if not 0 <= step - cycle["last_room_step"] <= 8:
            return self._refuse(world, cycle, "missed_or_reversed_native_control_boundary")
        cycle["last_room_step"] = step
        phase = cycle["phase"]
        if phase == "refused":
            return "refused", "previous_assay_refusal_retained"
        try:
            if phase in ("close_guard", "approach", "retract", "open_guard"):
                if self.port.advance(world, phase):
                    cycle["phase"] = {"close_guard": "approach", "approach": "submit",
                                      "retract": "open_guard", "open_guard": "verify_open"}[phase]
            elif phase == "submit":
                custody = self._observe(world, epoch, cycle["specimen"], step)
                cycle["initial_custody"] = custody
                parameters = {"profile_id": PROFILE_ID, "measurement_kind": MEASUREMENT,
                              "specimen_id": cycle["specimen"], "custody": custody}
                key = self.jobs.submit(world, parameters, step)
                cycle.update(phase="wait", job_id=key)
                state["assay_job_id"] = key
                self.port.event(world, {"outcome": "fresh_cpu_job_submitted", "job_id": key,
                    "request_sha256": self.jobs.jobs[key]["request_artifact"].sha256,
                    "actual_custody_evaluator_only": True})
            elif phase in ("wait", "present"):
                prior_frame = None if cycle["last_frame"] is None else cycle["frames"][cycle["last_frame"]]["upper_platen_center_m"]
                current = self._observe(world, epoch, cycle["specimen"], step, expected_platen=prior_frame)
                self._same_loaded_identity(cycle["initial_custody"], current)
                status = self.jobs.state(world, cycle["job_id"])
                if status in ("failed", "invalid", "cancel_requested"):
                    return self._refuse(world, cycle, "fresh_owned_job_" + status)
                if phase == "wait":
                    result = self.jobs.result(world, cycle["job_id"])
                    if result is not None:
                        require(result["support_revision"] == current["support_revision"], "Stale support revision")
                        frames_ref = Artifact.parse(result["frames"])
                        frames = frames_ref.json(self.registry.root)
                        require(type(frames) is list and len(frames) == 720, "All actual fresh frames required")
                        for i, frame in enumerate(frames):
                            validate_frame(frame, i)
                        cycle.update(phase="present", result=result, frames=frames,
                                     frames_artifact=frames_ref, clock=SavedFrameClock(step))
                else:
                    index = cycle["clock"].index(step)
                    if index is not None and index != cycle["last_frame"]:
                        # Reopen the exact acquired artifact. No generated motion
                        # or cache from a different world/run may be substituted.
                        frame = cycle["frames"][index]
                        clock = cycle["clock"].evidence(step)
                        actual = self.port.apply_saved_frame(world, deepcopy(frame), clock)
                        require(actual["node_positions_m"] == frame["node_positions_m"]
                                and len(actual["upper_platen_center_m"]) == 3
                                and all(abs(finite(a) - b) <= 5e-6 for a, b in
                                    zip(actual["upper_platen_center_m"], frame["upper_platen_center_m"])),
                                "Actual room mesh/platen readback differs from acquired saved frame")
                        cycle["last_frame"] = index
                        self.render_requests.append({"world": world, "epoch": epoch,
                            "job_id": cycle["job_id"], "frame": index,
                            "frames_sha256": cycle["frames_artifact"].sha256,
                            "actual_crosshead_readback_m": actual["upper_platen_center_m"],
                            "crosshead_readback_tolerance_m": 5e-6, **clock})
                        self.port.event(world, {"outcome": "actual_cpu_frame_applied", "job_id": cycle["job_id"], **clock})
                    if index == 719:
                        cycle["phase"] = "retract"
            elif phase == "verify_open":
                current = self._observe(world, epoch, cycle["specimen"], step, guard_closed=False)
                self._same_loaded_identity(cycle["initial_custody"], current)
                # Recheck the result AFTER actual guard opening/physical motion,
                # not merely before the long frame presentation/retraction.
                result = self.jobs.result(world, cycle["job_id"])
                require(result is not None and result == cycle["result"], "Result was reset/invalidated before release")
                cycle["frames_artifact"].read(self.registry.root)
                state["assay"] = deepcopy(result)  # Evaluator-private; explicit public projection below.
                state["public_assay"] = public_observation(key=cycle["job_id"], specimen=cycle["specimen"],
                    energy=result["metrics"]["energy_J"], public_curve=Artifact.parse(result["public_curve"]))
                self.port.reset_representation(world)
                self.port.event(world, {"outcome": "fresh_elastic_assay_acquired",
                    "job_id": cycle["job_id"], "public_observation": state["public_assay"],
                    "final_custody_sha256": digest(current)})
                del self.cycles[world]
                return "completed", None
            else:
                raise ValueError("Unknown instrument state")
        except (OSError, ValueError, KeyError, TypeError, IndexError) as exc:
            return self._refuse(world, cycle, repr(exc))
        return "pending", None

    def reset(self, world):
        # The NEW core calls jobs.reset(world) exactly once, then this method.
        # An adapter cannot silently increment a second epoch or kill a worker.
        self.cycles.pop(world, None)
        self.render_requests[:] = [row for row in self.render_requests if row["world"] != world]
        self.port.reset_representation(world)


class CPUContactInstrumentFactory:
    """Reviewable factory seam; explicit NEW jobs/Port injection is mandatory."""
    def __init__(self, registry, jobs, port_factory):
        self.registry, self.jobs, self.port_factory = registry, jobs, port_factory

    def __call__(self, **native_arguments):
        port = self.port_factory(**native_arguments)
        require(getattr(port, "fixture_only", None) is self.registry.fixture,
                "Actual native Port/fixture scope must match registry")
        return RoomCPUContactAdapter(self.registry, self.jobs, port)

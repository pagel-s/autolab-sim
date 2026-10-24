"""REPORTS-ONLY CANDIDATE: asynchronous fresh owned CPU instrument lifecycle.

No numerical solver is imported or invoked here. A future175-qualified NEW
coordinator entry must build one new model, run one cycle, run its independent
raw assessor, and publish only after all owned work is terminal. The candidate entry is
implemented for review but not promoted or executed. Fake backends are unit fixtures.
"""
from copy import deepcopy
from concurrent.futures import Future, ThreadPoolExecutor
from dataclasses import dataclass
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import subprocess
import threading
from uuid import uuid4


# Explicit project root for direct owned entrypoints.
import sys as _project_sys
from pathlib import Path as _ProjectPath
_project_sys.path.insert(0, str(_ProjectPath(__file__).resolve().parents[1]))

from labenv.cpu_contact_contract_v1 import (
    Artifact, ASSESSMENT_SCHEMA, DOMAIN, REQUEST_SCHEMA, RUNTIME,
    canonical, confined, digest, finite, independent_metrics, integer,
    job_lineage, require, validate_custody,
)


def save_new(path, value):
    """Never replace an old request/result/attempt, including failed attempts."""
    with Path(path).open("xb") as stream:
        stream.write(canonical(value) + b"\n")
        stream.flush()
        os.fsync(stream.fileno())


@dataclass(frozen=True)
class LaunchSpec:
    job_id: str
    folder: str
    request: Artifact
    coordinator_command: tuple
    supervisor_command: tuple
    environment: tuple
    fixture_only: bool


def artifact_reference(root, path):
    path = Path(path).resolve()
    return Artifact(str(path.relative_to(root)), hashlib.sha256(path.read_bytes()).hexdigest()).as_dict()


def capture_process_generation(root, pid, command, parent_pid, *, start_ticks=None):
    """Actual read-only /proc capture in the namespace owning this process.

    A namespace mismatch/missing generation fails; it never becomes a positive
    proof. Numerical kernels, callbacks, signals and retries are absent here.
    """
    proc = Path("/proc") / str(pid)
    started = datetime.now(timezone.utc).isoformat()
    before = (proc / "stat").read_text()
    fields = before.rsplit(")", 1)[1].split()
    actual_command = [v.decode() for v in (proc / "cmdline").read_bytes().split(b"\0") if v]
    cwd = str((proc / "cwd").resolve())
    executable = (proc / "exe").resolve()
    maps = (proc / "maps").read_text()
    wanted = {"CUDA_VISIBLE_DEVICES", "PYTHONNOUSERSITE", "PYTHONPATH", "OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"}
    environment = {}
    for value in (proc / "environ").read_bytes().split(b"\0"):
        key, _, text = value.partition(b"=")
        if key.decode(errors="replace") in wanted:
            environment[key.decode()] = text.decode()
    after = (proc / "stat").read_text()
    tail = after.rsplit(")", 1)[1].split()
    ticks = int(fields[19])
    require(before.startswith(str(pid) + " (") and after.startswith(str(pid) + " (")
            and ticks == int(tail[19]) and (start_ticks is None or ticks == start_ticks)
            and fields[0] not in ("Z", "X", "x") and tail[0] not in ("Z", "X", "x")
            and int(fields[1]) == int(tail[1]) == parent_pid
            and actual_command == list(command) and cwd == str(root) and maps,
            "Actual host generation/parent/argv/cwd snapshot mismatch")
    return {"pid": pid, "start_ticks": ticks, "stat_before": before, "stat_after": after,
            "argv": actual_command, "cwd": cwd, "environment": environment,
            "executable": str(executable), "executable_sha256": hashlib.sha256(executable.read_bytes()).hexdigest(),
            "maps": maps, "observed_utc_start": started,
            "observed_utc_end": datetime.now(timezone.utc).isoformat()}


def observe_inactive_generation(pid, start_ticks):
    result = {"pid": pid, "start_ticks": start_ticks,
              "observed_utc": datetime.now(timezone.utc).isoformat()}
    try:
        raw = Path(f"/proc/{pid}/stat").read_text()
        fields = raw.rsplit(")", 1)[1].split()
        result.update(raw_stat=raw, same_generation_running=int(fields[19]) == start_ticks
                      and fields[0] not in ("Z", "X", "x"))
    except (FileNotFoundError, ProcessLookupError):
        result.update(proc_exists=False, same_generation_running=False)
    require(result["same_generation_running"] is False, "Original owned generation remains active")
    return result


class OwnedProcessBackend:
    """Future process port with a durable direct-Popen outer witness.

    spawn()/poll() never run physics or host-proof validation on the native
    control thread. A monitor retains the actual outer generation and observes
    post-wait inactivity. Missing evidence fails publication after the process
    drains. No timeout signal, kill, forced retry or invented proof is present.
    """
    def __init__(self, root):
        self.root = Path(root).resolve()
        self.processes = {}
        self.witnesses = {}

    def _witness_outer(self, process, spec, launch_error, result):
        folder = confined(self.root, spec.folder)
        errors, frame = [], None
        wake = threading.Event()
        try:
            while process.poll() is None:
                if frame is None:
                    try:
                        candidate = capture_process_generation(self.root, process.pid,
                            spec.supervisor_command, result["parent_pid"])
                        # If this direct Popen child exited during capture, a
                        # later reused PID cannot be accepted as its generation.
                        require(process.poll() is None, "Outer exited during live capture")
                        save_new(folder / "supervisor-live.json", candidate)
                        frame = candidate
                    except (OSError, ValueError, KeyError, TypeError) as exc:
                        errors.append({"observed_utc": datetime.now(timezone.utc).isoformat(), "error": repr(exc)})
                wake.wait(.01)
            code = process.poll()  # Actual direct-child return code after waitpid.
            terminal = {"supervisor_returncode": code, "supervisor_pid": process.pid,
                "publication": f"{spec.folder}/publication.json", "request": spec.request.as_dict(),
                "launch_binding_failed": launch_error}
            try:
                terminal["owner"] = json.loads((folder / "owner/owner.json").read_bytes())
            except (OSError, ValueError) as exc:
                terminal["owner_error"] = repr(exc)
            if frame is None:
                raise ValueError("No positive outer generation was observed; no retry permitted")
            post = observe_inactive_generation(process.pid, frame["start_ticks"])
            post["actual_Popen_returncode"] = code
            save_new(folder / "supervisor-post.json", post)
            terminal["supervisor_host_evidence"] = {
                "launch": artifact_reference(self.root, folder / "process-launch.json"),
                "live_frame": artifact_reference(self.root, folder / "supervisor-live.json"),
                "postterminal": artifact_reference(self.root, folder / "supervisor-post.json")}
            result["terminal"] = terminal
        except (OSError, ValueError, KeyError, TypeError) as exc:
            errors.append({"observed_utc": datetime.now(timezone.utc).isoformat(), "error": repr(exc)})
            # The monitor reaches this point only after the actual child exit,
            # or after a witness error; poll() still tracks any live process.
            result["witness_error"] = repr(exc)
        finally:
            try:
                save_new(folder / "supervisor-witness-errors.json", errors)
                result["errors_artifact"] = artifact_reference(self.root, folder / "supervisor-witness-errors.json")
            except OSError as exc:
                result["witness_error"] = repr(exc)

    def spawn(self, spec):
        require(not spec.fixture_only, "A fixture cannot launch any real process")
        require(spec.job_id not in self.processes, "No repeated owned attempt")
        folder = confined(self.root, spec.folder)
        require(not (folder / "process-launch.json").exists(), "Existing attempt must not be overwritten")
        environment = {**os.environ, **dict(spec.environment)}
        environment["AUTOLAB_OWNED_COMMAND_PARENT_PID"] = str(os.getpid())
        for key in ("PYTHONHOME", "PYTHONMALLOC"):
            environment.pop(key, None)
        started = datetime.now(timezone.utc).isoformat()
        with (folder / "outer.log").open("xb") as stream:
            process = subprocess.Popen(list(spec.supervisor_command), cwd=self.root,
                env=environment, stdin=subprocess.DEVNULL, stdout=stream,
                stderr=subprocess.STDOUT, start_new_session=True)
        self.processes[spec.job_id] = (process, spec)
        identity = {"job_id": spec.job_id, "supervisor_pid": process.pid}
        state = {"parent_pid": os.getpid()}
        self.witnesses[spec.job_id] = state
        try:
            save_new(folder / "process-launch.json", {
                "schema_version": "fresh-solid-owned-launch-candidate-2", "job_id": spec.job_id,
                "supervisor_pid": process.pid, "supervisor_parent_pid": state["parent_pid"],
                "supervisor_command": list(spec.supervisor_command),
                "coordinator_command": list(spec.coordinator_command), "request": spec.request.as_dict(),
                "environment": dict(spec.environment), "launch_started_utc": started,
                "recorded_utc": datetime.now(timezone.utc).isoformat(),
                "live_generation_artifact_required": True, "post_wait_inactivity_artifact_required": True})
        except OSError as exc:
            identity["launch_binding_failed"] = repr(exc)
        # No host reads, hashing or thread join in this control callback.
        thread = threading.Thread(target=self._witness_outer,
            args=(process, spec, identity.get("launch_binding_failed"), state),
            name="direct-owned-CPU-supervisor-witness", daemon=False)
        state["thread"] = thread
        try:
            thread.start()
        except RuntimeError as exc:
            state["witness_error"] = repr(exc)
        return identity

    def poll(self, identity):
        process, _ = self.processes[identity["job_id"]]
        if process.poll() is None:
            return None
        state = self.witnesses[identity["job_id"]]
        if state["thread"].is_alive():
            return None
        if state.get("witness_error") or "terminal" not in state:
            return {"supervisor_returncode": process.returncode,
                "supervisor_witness_error": state.get("witness_error", "No terminal witness result")}
        terminal = deepcopy(state["terminal"])
        terminal["supervisor_host_evidence"]["witness_errors"] = state["errors_artifact"]
        return terminal

    def invalidate(self, identity, reason):
        _, spec = self.processes[identity["job_id"]]
        path = confined(self.root, spec.folder) / "cancel-request.json"
        if not path.exists():
            save_new(path, {"job_id": spec.job_id, "reason": reason,
                "requested_utc": datetime.now(timezone.utc).isoformat(),
                "cooperative_only": True, "signals_sent": False})


def clean_owned_child(owner, expected_command, *, supervisor_pid):
    """Validate a completed child, without asserting its live parent's exit.

    run_owned() waits for this child. Its coordinator may still be running and
    must never supply an invented supervisor return code to this validator.
    """
    require(type(owner["returncode"]) is int, "Typed child process returncode required")
    require(owner["status"] == "exited" and owner["returncode"] == 0 and owner["stopped"] is True,
            "Clean terminal owned child required")
    require(not any(owner.get(key) for key in ("interruption_signal", "termination_signal", "forced_kill")),
            "Interrupted/killed children can never publish, even if exitcode0")
    integer(owner["owned_pid"], minimum=1)
    integer(owner["owned_start_ticks"], minimum=1)
    integer(owner["coordinator_pid"], minimum=1)
    integer(supervisor_pid, minimum=1)
    require(owner["command"] == list(expected_command), "Exact owned child argv required")
    require(owner["coordinator_pid"] == supervisor_pid, "Child supervisor identity changed")


def clean_terminal(terminal, expected_command):
    """Validate the real outer Popen result after the backend observes exit.

    This is distinct from child completion inside a still-running coordinator.
    None/nonzero/signalled outer results are never replaced by a synthetic0.
    """
    require(not terminal.get("launch_binding_failed") and not terminal.get("owner_error")
            and not terminal.get("supervisor_witness_error"),
            "Missing launch/terminal evidence invalidates an actual attempt")
    require(type(terminal["supervisor_returncode"]) is int and terminal["supervisor_returncode"] == 0,
            "Actual outer supervisor must have exited cleanly")
    clean_owned_child(terminal["owner"], expected_command,
                      supervisor_pid=terminal["supervisor_pid"])


def _clock(value):
    result = datetime.fromisoformat(value)
    require(result.tzinfo is not None, "Timezone required for retained lifetime")
    return result


def _validate_process_frame(frame, *, pid, start_ticks, command, registry,
                            parent_pid, lifetime_start, lifetime_end):
    """Check raw process evidence against explicit identities, not passed flags."""
    integer(pid, minimum=1); integer(start_ticks, minimum=1); integer(parent_pid, minimum=1)
    require(frame["pid"] == pid and frame["start_ticks"] == start_ticks
            and frame["argv"] == list(command) and frame["cwd"] == str(registry.root)
            and frame["environment"] == {"CUDA_VISIBLE_DEVICES": "", "PYTHONNOUSERSITE": "1",
                "PYTHONPATH": str(registry.root / "integrations/contact_cpu_bootstrap_v1"),
                "OMP_NUM_THREADS": "2", "OPENBLAS_NUM_THREADS": "2", "MKL_NUM_THREADS": "2"}
            and frame["executable_sha256"] == registry.payload["python_executable"]["sha256"],
            "Retained generation/argv/cwd/native environment evidence required")
    require(frame["executable"] == str(registry.root / registry.payload["python_executable"]["path"])
            and type(frame["maps"]) is str and bool(frame["maps"]), "Actual executable/maps readback required")
    for name in ("stat_before", "stat_after"):
        raw = frame[name]
        require(type(raw) is str and raw.startswith(str(pid) + " ("), "Raw proc pid mismatch")
        fields = raw.rsplit(")", 1)[1].split()
        require(len(fields) >= 20 and fields[0] not in ("Z", "X", "x")
                and int(fields[1]) == parent_pid and int(fields[19]) == start_ticks,
                "Raw proc generation/parent/stability evidence failed")
    require(_clock(lifetime_start) <= _clock(frame["observed_utc_start"])
            <= _clock(frame["observed_utc_end"]) <= _clock(lifetime_end),
            "Live evidence is outside this exact lifetime")


def _live_frame(frame, owner, command, registry, parent_pid):
    _validate_process_frame(frame, pid=owner["owned_pid"], start_ticks=owner["owned_start_ticks"],
        command=command, registry=registry, parent_pid=parent_pid,
        lifetime_start=owner["started_utc"], lifetime_end=owner["finished_utc"])


def _inactive_frame(post, *, pid, start_ticks, finished_utc):
    require(post["pid"] == pid and post["start_ticks"] == start_ticks
            and post["same_generation_running"] is False,
            "Actual terminal-inactivity evidence required")
    require(_clock(post["observed_utc"]) >= _clock(finished_utc),
            "Terminal observation predates actual exit")
    if "raw_stat" in post:
        raw = post["raw_stat"]
        require(type(raw) is str and raw.startswith(str(pid) + " ("), "Terminal raw proc pid mismatch")
        fields = raw.rsplit(")", 1)[1].split()
        require(int(fields[19]) != start_ticks or fields[0] in ("Z", "X", "x"),
                "Terminal raw proc state contradicts inactivity")
    else:
        require(post["proc_exists"] is False, "Missing terminal proc observation cannot prove inactivity")


def verify_outer_ownership(root, job, terminal, registry):
    """Require direct-Popen supervisor proof after genuine outer exit.

    These are actual monitor artifacts, not an asserted external-witness flag.
    Child/coordinator lives remain checked in their separate closed envelope.
    """
    clean_terminal(terminal, job["spec"].coordinator_command)
    evidence = terminal["supervisor_host_evidence"]
    require(set(evidence) == {"launch", "live_frame", "postterminal", "witness_errors"},
            "Complete actual outer supervisor evidence required")
    expected = {"launch": "process-launch.json", "live_frame": "supervisor-live.json",
                "postterminal": "supervisor-post.json", "witness_errors": "supervisor-witness-errors.json"}
    refs = {key: Artifact.parse(value) for key, value in evidence.items()}
    require(all(ref.path == job["folder"] + "/" + expected[key] for key, ref in refs.items()),
            "Outer generation evidence escaped the exact fresh attempt")
    launch, frame, post = [refs[key].json(root) for key in ("launch", "live_frame", "postterminal")]
    require(type(refs["witness_errors"].json(root)) is list, "Retained outer observation errors required")
    require(launch["schema_version"] == "fresh-solid-owned-launch-candidate-2"
            and launch["job_id"] == job["key"] and launch["request"] == job["request_artifact"].as_dict()
            and launch["supervisor_pid"] == terminal["supervisor_pid"]
            and launch["supervisor_command"] == list(job["spec"].supervisor_command)
            and launch["coordinator_command"] == list(job["spec"].coordinator_command)
            and launch["environment"] == dict(job["spec"].environment)
            and launch["live_generation_artifact_required"] is True
            and launch["post_wait_inactivity_artifact_required"] is True,
            "Actual outer launch/request/command/environment binding mismatch")
    require(_clock(launch["launch_started_utc"]) <= _clock(launch["recorded_utc"])
            <= _clock(frame["observed_utc_start"]), "Outer witness predates actual launch record")
    _validate_process_frame(frame, pid=terminal["supervisor_pid"], start_ticks=frame["start_ticks"],
        command=job["spec"].supervisor_command, registry=registry,
        parent_pid=launch["supervisor_parent_pid"], lifetime_start=launch["launch_started_utc"],
        lifetime_end=post["observed_utc"])
    _inactive_frame(post, pid=terminal["supervisor_pid"], start_ticks=frame["start_ticks"],
                    finished_utc=terminal["owner"]["finished_utc"])
    require(type(post["actual_Popen_returncode"]) is int
            and post["actual_Popen_returncode"] == terminal["supervisor_returncode"] == 0,
            "Outer terminal proof must retain its actual clean Popen result")
    require(terminal["supervisor_pid"] != terminal["owner"]["owned_pid"],
            "Outer supervisor and coordinator must be distinct processes")
    return {key: ref.as_dict() for key, ref in refs.items()}


def verify_completed_ownership(root, job, terminal, publication, registry):
    """After raw assessment: coordinator binds the now-closed two child lives.

    The independent assessor cannot prove its own exit before writing a report.
    Thus this is a separate post-child-exit envelope, then the room-side backend
    separately verifies the outer supervisor/coordinator are really terminal.
    A future qualified coordinator must collect actual durable host proofs; the
    fake fixtures below this interface establish no host/process qualification.
    """
    ref = Artifact.parse(publication["completed_child_ownership"])
    require(ref.path.startswith(job["folder"] + "/"), "Ownership envelope escaped attempt")
    closure = ref.json(root)
    require(closure["schema_version"] == "fresh-solid-owned-children-terminal-candidate-1"
            and closure["request_sha256"] == job["request_artifact"].sha256
            and set(closure["children"]) == {"numerical", "assessor"}, "Exact terminal children envelope required")
    python = str(confined(root, registry.payload["python_executable"]["path"]))
    numerical = Artifact.parse(registry.payload["fresh_numerical_worker_entry"])
    expected = {
        "numerical": [python, "-X", "faulthandler", "-u", str(confined(root, numerical.path)),
            "--request", str(confined(root, job["request_artifact"].path)),
            "--output", str(confined(root, job["folder"]) / "numerical"),
            "--profile", str(confined(root, registry.artifact.path))],
        "assessor": [python, "-X", "faulthandler", "-u", str(confined(root, registry.assessor.path)),
            "--request", str(confined(root, job["request_artifact"].path)),
            "--numerical-output", str(confined(root, job["folder"]) / "numerical"),
            "--worker-owner", str(confined(root, job["folder"]) / "numerical-owner/owner.json"),
            "--output", str(confined(root, job["folder"]) / "independent")],
    }
    identities = []
    for role in ("numerical", "assessor"):
        row = closure["children"][role]
        refs = [Artifact.parse(row[key]) for key in ("owner", "live_frame", "postterminal")]
        require(all(r.path.startswith(job["folder"] + "/") for r in refs), "Child proof escaped fresh attempt")
        life, frame, post = [r.json(root) for r in refs]
        clean_owned_child(life, expected[role], supervisor_pid=terminal["owner"]["owned_pid"])
        _live_frame(frame, life, expected[role], registry, terminal["owner"]["owned_pid"])
        require(post["pid"] == life["owned_pid"] and post["start_ticks"] == life["owned_start_ticks"]
                and post["same_generation_running"] is False,
                "Actual child terminal-inactivity evidence required")
        end = datetime.fromisoformat(post["observed_utc"])
        require(end.tzinfo is not None and end >= datetime.fromisoformat(life["finished_utc"]),
                "Terminal observation predates actual child exit")
        if "raw_stat" in post:
            fields = post["raw_stat"].rsplit(")", 1)[1].split()
            require(int(fields[19]) != life["owned_start_ticks"] or fields[0] in ("Z", "X", "x"),
                    "Terminal raw proc state contradicts inactivity")
        else:
            require(post["proc_exists"] is False, "Missing terminal proc observation cannot prove inactivity")
        identities.append((life["owned_pid"], life["owned_start_ticks"]))
    require(len(set(identities + [(terminal["owner"]["owned_pid"], terminal["owner"]["owned_start_ticks"])])) == 3,
            "Numerical worker, assessor and coordinator must be distinct generations")
    coordinator_ref = Artifact.parse(closure["coordinator_live_frame"])
    require(coordinator_ref.path.startswith(job["folder"] + "/"), "Coordinator proof escaped attempt")
    _live_frame(coordinator_ref.json(root), terminal["owner"], job["spec"].coordinator_command,
                registry, terminal["supervisor_pid"])
    return ref.as_dict(), closure["children"]["numerical"]


def validate_publication(root, job, terminal, registry):
    """Bounded publication check, not a duplicate raw mechanics computation.

    The fresh coordinator's separately pinned independent assessor must have
    finished outside the room/render thread. Its exact readset/owner/world/
    model/force/clock contract is a future175 qualification prerequisite.
    """
    require(terminal["request"] == job["request_artifact"].as_dict(), "Terminal request substitution")
    require(terminal["publication"] == job["folder"] + "/publication.json", "Publication escaped the fresh owned attempt")
    p = json.loads(confined(root, terminal["publication"]).read_bytes())
    require(p["schema_version"] == "fresh-solid-owned-publication-candidate-1"
            and p["job_id"] == job["key"] and p["request_sha256"] == job["request_artifact"].sha256,
            "Publication must bind this exact fresh request")
    outer_proof = verify_outer_ownership(root, job, terminal, registry)
    owned_closure, numerical_proof = verify_completed_ownership(root, job, terminal, p, registry)
    audit_ref = Artifact.parse(p["assessment"])
    require(audit_ref.path.startswith(job["folder"] + "/"), "Assessment must belong to this fresh attempt")
    a = audit_ref.json(root)
    require(a["schema_version"] == ASSESSMENT_SCHEMA and a["status"] == "passed_fresh_bounded_cpu_job",
            "Independent fresh-job assessment required")
    request = job["request"]
    for field in ("job_id", "native_session_id", "world", "epoch", "specimen_id", "nonce", "support_revision", "profile_sha256"):
        require(a[field] == request[field], "Fresh result lineage mismatch: " + field)
    require(a["request_sha256"] == job["request_artifact"].sha256
            and a["qualified_profile"] == registry.artifact.as_dict()
            and a["constructor_model_sha256"] == registry.model.sha256,
            "Fresh job must bind the exact qualified profile and constructor")
    require(a["numerical_worker_owner"] == numerical_proof["owner"]
            and a["numerical_worker_live_frame"] == numerical_proof["live_frame"],
            "Raw mechanics assessment and terminal envelope refer to different numerical workers")
    require(a["source_sha256"] == registry.payload["source_sha256"]
            and a["sdk_source_sha256"] == registry.payload["sdk_source_sha256"]
            and a["runtime_versions"] == RUNTIME and a["actual_device"] == "cpu"
            and a["CUDA_VISIBLE_DEVICES"] == "" and a["gpu_used"] is False,
            "Fresh source/runtime/device evidence changed")
    for name in ("world", "epoch", "support_revision", "model_constructions", "SDK_steps_issued", "SDK_steps_returned",
                 "original_iteration_calls", "relaxation_stage_calls"):
        integer(a[name])
    require(a["model_constructions"] == 1 and a["SDK_steps_issued"] == a["SDK_steps_returned"] == 720
            and a["original_iteration_calls"] == a["relaxation_stage_calls"] == 138240
            and a["post_construction_mass_rewrite"] is False,
            "One fresh exact bounded numerical job required")
    require(all(a[name] is True for name in ("actual_volume_lumped_model_identity_verified",
        "raw_all_step_contact_history_and_constitutive_evidence_verified",
        "public_corrected_independent_contact_force_agreement_verified",
        "actual_method_guard_and_clock_verified", "numerical_worker_generation_evidence_bound",
        "raw_readset_hashes_verified")),
        "Fresh force/model/clock/raw/ownership coverage is incomplete")
    require(a["cancel_requested"] is False and a["cached_measurement_used"] is False,
            "Cancelled/cached jobs can never become acquired results")
    require(abs(finite(a["actual_total_mass_kg"], positive=True) / .008 - 1) < 1e-5,
            "Fresh model mass differs from the qualified domain")
    finite(a["actual_job_wall_elapsed_s"], positive=True)
    for name, sha in a["input_sha256"].items():
        Artifact.parse({"path": name, "sha256": sha}).read(root)
    series_ref = Artifact.parse(a["complete_series"])
    series = series_ref.json(root)
    require(series_ref.path.startswith(job["folder"] + "/"), "A historical trace cannot replace a fresh job")
    metrics = independent_metrics(series)
    require(metrics["accepted"] is True and a["independently_rederived_metrics"] == metrics,
            "Fresh unchanged per-job force/work/energy/volume gates failed")
    require(a["complete_series"]["path"] in a["input_sha256"]
            and a["input_sha256"][series_ref.path] == series_ref.sha256,
            "Series must belong to the independent assessor readset")
    frames_ref = Artifact.parse(a["saved_frames"])
    require(frames_ref.path.startswith(job["folder"] + "/")
            and a["input_sha256"].get(frames_ref.path) == frames_ref.sha256,
            "Actual fresh saved frames must belong to the independent readset")
    frames_ref.read(root)
    public_ref = Artifact.parse(a["public_curve"])
    require(public_ref.path.startswith(job["folder"] + "/"), "Public curve must belong to this fresh job")
    curve = public_ref.json(root)
    require(set(curve) == {"schema_version", "job_id", "quantity", "rows"}
            and curve["schema_version"] == "public-solid-elastic-curve-candidate-1"
            and curve["job_id"] == job["key"] and curve["quantity"] == "stored_elastic_energy_J",
            "Public curve must be an explicit projection, not raw private state")
    require(len(curve["rows"]) == len(series), "Public curve must cover the acquired trace")
    for row, raw in zip(curve["rows"], series):
        require(set(row) == {"provider_time_s", "elastic_J", "upper_reaction_N"}
                and row == {"provider_time_s": raw["provider_time_s"], "elastic_J": raw["elastic_J"],
                            "upper_reaction_N": raw["body_wrench_N_Nm"][1][2]},
                "Public curve projection changed or leaked private fields")
    require(a["input_sha256"].get(public_ref.path) == public_ref.sha256,
            "Projected public artifact must be independently bound")
    return {"job_id": job["key"], "native_session_id": request["native_session_id"], "specimen_id": request["specimen_id"],
            "world": request["world"], "epoch": request["epoch"],
            "support_revision": request["support_revision"], "nonce": request["nonce"],
            "metrics": metrics, "frames": frames_ref.as_dict(), "public_curve": public_ref.as_dict(),
            "assessment": audit_ref.as_dict(), "request_sha256": job["request_artifact"].sha256,
            "completed_child_ownership": owned_closure, "supervisor_host_evidence": outer_proof,
            "profile_sha256": registry.profile_sha256, "fresh_acquisition_verified": True,
            "actual_job_wall_elapsed_s": a["actual_job_wall_elapsed_s"],
            "clock_domains": {"CPU_provider_path_s": .09375, "CPU_wall_elapsed_s": a["actual_job_wall_elapsed_s"],
                "room_clock_is_independent": True, "saved_frame_display_scale": 512},
            "full_native_lab_qualified": False, "GPU_qualification": False}


class FreshOwnedContactJobs:
    """Same lineage vocabulary as NativeInstrumentJobs; explicit async dispatch.

    The future NEW native core must inject this jobs facade and call dispatch
    without a solve callback. Existing synchronous NativeInstrumentJobs and its
    frozen workflows are unchanged. Reset invalidates one world immediately;
    old owned work remains tracked until it exits, with no forced termination.
    """
    def __init__(self, num_worlds, registry, backend, output, *, native_session_id=None, nonce_factory=None):
        integer(num_worlds, minimum=1)
        self.num_worlds = num_worlds
        self.registry, self.backend = registry, backend
        self.native_session_id = ("1" * 32 if registry.fixture and native_session_id is None else native_session_id)
        require(type(self.native_session_id) is str and len(self.native_session_id) == 32
                and all(v in "0123456789abcdef" for v in self.native_session_id),
                "NEW core must supply its actual admission-bound unique native session ID")
        self.root, self.output = registry.root, output
        require(registry.fixture or output.startswith("reports/"), "Production jobs stay inside reports only")
        self.folder = confined(self.root, output)
        self.folder.mkdir(parents=True, exist_ok=False)
        self.epochs, self.sequence = [0] * num_worlds, [0] * num_worlds
        self.jobs, self.results, self.batches = {}, {}, []
        self.closed_for_submissions = False
        self.verifier = None if registry.fixture else ThreadPoolExecutor(max_workers=1,
            thread_name_prefix="contact-artifact-verification")
        self.nonce_factory = nonce_factory or (lambda: uuid4().hex)

    def _world(self, world):
        integer(world)
        require(world < self.num_worlds, "Unknown world")

    def submit(self, world, parameters, step):
        self._world(world); integer(step)
        require(not self.closed_for_submissions, "Provider shutdown forbids a new owned attempt")
        self.registry.require_request(parameters)
        require(not any(j["world"] == world and j["status"] in ("queued", "running", "validating") for j in self.jobs.values()),
                "World instrument already busy")
        epoch = self.epochs[world]
        require(parameters["custody"]["native_session_id"] == self.native_session_id,
                "An observation from another native session cannot load a fresh job")
        validate_custody(parameters["custody"], self.registry, world=world, epoch=epoch,
                         specimen_id=parameters["specimen_id"])
        require(parameters["custody"]["crosshead_retracted_or_at_initial"] is True,
                "No job submission before actual crosshead approach readback")
        require(parameters["custody"]["physics_step"] == step, "Submission requires the current actual custody step")
        self.sequence[world] += 1
        key = f"world-{world}-epoch-{epoch}-job-{self.sequence[world]}"
        folder = f"{self.output}/{key}"
        confined(self.root, folder).mkdir(exist_ok=False)
        nonce = self.nonce_factory()
        require(type(nonce) is str and len(nonce) == 32 and all(c in "0123456789abcdef" for c in nonce),
                "Fresh unpredictable job nonce required")
        require(all(j["request"]["nonce"] != nonce for j in self.jobs.values()), "Job nonce reused")
        request = {"schema_version": REQUEST_SCHEMA, "job_id": key, "world": world, "epoch": epoch,
            "native_session_id": self.native_session_id,
            "specimen_id": parameters["specimen_id"], "nonce": nonce, "submitted_step": step,
            "support_revision": parameters["custody"]["support_revision"],
            "profile_sha256": self.registry.profile_sha256, "qualified_profile": self.registry.artifact.as_dict(),
            "domain": deepcopy(DOMAIN), "private_actual_custody": deepcopy(parameters["custody"]),
            "profile_readset_reverification_required_before_SDK": True,
            "max_actual_SDK_steps": 720, "max_original_iterations": 138240,
            "cooperative_wall_budget_s": 600, "timeout_sends_signals": False,
            "no_automatic_retry": True, "fixture_only": self.registry.fixture}
        request["submitted_wall_utc"] = datetime.now(timezone.utc).isoformat()
        path = confined(self.root, folder) / "request.json"
        save_new(path, request)
        import hashlib
        ref = Artifact(f"{folder}/request.json", hashlib.sha256(path.read_bytes()).hexdigest())
        self.jobs[key] = {"key": key, "world": world, "epoch": epoch, "folder": folder,
            "request": request, "request_artifact": ref, "status": "queued", "identity": None,
            "launches": 0, "error": None, "invalidated": False}
        return key

    def _spec(self, job):
        p = self.registry.payload
        python = str(confined(self.root, p["python_executable"]["path"]))
        Artifact.parse(p["python_executable"]).read(self.root)
        wrapper = Artifact.parse(p["owned_supervisor_entry"])
        wrapper.read(self.root)
        coordinator = (python, "-X", "faulthandler", "-u", str(confined(self.root, self.registry.worker.path)),
            "--request", str(confined(self.root, job["request_artifact"].path)),
            "--output", str(confined(self.root, job["folder"])),
            "--profile", str(confined(self.root, self.registry.artifact.path)),
            "--numerical-worker", str(confined(self.root, self.registry.payload["fresh_numerical_worker_entry"]["path"])),
            "--independent-assessor", str(confined(self.root, self.registry.assessor.path)))
        outer = (python, "-X", "faulthandler", "-u", str(confined(self.root, wrapper.path)),
            "--output", str(confined(self.root, job["folder"]) / "owner"), "--cwd", str(self.root), "--", *coordinator)
        env = {"CUDA_VISIBLE_DEVICES": "", "PYTHONNOUSERSITE": "1",
            "PYTHONPATH": str(self.root / "integrations/contact_cpu_bootstrap_v1"),
            "OMP_NUM_THREADS": "2", "OPENBLAS_NUM_THREADS": "2", "MKL_NUM_THREADS": "2"}
        return LaunchSpec(job["key"], job["folder"], job["request_artifact"], coordinator, outer,
                          tuple(sorted(env.items())), self.registry.fixture)

    def dispatch(self, step, solve=None):
        integer(step)
        require(solve is None, "Legacy synchronous solve callback refused; use NEW async native core")
        published = []
        for job in self.jobs.values():
            if job["status"] in ("running", "cancel_requested"):
                try:
                    terminal = self.backend.poll(job["identity"])
                except (OSError, ValueError, KeyError, TypeError) as exc:
                    job.setdefault("poll_errors", []).append(repr(exc))
                    job["invalidated"] = True
                    job["status"] = "cancel_requested"
                    try:
                        self.backend.invalidate(job["identity"], "owner_poll_observation_failed")
                    except OSError as record_error:
                        job.setdefault("poll_errors", []).append(repr(record_error))
                    continue
                if terminal is None:
                    continue
                try:
                    clean_terminal(terminal, job["spec"].coordinator_command)
                    require(not job["invalidated"] and job["epoch"] == self.epochs[job["world"]],
                            "Cancelled/stale work is retained but never published")
                    if self.registry.fixture:
                        # Explicit pure test scope; a fixture launches no thread
                        # or process and never validates actual scientific data.
                        future = Future()
                        try:
                            future.set_result(validate_publication(self.root, job, terminal, self.registry))
                        except Exception as exc:
                            future.set_exception(exc)
                    else:
                        # File hashing/metadata verification, NOT physics, runs
                        # outside the native control/render callback as well.
                        future = self.verifier.submit(validate_publication, self.root,
                            deepcopy(job), deepcopy(terminal), self.registry)
                    job.update(status="validating", verification=future)
                except (OSError, ValueError, KeyError, TypeError) as exc:
                    job.update(status="invalid" if job["invalidated"] else "failed", error=repr(exc))
            if job["status"] == "validating" and job["verification"].done():
                try:
                    value = job["verification"].result()
                    require(not job["invalidated"] and job["epoch"] == self.epochs[job["world"]],
                            "Reset/cancel during verification invalidates late publication")
                    self.results[job["key"]] = deepcopy(value)
                    job["status"] = "validated"
                    published.append(job["key"])
                    self.batches.append({"step": step, "job_ids": [job["key"]], "size": 1,
                                         "mode": "fresh_owned_CPU_async", "room_qualified": False})
                except Exception as exc:
                    job.update(status="invalid" if job["invalidated"] else "failed", error=repr(exc))
        # Bounded one CPU coordinator at a time. An invalidated old worker still
        # occupies the slot until actually terminal; reset never abandons it.
        if not any(j["status"] in ("running", "cancel_requested") for j in self.jobs.values()):
            queued = next((j for j in self.jobs.values() if j["status"] == "queued"), None)
            if queued is not None:
                try:
                    self.registry.verify_unchanged()
                    queued["spec"] = self._spec(queued)
                    queued["launches"] += 1
                    require(queued["launches"] == 1, "No retry")
                    queued["identity"] = self.backend.spawn(queued["spec"])
                    queued["status"] = "running"
                except (OSError, ValueError, KeyError, TypeError) as exc:
                    queued.update(status="failed", error=repr(exc))
        return published

    def result(self, world, key):
        self._world(world)
        job_lineage(key, world, self.epochs[world])
        return deepcopy(self.results.get(key))

    def invalidate(self, world, key, reason):
        self._world(world)
        job_lineage(key, world, self.epochs[world])
        job = self.jobs[key]
        self.results.pop(key, None)
        job["invalidated"] = True
        if job["status"] == "running":
            job["status"] = "cancel_requested"
            try:
                self.backend.invalidate(job["identity"], reason)
            except OSError as exc:
                job["cancellation_record_error"] = repr(exc)
        elif job["status"] in ("queued", "validated"):
            job["status"] = "invalid"
        # A validating job remains tracked until its file-only future returns;
        # reset never publishes it or abandons an in-progress verification.
        job["error"] = reason

    def reset(self, world):
        self._world(world)
        for key, job in self.jobs.items():
            if job["world"] == world and job["epoch"] == self.epochs[world]:
                self.invalidate(world, key, "world_reset")
        self.epochs[world] += 1
        self.sequence[world] = 0

    def state(self, world, key):
        self._world(world)
        job_lineage(key, world, self.epochs[world])
        return self.jobs[key]["status"]

    def request_shutdown(self, reason="operator_shutdown"):
        self.closed_for_submissions = True
        for key, job in self.jobs.items():
            if job["epoch"] == self.epochs[job["world"]]:
                self.invalidate(job["world"], key, reason)

    @property
    def active_owned_work(self):
        return [j["key"] for j in self.jobs.values() if j["status"] in ("running", "cancel_requested", "validating")]

    def close_after_drain(self):
        require(self.closed_for_submissions and not self.active_owned_work, "Ownership must drain before closing provider")
        if self.verifier is not None:
            self.verifier.shutdown(wait=False, cancel_futures=False)

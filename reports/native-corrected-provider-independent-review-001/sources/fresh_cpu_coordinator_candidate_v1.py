"""REPORTS-ONLY future175 coordinator for one fresh numerical worker + assessor.

No SDK import. Reuses the standard owned-command supervisor. Actual execution
is forbidden until promotion/review, source175 and separate parent approval.
Nothing in this candidate has started these processes or a numerical solve.
"""
import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import sys
import threading

from cpu_contact_contract_candidate_v1 import Artifact, ProfileRegistry, require
from owned_cpu_contact_jobs_candidate_v1 import clean_terminal, save_new


def now():
    return datetime.now(timezone.utc).isoformat()


def reference(root, path):
    return Artifact(str(Path(path).resolve().relative_to(root)), hashlib.sha256(Path(path).read_bytes()).hexdigest())


def capture_live(root, owner):
    """Actual bounded host/proc snapshot, never a synthesized generation flag."""
    pid, ticks = owner["owned_pid"], owner["owned_start_ticks"]
    proc = Path("/proc") / str(pid)
    start = now()
    before = (proc / "stat").read_text()
    fields = before.rsplit(")", 1)[1].split()
    command = [v.decode() for v in (proc / "cmdline").read_bytes().split(b"\0") if v]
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
    require(int(fields[19]) == int(tail[19]) == ticks
            and fields[0] not in ("Z", "X", "x") and tail[0] not in ("Z", "X", "x")
            and int(fields[1]) == int(tail[1]) == owner["coordinator_pid"]
            and command == owner["command"] and cwd == str(root) and maps,
            "Actual host generation/parent/argv/cwd snapshot mismatch")
    return {"pid": pid, "start_ticks": ticks, "stat_before": before, "stat_after": after,
            "argv": command, "cwd": cwd, "environment": environment,
            "executable": str(executable), "executable_sha256": hashlib.sha256(executable.read_bytes()).hexdigest(),
            "maps": maps, "observed_utc_start": start, "observed_utc_end": now()}


def terminal_observation(owner):
    result = {"pid": owner["owned_pid"], "start_ticks": owner["owned_start_ticks"], "observed_utc": now()}
    try:
        raw = Path(f"/proc/{owner['owned_pid']}/stat").read_text()
        fields = raw.rsplit(")", 1)[1].split()
        result.update(raw_stat=raw, same_generation_running=int(fields[19]) == owner["owned_start_ticks"]
                      and fields[0] not in ("Z", "X", "x"))
    except (FileNotFoundError, ProcessLookupError):
        result.update(proc_exists=False, same_generation_running=False)
    require(result["same_generation_running"] is False, "Owned child still active after wait")
    return result


def run_owned_with_witness(root, job, role, command, run_owned):
    """No timeout/signals/retry here. Shared supervisor cleanup rules still apply.

    Numerical worker drains its immutable bounded cycle on cancellation; a
    cancelled or interrupted run never advances to scientific publication.
    """
    owner_folder = job / (role + "-owner")
    live = job / (role + "-live.json")
    errors = []
    stop = threading.Event()
    def monitor():
        while not stop.is_set() and not live.exists():
            try:
                owner = json.loads((owner_folder / "owner.json").read_bytes())
                if owner.get("status") == "running":
                    save_new(live, capture_live(root, owner))
            except (OSError, ValueError, KeyError, TypeError) as exc:
                errors.append({"observed_utc": now(), "error": repr(exc)})
            stop.wait(.01)
    witness = threading.Thread(target=monitor, name="owned-CPU-host-witness", daemon=False)
    witness.start()
    try:
        owner = run_owned(command, owner_folder, cwd=root)
    finally:
        stop.set()
        witness.join()
        save_new(job / (role + "-witness-errors.json"), errors)
    clean_terminal({"supervisor_returncode": 0, "supervisor_pid": os.getpid(), "owner": owner}, command)
    require(live.exists(), "A missing short-lived generation proof is preserved, never fabricated/retried")
    post = job / (role + "-post.json")
    save_new(post, terminal_observation(owner))
    return {"owner": reference(root, owner_folder / "owner.json").as_dict(),
            "live_frame": reference(root, live).as_dict(), "postterminal": reference(root, post).as_dict()}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("request", "output", "profile", "numerical-worker", "independent-assessor"):
        parser.add_argument("--" + name, type=Path, required=True)
    args = parser.parse_args()
    root = Path.cwd().resolve()
    registry = ProfileRegistry(root, reference(root, args.profile))
    require(not registry.fixture, "No actual coordinator from a fixture")
    job = args.output.resolve()
    request_ref = reference(root, args.request)
    request = request_ref.json(root)
    require(job.is_relative_to(root / "reports") and args.request.resolve() == job / "request.json"
            and request["qualified_profile"] == registry.artifact.as_dict()
            and request["fixture_only"] is False, "One fresh exact owned request required")
    require(args.numerical_worker.resolve() == root / registry.payload["fresh_numerical_worker_entry"]["path"]
            and args.independent_assessor.resolve() == root / registry.assessor.path,
            "Pinned numerical and independent executable entries required")
    # Delayed app import only after future175+V5+request activation guards.
    sys.path.insert(0, str(root))
    from labenv.owned_command import run_owned, watch_parent
    watch_parent()
    current = json.loads((job / "owner/owner.json").read_bytes())
    require(current["owned_pid"] == os.getpid(), "Coordinator must be owned by exact outer supervisor")
    save_new(job / "coordinator-live.json", capture_live(root, current))
    save_new(job / "coordinator-start.json", {"request": request_ref.as_dict(), "started_utc": now(),
        "provider_software_gate": 175, "physical_job_qualified": False, "full_native_lab_qualified": False})
    children = {}
    python = str(root / registry.payload["python_executable"]["path"])
    try:
        registry.verify_unchanged()
        require(not (job / "cancel-request.json").exists(), "Cancelled before model construction")
        numerical = [python, "-X", "faulthandler", "-u", str(args.numerical_worker.resolve()),
            "--request", str(args.request.resolve()), "--output", str(job / "numerical"),
            "--profile", str(args.profile.resolve())]
        children["numerical"] = run_owned_with_witness(root, job, "numerical", numerical, run_owned)
        require(not (job / "cancel-request.json").exists(), "Cancelled bounded work drained; no assay publication")
        registry.verify_unchanged()
        assessor = [python, "-X", "faulthandler", "-u", str(args.independent_assessor.resolve()),
            "--request", str(args.request.resolve()), "--numerical-output", str(job / "numerical"),
            "--worker-owner", str(job / "numerical-owner/owner.json"), "--output", str(job / "independent")]
        children["assessor"] = run_owned_with_witness(root, job, "assessor", assessor, run_owned)
        require(not (job / "cancel-request.json").exists(), "Cancellation during raw assessment invalidates result")
        registry.verify_unchanged()
        closure = job / "completed-child-ownership.json"
        save_new(closure, {"schema_version": "fresh-solid-owned-children-terminal-candidate-1",
            "request_sha256": request_ref.sha256, "children": children,
            "coordinator_live_frame": reference(root, job / "coordinator-live.json").as_dict()})
        # No self-terminal claim: only the outside backend can observe this
        # coordinator/supervisor exiting cleanly and then release publication.
        save_new(job / "publication.json", {"schema_version": "fresh-solid-owned-publication-candidate-1",
            "job_id": request["job_id"], "request_sha256": request_ref.sha256,
            "assessment": reference(root, job / "independent/assessment.json").as_dict(),
            "completed_child_ownership": reference(root, closure).as_dict()})
        return 0
    except Exception as exc:
        save_new(job / "coordinator-refusal.json", {"error": repr(exc), "finished_utc": now(),
            "children": children, "published": False, "automatic_retry": False, "signals_sent_by_coordinator": False})
        raise


if __name__ == "__main__":
    raise SystemExit(main())

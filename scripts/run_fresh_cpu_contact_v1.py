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


# Explicit project root for direct owned entrypoints.
import sys as _project_sys
from pathlib import Path as _ProjectPath
_project_sys.path.insert(0, str(_ProjectPath(__file__).resolve().parents[1]))

from labenv.cpu_contact_contract_v1 import Artifact, ProfileRegistry, require
from labenv.owned_cpu_contact_jobs_v1 import clean_owned_child, save_new, capture_process_generation, observe_inactive_generation


def now():
    return datetime.now(timezone.utc).isoformat()


def reference(root, path):
    return Artifact(str(Path(path).resolve().relative_to(root)), hashlib.sha256(Path(path).read_bytes()).hexdigest())


def capture_live(root, owner):
    return capture_process_generation(root, owner["owned_pid"], owner["command"],
                                      owner["coordinator_pid"], start_ticks=owner["owned_start_ticks"])


def terminal_observation(owner):
    return observe_inactive_generation(owner["owned_pid"], owner["owned_start_ticks"])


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
    clean_owned_child(owner, command, supervisor_pid=os.getpid())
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

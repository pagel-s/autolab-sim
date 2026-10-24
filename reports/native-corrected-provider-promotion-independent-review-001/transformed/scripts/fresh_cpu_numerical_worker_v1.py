"""REPORTS-ONLY future175 worker: one unchanged V3 numerical case, never145 replay.

Do not execute before root review, actualV5, source175 and separate launch go.
There are no Newton/Warp imports until the guarded engine call. This file is a
proposed runnable spine; it has NOT executed an SDK model or numerical step.
"""
import argparse
import hashlib
import json
from pathlib import Path
import sys
import time


# Explicit project root for direct owned entrypoints.
import sys as _project_sys
from pathlib import Path as _ProjectPath
_project_sys.path.insert(0, str(_ProjectPath(__file__).resolve().parents[1]))

from labenv.cpu_contact_contract_v1 import Artifact, DOMAIN, ProfileRegistry, confined, require, validate_custody
from labenv.owned_cpu_contact_jobs_v1 import save_new

LEGACY_ENGINE = "scripts/probe_native_contact_short_cycle_cpu_v3.py"
LEGACY_ENGINE_SHA = "5f3db677a5068bc788cf1ec8823dbaaa36edd43f49332b4908c7b5e70bfdf5c9"


def prepare_shared_context(root, registry, request_ref, shared, *, monotonic=time.monotonic):
    """New immutable context for one fresh model; no historical result copying.

    Only constructor inputs/bootstrap/approved physical declaration are reused.
    Old case summaries, solver traces and measured energies are never accepted
    as this job's result. The namespace and gate are new, not an edited172
    producer admission. ImmutableV3case consumes the five named physics inputs.
    """
    root, shared = Path(root).resolve(), Path(shared).resolve()
    require(shared.is_relative_to(root), "Fresh context must stay inside report boundary")
    shared.mkdir(parents=True, exist_ok=False)
    request = request_ref.json(root)
    require(request["domain"] == DOMAIN and request["qualified_profile"] == registry.artifact.as_dict(),
            "Exact request and qualified profile required")
    template_ref = Artifact.parse(registry.payload["construction_context_template"])
    template = template_ref.json(root)
    fields = ("declaration", "construction_job", "construction_geometry_input",
              "construction_readback_binding", "native_bootstrap_source_binding")
    context = {name: template[name] for name in fields}
    j = context["construction_job"]
    require(j["dimensions_m"] == DOMAIN["dimensions_m"] and j["mass_kg"] == .008
            and j["young_pa"] == 50000. and j["poisson"] == .3 and j["cells"] == 5,
            "Historical constructor is not the exact qualified solid")
    inputs = dict(template["input_sha256"])
    inputs.update({request_ref.path: request_ref.sha256, registry.artifact.path: registry.artifact.sha256,
                   template_ref.path: template_ref.sha256})
    inputs.update(registry.payload["source_sha256"])
    for name, sha in inputs.items():
        ref = Artifact.parse({"path": name, "sha256": sha})
        data = ref.read(root)
        target = confined(shared / "frozen", name)
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open("xb") as stream:
            stream.write(data)
    context.update(schema_version="fresh-solid-case-context-candidate-1",
        input_sha256=inputs, matrix_started_monotonic_s=monotonic(),
        new_provider_software_gate=175, historical_numerical_engine_gate=172,
        native_request=request_ref.as_dict(), native_job_id=request["job_id"],
        native_world=request["world"], native_epoch=request["epoch"], native_nonce=request["nonce"],
        native_specimen_id=request["specimen_id"],
        internal_constructor_identity_scope="fixed calibrated solid fixture; native specimen lineage is this fresh outer request",
        cached_measurement_used=False, numerical_profile_qualified=False, room_qualified=False)
    save_new(shared / "admission.json", context)
    return context


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("request", "output", "profile"):
        parser.add_argument("--" + name, type=Path, required=True)
    args = parser.parse_args()
    root = Path.cwd().resolve()
    profile_ref = Artifact(str(args.profile.resolve().relative_to(root)),
        hashlib.sha256(args.profile.read_bytes()).hexdigest())
    registry = ProfileRegistry(root, profile_ref)
    require(not registry.fixture, "No real numerical execution from a fixture")
    request_ref = Artifact(str(args.request.resolve().relative_to(root)),
        hashlib.sha256(args.request.read_bytes()).hexdigest())
    request = request_ref.json(root)
    validate_custody(request["private_actual_custody"], registry, world=request["world"], epoch=request["epoch"],
                     specimen_id=request["specimen_id"])
    output = args.output.resolve()
    require(output.is_relative_to(root / "reports") and not output.exists(), "One fresh numerical output only")
    job = output.parent
    if (job / "cancel-request.json").exists():
        return 2
    registry.verify_unchanged()
    require(registry.payload["source_sha256"].get(LEGACY_ENGINE) == LEGACY_ENGINE_SHA,
            "Only the unchanged qualifiedV3 one-profile engine is permitted")
    Artifact(LEGACY_ENGINE, LEGACY_ENGINE_SHA).read(root)
    shared = job / "fresh-case-context"
    prepare_shared_context(root, registry, request_ref, shared)
    # ONLY this guarded branch imports app/SDK code. It is never called by a
    # render/control callback, fixture or metadata preflight.
    sys.path.insert(0, str(root))
    from labenv.owned_command import watch_parent
    from scripts.probe_native_contact_short_cycle_cpu_v3 import case
    watch_parent()
    started = time.monotonic()
    code = case(output, 128, 192, shared)
    # The immutable case has no cancellation hook. Cancellation immediately
    # invalidates room publication; this bounded case drains naturally. Do not
    # monkeypatch/interrupt its loop or claim mid-step cancellation.
    cancelled = (job / "cancel-request.json").exists()
    engine_ref = Artifact(str((output / "qualification.json").relative_to(root)),
        hashlib.sha256((output / "qualification.json").read_bytes()).hexdigest())
    save_new(job / "numerical-execution.json", {
        "schema_version": "fresh-solid-numerical-execution-candidate-1",
        "job_id": request["job_id"], "world": request["world"], "epoch": request["epoch"],
        "nonce": request["nonce"], "request": request_ref.as_dict(), "engine_qualification": engine_ref.as_dict(),
        "engine_entry": {"path": LEGACY_ENGINE, "sha256": LEGACY_ENGINE_SHA},
        "actual_worker_wall_elapsed_s": time.monotonic() - started,
        "cancel_requested": cancelled, "cached_measurement_used": False,
        "cancellation_scope": "before/after unchanged bounded case; no mid-step interruption",
        "engine_returncode": code, "numerical_profile_qualified": False, "full_native_lab_qualified": False})
    return 2 if cancelled else code


if __name__ == "__main__":
    raise SystemExit(main())

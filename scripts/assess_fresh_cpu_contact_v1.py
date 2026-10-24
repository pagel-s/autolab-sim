"""REPORTS-ONLY future175 raw assessor for ONE genuinely fresh128/192 job.

Independent mechanics reuse immutable V1 analyze_steps/audit_iterations, never
producer energy/acceptance arithmetic. No Newton/Warp import or numerical solve.
This candidate has not assessed an actual new job. Test fixtures are synthetic.
"""
import argparse
import hashlib
from pathlib import Path
import sys


# Explicit project root for direct owned entrypoints.
import sys as _project_sys
from pathlib import Path as _ProjectPath
_project_sys.path.insert(0, str(_ProjectPath(__file__).resolve().parents[1]))

from labenv.cpu_contact_contract_v1 import (
    Artifact, ASSESSMENT_SCHEMA, DOMAIN, ProfileRegistry, RUNTIME,
    independent_metrics, require,
)
from labenv.owned_cpu_contact_jobs_v1 import _live_frame, clean_owned_child, save_new

INDEPENDENT_V1 = "labenv/contact_short_cycle_audit_v1.py"
INDEPENDENT_V1_SHA = "8e78ccd2bff8345876c8565865d9e55552b1935d428ad977e008f8574b381915"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("request", "numerical-output", "worker-owner", "output"):
        parser.add_argument("--" + name, type=Path, required=True)
    args = parser.parse_args()
    root = Path.cwd().resolve()
    request_ref = Artifact(str(args.request.resolve().relative_to(root)), hashlib.sha256(args.request.read_bytes()).hexdigest())
    request = request_ref.json(root)
    registry = ProfileRegistry(root, Artifact.parse(request["qualified_profile"]))
    require(not registry.fixture and request["domain"] == DOMAIN, "No actual audit from a fixture or changed domain")
    folder = args.numerical_output.resolve()
    job = folder.parent
    output = args.output.resolve()
    require(folder == job / "numerical" and job.is_relative_to(root / "reports")
            and output == job / "independent" and not output.exists(), "Fresh numerical/assessment paths required")
    require(not (job / "cancel-request.json").exists(), "Cancelled job cannot be assessed for publication")
    require(registry.payload["source_sha256"].get(INDEPENDENT_V1) == INDEPENDENT_V1_SHA,
            "Exact immutable independent force/material/clock gate required")
    Artifact(INDEPENDENT_V1, INDEPENDENT_V1_SHA).read(root)
    # NumPy is loaded only in this isolated raw-assessor process. No SDK/solver.
    sys.path.insert(0, str(root))
    import numpy as np
    from labenv.contact_short_cycle_audit_v1 import Archive, analyze_steps, audit_iterations
    from labenv.owned_command import watch_parent
    watch_parent()
    archive = Archive(root)
    metadata = archive.json(folder / "qualification.json")
    require(metadata["schema_version"] == "native-contact-short-cycle-cpu-case-3"
            and metadata["status"] == "completed_diagnostic_unqualified"
            and metadata["actual_solver_step_calls"] == metadata["solver_step_invocations_issued"] == 720
            and metadata["original_particle_iteration_calls"] == metadata["numerical_underrelaxation_stage_calls"] == 138240
            and metadata["pending_solver_step_index"] is None and metadata["source_and_input_bytes_unchanged"] is True,
            "Fresh complete bounded V3 case required")
    require(metadata["actual_Warp_device"] == "cpu" and metadata["visible_CUDA_devices"] == []
            and metadata["gpu_used"] is False and metadata["runtime"]["versions"] == RUNTIME,
            "Actual numerical CPU/runtime evidence required")
    require(metadata["actual_model_counts"] == {"particle_count": 216, "tet_count": 625, "body_count": 2,
            "spring_count": 0, "tri_count": 300, "edge_count": 450, "shape_count": 2}
            and metadata["actual_model_artifact"]["path"] == "actual-model.npz",
            "Exact actual topology and model artifact required")
    require(all(metadata[name] is False for name in ("force_acquisition_qualified", "numerical_profile_qualified",
            "full_native_lab_qualified", "GPU_qualification")), "Producer must not self-qualify")
    source_bindings = {**registry.payload["source_sha256"], **registry.payload["sdk_source_sha256"]}
    require(all(source_bindings.get(name) == sha for name, sha in metadata["source_sha256"].items()),
            "Actual numerical imported source closure is not fully admitted by175/profile")
    archive.copies(metadata["source_sha256"], folder / "sources")
    shared = job / "fresh-case-context"
    context = archive.json(shared / "admission.json")
    require(context["native_request"] == request_ref.as_dict() and context["native_nonce"] == request["nonce"]
            and context["native_world"] == request["world"] and context["native_epoch"] == request["epoch"]
            and context["new_provider_software_gate"] == 175 and context["cached_measurement_used"] is False
            and context["input_sha256"] == metadata["input_sha256"], "Fresh outer context/request mismatch")
    archive.copies(context["input_sha256"], shared / "frozen")
    for path, sha in metadata["runtime"]["runtime_file_sha256"].items():
        relative = str(Path(path).resolve().relative_to(root))
        require(registry.payload["runtime_file_sha256"].get(relative) == sha,
                "Unadmitted actual numerical binary/runtime file")
        archive.pin(relative, sha)
    owner_ref = Artifact(str(args.worker_owner.resolve().relative_to(root)), hashlib.sha256(args.worker_owner.read_bytes()).hexdigest())
    life = owner_ref.json(root)
    live_ref = Artifact(str((job / "numerical-live.json").relative_to(root)), hashlib.sha256((job / "numerical-live.json").read_bytes()).hexdigest())
    python = str(root / registry.payload["python_executable"]["path"])
    expected = [python, "-X", "faulthandler", "-u", str(root / registry.payload["fresh_numerical_worker_entry"]["path"]),
                "--request", str(args.request.resolve()), "--output", str(folder),
                "--profile", str(root / registry.artifact.path)]
    clean_owned_child(life, expected, supervisor_pid=life["coordinator_pid"])
    _live_frame(live_ref.json(root), life, expected, registry, life["coordinator_pid"])
    archive.pin(owner_ref.path, owner_ref.sha256); archive.pin(live_ref.path, live_ref.sha256)
    model = archive.npz(folder / "actual-model.npz", metadata["actual_model_artifact"]["sha256"])
    reference = archive.npz(registry.model.path, registry.model.sha256)
    require(set(model) == set(reference) and all(model[name].dtype == reference[name].dtype
            and np.array_equal(model[name], reference[name]) for name in model),
            "Fresh model differs from the independently qualified144 geometry/mass/material")
    journal = archive.journal(folder / "steps.jsonl", metadata["step_journal_artifact"]["sha256"])
    # Independent V1 reconstruction opens every actual substep, contact/history,
    # stable-NH state and all original/relaxed retained iteration pairs.
    computed = analyze_steps(model, (archive.npz(folder / row["path"], row["sha256"]) for row in journal), journal, 128, 192)
    audit_iterations(archive, folder, metadata, model, 128, 192, computed["last_iteration_state_sha256"])
    output.mkdir(exist_ok=False)
    # Preserve independent diagnostic metrics even if the unchanged acceptance
    # gate rejects the new job; no failed assessment becomes a publication.
    save_new(output / "raw-analysis.json", {"metrics": computed["metrics"],
        "whole_cycle_ledger": computed["whole_cycle_ledger"],
        "qualification": False, "scope": "Per-job raw numerical diagnosis only until all gates/ownership close"})
    require(computed["metrics"]["accepted"] is True, "Unchanged independent per-job numerical/force gates failed")
    series, frames = [], []
    s = computed["series"]
    for k, row in enumerate(journal):
        series.append({"step": k, "provider_time_s": (k + 1) / 7680., "elastic_J": s["elastic_J"][k],
            "external_work_J": s["external_work_J"][k], "minimum_J": s["min_J"][k],
            "body_wrench_N_Nm": s["wrench"][k]})
        raw = archive.npz(folder / row["path"], row["sha256"])
        frames.append({"index": k, "provider_acquisition_time_s": (k + 1) / 7680., "provider_drive_time_s": k / 7680.,
            "node_positions_m": raw["output_q_m"].tolist(), "upper_platen_center_m": raw["output_body_q"][1, :3].tolist()})
    values = {"series.json": series, "frames.json": frames, "public-curve.json": {
        "schema_version": "public-solid-elastic-curve-candidate-1", "job_id": request["job_id"],
        "quantity": "stored_elastic_energy_J", "rows": [{"provider_time_s": v["provider_time_s"],
            "elastic_J": v["elastic_J"], "upper_reaction_N": v["body_wrench_N_Nm"][1][2]} for v in series]}}
    refs = {}
    for name, value in values.items():
        save_new(output / name, value)
        refs[name] = Artifact(str((output / name).relative_to(root)), hashlib.sha256((output / name).read_bytes()).hexdigest())
        archive.pin(refs[name].path, refs[name].sha256)
    registry.verify_unchanged()
    for name, sha in list(archive.inputs.items()): archive.pin(name, sha)
    require(not (job / "cancel-request.json").exists(), "Cancellation during audit invalidates publication")
    metrics = independent_metrics(series)
    require(metrics["accepted"] is True, "Publication guard and raw independent metrics disagree")
    result = {"schema_version": ASSESSMENT_SCHEMA, "status": "passed_fresh_bounded_cpu_job",
        **{name: request[name] for name in ("job_id", "native_session_id", "world", "epoch", "specimen_id", "nonce", "support_revision", "profile_sha256")},
        "request_sha256": request_ref.sha256, "qualified_profile": registry.artifact.as_dict(),
        "constructor_model_sha256": registry.model.sha256, "source_sha256": registry.payload["source_sha256"],
        "sdk_source_sha256": registry.payload["sdk_source_sha256"], "runtime_versions": RUNTIME,
        "actual_device": "cpu", "CUDA_VISIBLE_DEVICES": "", "gpu_used": False, "model_constructions": 1,
        "SDK_steps_issued": 720, "SDK_steps_returned": 720, "original_iteration_calls": 138240,
        "relaxation_stage_calls": 138240, "post_construction_mass_rewrite": False,
        "actual_total_mass_kg": float(model["particle_mass"].sum()),
        "actual_job_wall_elapsed_s": metadata["wall_seconds"], "cancel_requested": False, "cached_measurement_used": False,
        **{name: True for name in ("actual_volume_lumped_model_identity_verified",
            "raw_all_step_contact_history_and_constitutive_evidence_verified",
            "public_corrected_independent_contact_force_agreement_verified", "actual_method_guard_and_clock_verified",
            "numerical_worker_generation_evidence_bound", "raw_readset_hashes_verified")},
        "numerical_worker_owner": owner_ref.as_dict(), "numerical_worker_live_frame": live_ref.as_dict(),
        "complete_series": refs["series.json"].as_dict(), "saved_frames": refs["frames.json"].as_dict(),
        "public_curve": refs["public-curve.json"].as_dict(), "independently_rederived_metrics": metrics,
        "input_sha256": archive.inputs, "full_native_lab_qualified": False, "GPU_qualification": False,
        "empirical_material_qualified": False, "assessor_own_terminal_exit_not_self_claimed": True}
    save_new(output / "assessment.json", result)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

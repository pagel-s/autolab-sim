"""Read-only independent consistency review; does not execute the project suite."""
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent
input_hashes = {}
checks = []


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def retain(path):
    path = ROOT / path
    input_hashes[str(path.relative_to(ROOT))] = digest(path)
    return path


def load(path):
    return json.loads(retain(path).read_text())


def check(name, passed):
    checks.append({"name": name, "passed": bool(passed)})


assessment = load("reports/python-runtime-full-assessment-001/assessment.json")
qualification = load("reports/software-qualification-164/qualification.json")
snapshot = load("reports/software-qualification-164/source-snapshot.json")
worker = load("reports/software-qualification-164/worker-result.json")
owner = load("reports/software-qualification-164/worker/owner.json")
prior_snapshot = load("reports/software-qualification-163/source-snapshot.json")
recorded_review = load("reports/python-runtime-full-assessment-001/review.json")
build = load("reports/python-stability-build-003/build.json")
build1 = load("reports/python-stability-build-001/build.json")
build2 = load("reports/python-stability-build-002/build.json")
for path in (
    "docs/python-runtime-validation-2026-10-24.md",
    "scripts/qualify_software.py",
    "labenv/owned_command.py",
    "reports/python-runtime-full-assessment-001/run.py",
    "reports/python-runtime-full-assessment-001/review.py",
    "reports/python-runtime-full-assessment-001/metadata-stdout.txt",
    "reports/python-runtime-full-assessment-001/metadata-stderr.txt",
    "reports/python-stability-build-003/continue_build.py",
    "reports/software-qualification-164/unittest.log",
):
    retain(path)

check("frozen_source_membership_844", len(snapshot) == 844)
check("failed163_and_passed164_manifests_identical", snapshot == prior_snapshot)
check("qualification_manifest_equals_original_snapshot", qualification["source_sha256"] == snapshot)
check("worker_result_equals_corresponding_qualification_fields", all(qualification[key] == value for key, value in worker.items()))
check("original_owner_equals_qualification_supervision", qualification["supervision"] == owner)
check("recorded_full_suite_1191_zero_failures_errors_skips", qualification["status"] == "passed" and qualification["test_count"] == 1191 and all(qualification[key] == 0 for key in ("failures", "errors", "skipped")) and qualification["sources_unchanged_during_run"] is True)
check("assessment_copies_original_result_exactly", assessment["software_result"] == {key: value for key, value in qualification.items() if key not in ("source_sha256", "supervision")} and assessment["isolated_runtime_suite_passed"] is True)
check("prior_review_input_hashes_still_match", all(digest(ROOT / path) == expected for path, expected in recorded_review["input_sha256"].items()))
check("prior_review_858_recorded_checks_passed", len(recorded_review["checks"]) == recorded_review["check_count"] == 858 and all(row["passed"] is True for row in recorded_review["checks"]))
check("all_844_admitted_source_bytes_unchanged", all(digest(ROOT / path) == expected for path, expected in snapshot.items()))
runtime = Path(assessment["command"][0])
input_hashes[str(runtime.relative_to(ROOT))] = digest(runtime)
check("interpreter_bytes_match_assessment_and_build", digest(runtime) == assessment["runtime_sha256"] == build["built_interpreter_sha256"])
bootstrap = retain(assessment["bootstrap_path"])
retained_bootstrap = retain("reports/python-runtime-full-assessment-001/bootstrap/sitecustomize.py")
check("active_and_retained_bootstrap_bytes_match", digest(bootstrap) == assessment["bootstrap_sha256"] == digest(retained_bootstrap))
expected_command = [str(runtime), "-X", "faulthandler", str(ROOT / "scripts/qualify_software.py"), "--output", str(ROOT / "reports/software-qualification-164")]
check("exact_supervisor_command", assessment["command"] == expected_command)
check("exact_worker_command_and_parent", owner["command"] == expected_command[:4] + ["--worker"] + expected_command[4:] and owner["coordinator_pid"] == assessment["pid"])
check("clean_terminal_ownership", assessment["status"] == owner["status"] == "exited" and type(assessment["returncode"]) is type(owner["returncode"]) is int and assessment["returncode"] == owner["returncode"] == 0 and assessment["stopped"] is owner["stopped"] is True and assessment["termination_signal"] is owner["termination_signal"] is None and owner.get("interruption_signal") is None and not owner.get("forced_kill"))
for role, command, pid, parent, ticks in (
    ("supervisor", assessment["command"], assessment["pid"], 2917365, 22573847),
    ("worker", owner["command"], owner["owned_pid"], assessment["pid"], owner["owned_start_ticks"]),
):
    row = assessment[role + "_preterminal"]
    before = row["stat_before"].rsplit(")", 1)[1].split()
    after = row["stat_after"].rsplit(")", 1)[1].split()
    check(role + "_saved_preterminal_pid_generation_argv_parent_cwd", row["pid"] == pid and row["same_generation"] is True and row["argv"] == command and row["cwd"] == str(ROOT) and row["start_ticks"] == ticks == int(before[19]) == int(after[19]) and row["ppid"] == parent == int(before[1]) == int(after[1]) and before[0] not in ("Z", "X", "x") and after[0] not in ("Z", "X", "x"))
check("worker_lifetime_nested_in_assessment", assessment["started_unix"] <= datetime.fromisoformat(owner["started_utc"]).timestamp() <= datetime.fromisoformat(owner["finished_utc"]).timestamp() <= assessment["finished_unix"])
check("explicit_cpu_package_environment", assessment["environment"] == {"PYTHONPATH": str(ROOT / ".cache/python-stability-001/bootstrap") + ":" + str(ROOT / "vendor/IsaacLab/.venv/lib/python3.12/site-packages"), "CUDA_VISIBLE_DEVICES": "", "OMP_NUM_THREADS": "2", "OPENBLAS_NUM_THREADS": "2"})
check("build_chain_retains_failures", build1["status"] == build2["status"] == "failed" and build["previous_attempt"] == "reports/python-stability-build-002/build.json" and build["build_succeeded"] is True)
check("retained_signed_archive_provenance_consistent", build2["official_sha256_verified"] is True and build2["gpg_signature_verified"] is True and build2["source_tarball_sha256"] == build["source_tarball_sha256"] == "5c8462af5790baf43a321a1559dbe0db06d1be4300fb85fb53c40060668e548a" and build2["signing_primary_fingerprint"] == build["verified_gpg_primary_fingerprint"] == "7169605F62C751356D054A26A821E680E5FA6305")
check("scope_excludes_causal_repair", all(assessment[key] is False for key in ("root_cause_identified", "repair_established", "installed_runtime_modified", "queued_jobs_modified")) and recorded_review["original_runtime_repaired"] is False and recorded_review["scientific_qualification"] is False and recorded_review["physical_qualification"] is False)
log = (ROOT / "reports/software-qualification-164/unittest.log").read_text()
check("retained_unittest_log_concludes_1191_OK", "Ran 1191 tests in 153.815s\n\nOK\n" in log)

paths = [*ROOT.glob("labenv/*.py"), *ROOT.glob("scripts/*.py"), *ROOT.glob("tests/test_*.py"), *ROOT.glob("integrations/arena/*.py"), *ROOT.glob("viewer/*")]
current_membership = {str(path.relative_to(ROOT)) for path in paths if path.is_file()}
result = {
    "schema_version": "python-runtime-independent-record-review-1",
    "reviewed_utc": datetime.now(timezone.utc).isoformat(),
    "status": "passed" if all(row["passed"] for row in checks) else "failed",
    "check_count": len(checks),
    "checks": checks,
    "input_sha256": input_hashes,
    "review_command": [str(Path(sys.executable).resolve()), "-S", str(Path(__file__).resolve())],
    "review_runtime_sha256": digest(Path(sys.executable).resolve()),
    "frozen_source_count": len(snapshot),
    "observed_current_source_membership_count": len(current_membership),
    "new_paths_outside_software164": sorted(current_membership - set(snapshot)),
    "missing_original_paths": sorted(set(snapshot) - current_membership),
    "blockers_in_recorded_software164_claim": [],
    "conclusion": "The retained records support software164 passing 1191 tests for the declared isolated local interpreter/bootstrap/package path and frozen 844-source manifest.",
    "limitations": [
        "This review reads retained artifacts and source bytes; it does not repeat tests or execute model, GPU, or queued work.",
        "New source membership is outside software164 and requires fresh checks.",
        "Existing installed package-directory hooks remain part of the declared local environment; this is not a second-machine or clean-environment reproduction.",
        "The interpreter build changed several variables; neither a crash cause nor repair of the original installed interpreter is established.",
        "One full-suite pass does not establish indefinite runtime stability or scientific or physical qualification.",
    ],
    "original_runtime_repaired": False,
    "scientific_qualification": False,
    "physical_qualification": False,
}
with (OUT / "review.json").open("x") as stream:
    stream.write(json.dumps(result, indent=2) + "\n")
print(json.dumps({key: result[key] for key in ("status", "check_count", "frozen_source_count", "observed_current_source_membership_count", "blockers_in_recorded_software164_claim")}))

"""Dry-plan, preflight, audit, or explicitly authorized supervised calibration only."""
import argparse
from collections import Counter
from datetime import datetime, timezone
from hashlib import sha256
import importlib.metadata
import json
import os
from pathlib import Path
import platform
import re
import sys
import time

# Run directly from a checkout without installation; source-integrity checks
# subsequently verify all imported puf_snn modules belong to this checkout.
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


def audit_require(condition, message):
    if not condition:
        raise ValueError(message)


def audit_path(path):
    """Resolve explicit retrospective locations without accepting aliases/links."""
    path = Path(path).absolute()
    for item in (path, *path.parents):
        audit_require(not item.is_symlink() and not item.is_junction(), "linked audit path")
        audit_require(item.name.rstrip(" .") == item.name and ":" not in item.name
                      and item.name not in (".", ".."), "aliased audit path")
    return path.resolve()


def audit_json(path):
    def unique(pairs):
        result = {}
        for key, value in pairs:
            audit_require(key not in result, "duplicate JSON member")
            result[key] = value
        return result
    return json.loads(Path(path).read_bytes(), object_pairs_hook=unique)


def audit_digest(value):
    return sha256(json.dumps(value, sort_keys=True, separators=(",", ":"),
                             allow_nan=False).encode("ascii")).hexdigest()


def audit_inventory(root):
    result = {}
    for path in audit_path(root).rglob("*"):
        audit_path(path)
        if path.is_file():
            audit_require(path.stat().st_nlink == 1, "linked audit file")
            result[path.relative_to(root).as_posix()] = sha256(path.read_bytes()).hexdigest()
    return result


def historical_tree(bundle, manifest_sha256, marker_sha256):
    """Authenticate bytes against external anchors BEFORE importing frozen code."""
    bundle = audit_path(bundle)
    before = audit_inventory(bundle)
    for name, expected in (("manifest.json", manifest_sha256),
                           ("CALIBRATION_VALIDATED.json", marker_sha256)):
        audit_require(re.fullmatch(r"[0-9a-f]{64}", expected or "") is not None
                      and before.get(name) == expected, "historical anchor mismatch: "+name)
    manifest = audit_json(bundle/"manifest.json")
    source = audit_json(bundle/"source-manifest.json")
    audit_require(len(manifest) == 126 and len(source["files"]) == 116,
                  "unexpected historical calibration population")
    core = {"config.json", "trial-plan.json", "metadata.json", "source-manifest.json",
            "enrollments.json", "attempts.jsonl", "summary.json", "validation.json",
            "selection.json", "authorization-consumption.json"}
    audit_require(set(manifest) == core | {"source/"+p for p in source["files"]}
                  and set(before) == set(manifest) | {"manifest.json", "CALIBRATION_VALIDATED.json"},
                  "historical manifest closure failure")
    audit_require(all(before.get(name) == digest for name, digest in manifest.items()),
                  "historical artifact hash mismatch")
    audit_require(all(before.get("source/"+name) == digest for name, digest in source["files"].items())
                  and audit_digest(source["files"]) == source["source_id"], "historical source mismatch")
    return before, source


def historical_environment(recorded, actual, allow_windows_build_change=False):
    """One explicit compatibility exception, never an execution-policy waiver."""
    differences = {k: dict(recorded=recorded.get(k), actual=actual.get(k))
                   for k in set(recorded) | set(actual) if recorded.get(k) != actual.get(k)}
    if differences:
        audit_require(allow_windows_build_change and differences == {
            "platform": dict(recorded="Windows-11-10.0.26200-SP0", actual="Windows-11-10.0.26300-SP0")},
            "unreviewed historical audit environment difference")
    return differences


def historical_locations(bundle, authorization_root, approval):
    bundle, authorization_root = audit_path(bundle), audit_path(authorization_root)
    audit_require(str(bundle) == approval["output_directory"] and bundle.name == approval["run_id"]
                  and re.fullmatch(r"week9-shared-noise-calibration-v1-[a-z0-9][a-z0-9-]{0,63}", bundle.name),
                  "historical approved output/run mismatch")
    project = bundle.parents[4]
    audit_require(bundle.parent == project/"results/week-9/will/shared-noise-calibration-v1"
                  and authorization_root == project/"results/week-9/will/shared-noise-calibration-authorizations-v2",
                  "historical authorization namespace mismatch")
    for parent in bundle.parents:
        audit_require(not any((parent/name).exists() for name in
                              ("manifest.json", "source-manifest.json", "INCOMPLETE.json")),
                      "nested historical evidence")
    return project


def audit_historical(args):
    """Retrospective orchestration; all scientific functions are unmodified snapshots.

    The legacy auditor couples source ROOT, evidence ROOT and the execution host.
    Here those historical identities are checked explicitly. No globals, identity
    functions, scientific routines, tolerances or historical records are patched.
    """
    started, tick = datetime.now(timezone.utc).isoformat(), time.monotonic()
    audit_require(args.output is not None and args.authorization_root is not None and args.receipt is not None,
                  "historical audit needs explicit evidence, authorization ledger and new receipt")
    audit_require(args.config is None and args.approval_file is None and args.acknowledgment_file is None,
                  "historical audit accepts no replacement config, approval or attestation")
    audit_require(sys.dont_write_bytecode, "historical audit requires Python -B")
    bundle, ledger = audit_path(args.output), audit_path(args.authorization_root)
    project = Path(__file__).resolve().parents[3]
    receipt_path = audit_path(args.receipt)
    cache = audit_path(os.environ.get("NUMBA_CACHE_DIR", ""))
    for path in (receipt_path, cache):
        audit_require(path.is_relative_to(project/"tmp") and not path.is_relative_to(bundle)
                      and not path.is_relative_to(ledger), "audit outputs/cache must be outside evidence under tmp")
    audit_require(not receipt_path.exists() and receipt_path.parent.is_dir(), "exclusively new audit receipt required")
    adapter_before = sha256(Path(__file__).read_bytes()).hexdigest()
    before, source = historical_tree(bundle, args.expected_manifest_sha256, args.expected_marker_sha256)
    metadata, plan = (audit_json(bundle/name) for name in ("metadata.json", "trial-plan.json"))
    approval = metadata["approval"]
    historical_project = historical_locations(bundle, ledger, approval)
    ledger_before = audit_inventory(ledger)
    audit_require(not any(n == "puf_snn" or n.startswith("puf_snn.") for n in sys.modules),
                  "historical audit requires a fresh process without live project imports")
    # Import solely from the authenticated snapshot. The frozen source_hashes()
    # additionally checks every loaded package origin and the full source set.
    sys.path.insert(0, str(bundle/"source/src/python"))
    from puf_snn.experiments import shared_noise_calibration_evidence_v1 as evidence
    from puf_snn.experiments import shared_noise_calibration_authorization_v2 as auth
    from puf_snn.experiments import shared_noise_calibration_resources_v1 as resources
    study, provenance = evidence.study, evidence.provenance
    require = study.require
    config = study.StudyConfig.from_dict(evidence.read_json(bundle/"config.json"))
    require(config.to_dict()["mode"] == "bounded-calibration" and metadata["fixture_root"] is None,
            "retrospective scientific calibration only")
    require(evidence.source_hashes() == source["files"], "frozen imported source identity mismatch")
    actual_environment = evidence.environment()
    differences = historical_environment(metadata["environment"], actual_environment,
                                         args.allow_windows_build_26200_to_26300)
    require(metadata["bundle_version"] == provenance.BUNDLE_VERSION and metadata["experiment_id"] == study.VERSION
            and metadata["config_sha256"] == config.digest and metadata["mode"] == config.to_dict()["mode"]
            and metadata["disclosure"] == evidence.DISCLOSURE and metadata["run_id"] == bundle.name
            and metadata["source_id"] == source["source_id"], "historical metadata mismatch")
    study.validate_schema("approval", approval)
    frozen_identities = dict(config_sha256=config.digest, plan_sha256=plan["plan_sha256"],
        source_id=source["source_id"], environment_sha256=study.object_digest(metadata["environment"]),
        specification_sha256=evidence.file_digest(bundle/"source"/study.SPEC_PATH))
    require(all(approval[k] == v for k, v in frozen_identities.items())
            and metadata["plan_sha256"] == plan["plan_sha256"], "historical approval frozen-identity mismatch")
    require(approval["fixture_only"] is False and approval["authorization"] == resources.TOKEN
            and approval["resource_budgets"] == config.to_dict()["resource_budgets"]
            and approval["approved_by"].strip() and approval["approved_by"] == approval["approved_by"].strip(),
            "historical approval scope/budget/owner mismatch")
    provenance.checked_timestamp(approval["approved_at"])
    context = auth.ExecutionContext(None, bundle.parent, historical_project/"tmp/week9-shared-noise-calibration-v1",
        ledger, historical_project/"results/week-9/will/shared-noise-calibration-acknowledgments-v1")
    consumption = auth.check_consumption(config, approval, bundle, context)
    require(consumption == evidence.read_json(bundle/"authorization-consumption.json"),
            "historical bundled/live authorization mismatch")
    rows = [study.read_json_bytes(line) for line in (bundle/"attempts.jsonl").read_bytes().splitlines()]
    run_context = {k: metadata[k] for k in ("run_id", "source_id")}
    replay = evidence.reconcile(config, plan, rows, evidence.read_json(bundle/"enrollments.json"), run_context)
    summary = evidence.read_json(bundle/"summary.json")
    study.validate_schema("summary", summary)
    require(summary == evidence.summarize(config, plan, rows, run_context)
            and evidence.read_json(bundle/"validation.json") == replay, "historical summary/reconciliation mismatch")
    selection = evidence.read_json(bundle/"selection.json")
    provenance.validate_computed_selection(bundle, summary, metadata, selection)
    marker = evidence.read_json(bundle/evidence.MARKER)
    require(marker == evidence.completion_receipt(bundle, replay, config, completed_at=marker["completed_at"]),
            "historical completion identity mismatch")
    require(evidence.source_hashes() == source["files"], "historical source changed during audit")
    require(audit_inventory(bundle) == before and audit_inventory(ledger) == ledger_before,
            "historical evidence or ledger changed during audit")
    require(sha256(Path(__file__).read_bytes()).hexdigest() == adapter_before, "audit adapter changed")
    origins = {name: str(Path(module.__file__).resolve()) for name, module in tuple(sys.modules.items())
               if name == "puf_snn" or name.startswith("puf_snn.")}
    require(not any("shared_noise_final" in name for name in origins), "final-study imports forbidden in historical audit")
    result = dict(status="PASS", audit_scope="retrospective-compatible-calibration-audit-v1", started_at=started,
        completed_at=datetime.now(timezone.utc).isoformat(), wall_seconds=time.monotonic()-tick,
        evidence_directory=str(bundle), historical_source_root=str(bundle/"source"), authorization_root=str(ledger),
        manifest_sha256=args.expected_manifest_sha256, completion_marker_sha256=args.expected_marker_sha256,
        source_id=source["source_id"], manifest_entries_verified=126, frozen_source_files_verified=116,
        recorded_environment=metadata["environment"], actual_environment=actual_environment,
        compatibility_exceptions=differences, exact_historical_environment_reproduction=not bool(differences),
        computational_reproduction="exact saved scientific outputs using authenticated frozen implementation",
        validation=evidence.scoped_receipt(replay, "standalone-audit"),
        bootstrap=summary["analysis"]["bootstrap"], selection=selection["result"],
        analysis_sha256=study.object_digest(summary["analysis"]), selection_sha256=selection["selection_sha256"],
        reconstruction_outcomes=dict(Counter(row["reconstruction"]["classification"] for row in rows)),
        imported_frozen_modules=origins, adapter_sha256=adapter_before,
        evidence_and_authorization_unchanged=True, protected_hashes_before=before, protected_hashes_after=before,
        authorization_hashes_before=ledger_before, authorization_hashes_after=ledger_before,
        faculty_disposition="not supplied", researcher_acknowledgment="not supplied", final_execution_enabled=False)
    with receipt_path.open("xb") as stream:
        stream.write(json.dumps(result, sort_keys=True, indent=2, allow_nan=False).encode("utf-8")+b"\n")
        stream.flush()
        os.fsync(stream.fileno())
    return result


def validated_historical_receipt(args):
    """Bind the prior accepted audit to authenticated, currently preserved inputs.

    This is a prerequisite, not a substitute for a fresh full scientific audit.
    The externally reviewed receipt hash prevents an editable PASS assertion from
    becoming authority; the input/output bindings are checked independently too.
    """
    audit_require(args.output is not None and args.authorization_root is not None
                  and args.historical_audit_receipt is not None, "historical selection needs explicit audit inputs")
    path = audit_path(args.historical_audit_receipt)
    audit_require(path.is_file() and path.stat().st_nlink == 1
                  and re.fullmatch(r"[0-9a-f]{64}", args.expected_audit_sha256 or "") is not None
                  and sha256(path.read_bytes()).hexdigest() == args.expected_audit_sha256,
                  "accepted historical audit hash mismatch")
    accepted = audit_json(path)
    bundle, ledger = audit_path(args.output), audit_path(args.authorization_root)
    audit_require(not path.is_relative_to(bundle) and not path.is_relative_to(ledger),
                  "historical audit receipt must be outside protected evidence")
    before, source = historical_tree(bundle, args.expected_manifest_sha256, args.expected_marker_sha256)
    metadata, summary, selection, validation = (audit_json(bundle/name) for name in
        ("metadata.json", "summary.json", "selection.json", "validation.json"))
    historical_locations(bundle, ledger, metadata["approval"])
    expected_validation = dict(validation, validation_scope="standalone-audit")
    expected = dict(status="PASS", audit_scope="retrospective-compatible-calibration-audit-v1",
        evidence_directory=str(bundle), historical_source_root=str(bundle/"source"), authorization_root=str(ledger),
        manifest_sha256=args.expected_manifest_sha256, completion_marker_sha256=args.expected_marker_sha256,
        source_id=source["source_id"], manifest_entries_verified=126, frozen_source_files_verified=116,
        recorded_environment=metadata["environment"], validation=expected_validation,
        bootstrap=summary["analysis"]["bootstrap"], selection=selection["result"],
        analysis_sha256=audit_digest(summary["analysis"]), selection_sha256=selection["selection_sha256"],
        protected_hashes_before=before, protected_hashes_after=before,
        authorization_hashes_before=audit_inventory(ledger), authorization_hashes_after=audit_inventory(ledger),
        evidence_and_authorization_unchanged=True, final_execution_enabled=False)
    audit_require(all(accepted.get(k) == v for k, v in expected.items()),
                  "accepted historical audit evidence/result binding mismatch")
    differences = historical_environment(metadata["environment"], accepted["actual_environment"],
                                         args.allow_windows_build_26200_to_26300)
    audit_require(accepted["compatibility_exceptions"] == differences
                  and accepted["exact_historical_environment_reproduction"] == (not bool(differences)),
                  "accepted historical audit environment binding mismatch")
    origins = accepted["imported_frozen_modules"]
    audit_require(bool(origins) and all(Path(origin).is_relative_to(bundle/"source")
        and Path(origin).relative_to(bundle/"source").as_posix() in source["files"] for origin in origins.values()),
        "accepted historical audit scientific-origin mismatch")
    return accepted


def historical_selection_status(bundle, attestation, provenance):
    """Reuse the frozen schema/name/date/evidence-binding validator unchanged."""
    selection = audit_json(bundle/"selection.json")
    if attestation is not None:
        provenance.validate_acknowledgment(bundle, attestation)
    qualifying = selection["result"]["status"] == "qualifying-operating-point"
    return dict(calibration_evidence="certified-complete-compatible-historical-audit",
        computational_selection="verified", acknowledgment="recorded-attestation" if attestation is not None else "missing",
        result_status=selection["result"]["status"], selected_sigma=selection["result"]["selected_sigma"],
        fixture_only=selection["fixture_only"],
        eligible_for_final_planning=attestation is not None and qualifying and not selection["fixture_only"],
        final_evaluation_enabled=False)


def historical_selection(args):
    audit_require(args.action in ("acknowledge-selection", "audit-selection"), "historical selection action required")
    audit_require(args.action != "acknowledge-selection" or args.acknowledgment_file is not None,
                  "a separately supplied named dated attestation is required")
    accepted = validated_historical_receipt(args)
    bundle, ledger = audit_path(args.output), audit_path(args.authorization_root)
    attestation = None
    if args.acknowledgment_file is not None:
        path = audit_path(args.acknowledgment_file)
        audit_require(not path.is_relative_to(bundle) and not path.is_relative_to(ledger),
                      "researcher attestation must be outside protected evidence")
        attestation = audit_json(path)
        # Reject incomplete drafts before expensive replay. The original frozen
        # validator additionally checks dates, names and exact bindings below.
        from jsonschema import Draft202012Validator
        schema = audit_json(bundle/"source/schemas/shared-noise-calibration-acknowledgment-v1.schema.json")
        audit_require(not list(Draft202012Validator(schema).iter_errors(attestation)), "invalid researcher attestation schema")
    audit_args = argparse.Namespace(**vars(args))
    audit_args.acknowledgment_file = None
    fresh = audit_historical(audit_args)  # Always reruns frozen replay/bootstrap; never trusts PASS alone.
    audit_require(sha256(audit_path(args.historical_audit_receipt).read_bytes()).hexdigest() == args.expected_audit_sha256
                  and all(fresh[k] == accepted[k] for k in ("source_id", "validation", "bootstrap", "selection",
                      "analysis_sha256", "selection_sha256", "protected_hashes_after", "authorization_hashes_after")),
                  "fresh historical audit differs from accepted evidence/results")
    from puf_snn.experiments import shared_noise_calibration_provenance_v2 as provenance
    from puf_snn.experiments import shared_noise_calibration_authorization_v2 as auth
    from puf_snn.experiments import shared_noise_calibration_evidence_v1 as evidence
    result = historical_selection_status(bundle, attestation, provenance)
    if args.action == "acknowledge-selection":
        project = historical_locations(bundle, ledger, audit_json(bundle/"metadata.json")["approval"])
        root = auth.unlinked_namespace(project/"results/week-9/will/shared-noise-calibration-acknowledgments-v1"/bundle.name)
        root.mkdir(parents=True, exist_ok=True)
        target = root/(attestation["attestation_id"]+".json")
        evidence.write_json(target, attestation)  # Existing exclusive durable publication; bundle is untouched.
        result["recorded_attestation"] = str(target)
    return dict(result, historical_audit_receipt=str(args.receipt),
                accepted_historical_audit_sha256=args.expected_audit_sha256)


def main(argv=None):
    # A worker blocks on stdin before importing the scientific package. It then
    # proves peer identity, job membership and monitor lease before any acquisition.
    args_list = sys.argv[1:] if argv is None else argv
    if args_list == ["_worker"]:
        request = json.loads(sys.stdin.buffer.read(1024*1024))
        from puf_snn.experiments.shared_noise_calibration_resources_v1 import worker
        worker(request)
        return
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("plan", "preflight", "status", "run-calibration", "audit", "audit-historical", "acknowledge-selection", "audit-selection"))
    parser.add_argument("--config", type=Path)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--approval-file", type=Path)
    parser.add_argument("--acknowledgment-file", type=Path)
    parser.add_argument("--authorization-root", type=Path)
    parser.add_argument("--expected-manifest-sha256")
    parser.add_argument("--expected-marker-sha256")
    parser.add_argument("--receipt", type=Path)
    parser.add_argument("--allow-windows-build-26200-to-26300", action="store_true")
    parser.add_argument("--historical-audit-receipt", type=Path)
    parser.add_argument("--expected-audit-sha256")
    args = parser.parse_args(args_list)
    if args.action == "audit-historical":
        audit_require(args.historical_audit_receipt is None and args.expected_audit_sha256 is None,
                      "prior audit options require a selection action")
        result = audit_historical(args)
        print(json.dumps(dict(status=result["status"], receipt=str(args.receipt),
                              final_execution_enabled=False), sort_keys=True))
        return
    if args.action in ("acknowledge-selection", "audit-selection") and args.historical_audit_receipt is not None:
        print(json.dumps(historical_selection(args), sort_keys=True, indent=2, allow_nan=False))
        return
    audit_require(not any((args.authorization_root, args.expected_manifest_sha256, args.expected_marker_sha256,
                           args.receipt, args.allow_windows_build_26200_to_26300,
                           args.historical_audit_receipt, args.expected_audit_sha256)),
                  "historical compatibility options are audit-only")
    from puf_snn.experiments import shared_noise_calibration_v1 as study
    config = study.StudyConfig.load(args.config or study.CONFIG_PATH)
    if args.action == "plan":
        result = study.dry_plan(config)
    elif args.action == "preflight":
        from puf_snn.experiments.shared_noise_calibration_resources_v1 import freeze
        result = dict(study.dry_plan(config), **{k:v for k,v in freeze(config).items()
                      if k not in ("config_sha256", "plan_sha256")}, execution_authorized=False)
    elif args.action == "status":
        from puf_snn.experiments.shared_noise_calibration_resources_v1 import monitoring_status
        study.require(args.output is not None, "status needs the run output path")
        result = monitoring_status(args.output)
    elif args.action == "audit":
        from puf_snn.experiments.shared_noise_calibration_evidence_v1 import audit_evidence
        study.require(args.output is not None, "audit needs an existing completed bundle")
        result = audit_evidence(args.output)
    elif args.action in ("acknowledge-selection", "audit-selection"):
        from puf_snn.experiments import shared_noise_calibration_provenance_v2 as provenance
        study.require(args.output is not None, "selection action requires a certified calibration bundle")
        if args.action == "acknowledge-selection":
            study.require(args.acknowledgment_file is not None, "a separately supplied named dated attestation is required")
            attestation = study.read_json_bytes(args.acknowledgment_file.read_bytes())
            target = provenance.record_acknowledgment(args.output, attestation)
            result = dict(recorded_attestation=str(target), final_evaluation_enabled=False)
        else:
            result = provenance.selection_status(args.output, args.acknowledgment_file)
    else:
        from puf_snn.experiments.shared_noise_calibration_resources_v1 import execute
        study.require(config.to_dict()["mode"] == "bounded-calibration", "scientific CLI cannot launch fixture mode")
        study.require(args.output is not None and args.approval_file is not None,
                      "reviewed frozen approval and exclusive output are required")
        approval = study.read_json_bytes(args.approval_file.read_bytes())
        result = execute(config, args.output, approval)
    print(json.dumps(result, sort_keys=True, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()

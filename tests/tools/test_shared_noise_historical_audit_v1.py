"""Focused retrospective-audit checks; no new experiments or final streams."""
from contextlib import contextmanager
from copy import deepcopy
from datetime import datetime, timezone
import argparse
import importlib.util
import json
from pathlib import Path
import shutil
import sys
import tempfile
import unittest
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[2]
SPEC = importlib.util.spec_from_file_location("calibration_audit_cli", ROOT/"src/python/scripts/run_shared_noise_calibration_v1.py")
cli = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(cli)
BUNDLE = ROOT/"results/week-9/will/shared-noise-calibration-v1/week9-shared-noise-calibration-v1-20261029t011009z-restart-9384a318"
MANIFEST = "18998ac06762e6a77ce9406754e82b97767433f33b4a7774c9f1106fb961f7fa"
MARKER = "0fc4ab9ba7a736878a539a1d241a285847f5495bced22ab9d9f9931d4e71f62c"
LEDGER = ROOT/"results/week-9/will/shared-noise-calibration-authorizations-v2"
ACCEPTED_AUDIT = ROOT/"tmp/historical-calibration-audit-closeout/full-audit.json"
ACCEPTED_AUDIT_SHA256 = "23f74ce41973c23eddf106a828f446a66153e369d5a28d542b9140c5f46d8d5f"


class HistoricalAuditTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.original = cli.audit_inventory(BUNDLE)
        cls.temp = tempfile.TemporaryDirectory(dir=ROOT/"tmp", prefix="historical-audit-tests-")
        cls.scratch = Path(cls.temp.name).resolve()
        if not cls.scratch.is_relative_to((ROOT/"tmp").resolve()):
            raise ValueError("fixture root escaped tmp")
        cls.copy = cls.scratch/BUNDLE.name
        shutil.copytree(BUNDLE, cls.copy)

    @classmethod
    def tearDownClass(cls):
        if cli.audit_inventory(BUNDLE) != cls.original:
            raise AssertionError("sealed evidence changed")
        if not cls.scratch.is_relative_to((ROOT/"tmp").resolve()):
            raise ValueError("fixture cleanup escaped tmp")
        cls.temp.cleanup()

    @contextmanager
    def changed(self, relative, data):
        path = self.copy/relative
        saved = path.read_bytes() if path.exists() else None
        if data is None:
            path.unlink()
        else:
            path.write_bytes(data)
        try:
            yield
        finally:
            if saved is None:
                path.unlink()
            else:
                path.write_bytes(saved)

    def test_all_preserved_bytes_and_closure_match(self):
        before, source = cli.historical_tree(BUNDLE, MANIFEST, MARKER)
        self.assertEqual(len(before), 128)
        self.assertEqual(len(source["files"]), 116)

    def test_only_explicit_reviewed_windows_build_difference_is_accepted(self):
        recorded = cli.audit_json(BUNDLE/"metadata.json")["environment"]
        actual = dict(recorded, platform="Windows-11-10.0.26300-SP0")
        self.assertEqual(cli.historical_environment(recorded, recorded), {})
        self.assertEqual(set(cli.historical_environment(recorded, actual, True)), {"platform"})
        with self.assertRaisesRegex(ValueError, "unreviewed"):
            cli.historical_environment(recorded, actual)
        for changed in (dict(actual, platform="Windows-11-10.0.26400-SP0"),
                        dict(actual, executable="another-python"),
                        dict(actual, packages=dict(actual["packages"], numpy="changed")),
                        dict(actual, python="another-build")):
            with self.subTest(changed=changed), self.assertRaisesRegex(ValueError, "unreviewed"):
                cli.historical_environment(recorded, changed, True)

    def test_changed_frozen_source_rejected_before_import(self):
        with self.changed("source/src/python/puf_snn/experiments/correlated_noise_v1.py", b"changed historical code"):
            with self.assertRaisesRegex(ValueError, "artifact hash"):
                cli.historical_tree(self.copy, MANIFEST, MARKER)

    def test_missing_corrupted_or_duplicated_evidence_rejected(self):
        with self.changed("attempts.jsonl", None):
            with self.assertRaisesRegex(ValueError, "closure"):
                cli.historical_tree(self.copy, MANIFEST, MARKER)
        with self.changed("attempts.jsonl", b"corrupt"):
            with self.assertRaisesRegex(ValueError, "artifact hash"):
                cli.historical_tree(self.copy, MANIFEST, MARKER)
        with self.changed("duplicate-attempts.jsonl", b"duplicate"):
            with self.assertRaisesRegex(ValueError, "closure"):
                cli.historical_tree(self.copy, MANIFEST, MARKER)

    def test_changed_manifest_and_completion_anchors_rejected(self):
        for relative in ("manifest.json", "CALIBRATION_VALIDATED.json"):
            with self.subTest(relative=relative), self.changed(relative, b"{}"):
                with self.assertRaisesRegex(ValueError, "anchor"):
                    cli.historical_tree(self.copy, MANIFEST, MARKER)

    def test_exact_approved_output_and_ledger_namespaces_required(self):
        approval = cli.audit_json(BUNDLE/"metadata.json")["approval"]
        self.assertEqual(cli.historical_locations(BUNDLE, LEDGER, approval), ROOT)
        for changed in (dict(approval, output_directory=str(self.copy)), dict(approval, run_id="another-run")):
            with self.subTest(changed=changed), self.assertRaisesRegex(ValueError, "output/run"):
                cli.historical_locations(BUNDLE, LEDGER, changed)
        with self.assertRaisesRegex(ValueError, "namespace"):
            cli.historical_locations(BUNDLE, self.scratch, approval)

    def test_compatibility_flag_cannot_reach_execution(self):
        with self.assertRaisesRegex(ValueError, "audit-only"):
            cli.main(["run-calibration", "--allow-windows-build-26200-to-26300"])

    def test_duplicate_json_keys_rejected(self):
        with self.changed("metadata.json", b'{"approval":1,"approval":2}'):
            with self.assertRaisesRegex(ValueError, "duplicate JSON"):
                cli.audit_json(self.copy/"metadata.json")

    def test_frozen_science_and_authorization_guards_remain_active(self):
        # The original functions reject these inputs before acquiring any readings.
        cli.historical_tree(BUNDLE, MANIFEST, MARKER)
        sys.path.insert(0, str(BUNDLE/"source/src/python"))
        from puf_snn.experiments import shared_noise_calibration_evidence_v1 as evidence
        from puf_snn.experiments import shared_noise_calibration_authorization_v2 as auth
        self.assertEqual(evidence.source_hashes(), cli.audit_json(BUNDLE/"source-manifest.json")["files"])
        for function in (evidence.reconcile, evidence.summarize, evidence.analysis.analyze,
                         evidence.analysis.bootstrap_devices, evidence.provenance.validate_computed_selection):
            self.assertTrue(Path(function.__code__.co_filename).resolve().is_relative_to(BUNDLE/"source"))
        config = evidence.study.StudyConfig.from_dict(evidence.read_json(BUNDLE/"config.json"))
        metadata = evidence.read_json(BUNDLE/"metadata.json")
        context = auth.ExecutionContext(None, BUNDLE.parent, ROOT/"tmp/week9-shared-noise-calibration-v1",
                                       LEDGER, ROOT/"results/week-9/will/shared-noise-calibration-acknowledgments-v1")
        receipt = auth.check_consumption(config, metadata["approval"], BUNDLE, context)
        self.assertEqual(receipt, evidence.read_json(BUNDLE/"authorization-consumption.json"))
        changed = dict(metadata["approval"], config_sha256="0"*64)
        with self.assertRaisesRegex(ValueError, "differs from invocation"):
            auth.check_consumption(config, changed, BUNDLE, context)
        rows = [evidence.study.read_json_bytes(line) for line in (BUNDLE/"attempts.jsonl").read_bytes().splitlines()]
        rows[1] = deepcopy(rows[0])
        with self.assertRaises(ValueError):
            evidence.reconcile(config, evidence.read_json(BUNDLE/"trial-plan.json"), rows,
                               evidence.read_json(BUNDLE/"enrollments.json"),
                               {k: metadata[k] for k in ("run_id", "source_id")})

    def selection_args(self, **changes):
        values = dict(action="audit-selection", output=BUNDLE, authorization_root=LEDGER,
            historical_audit_receipt=ACCEPTED_AUDIT, expected_audit_sha256=ACCEPTED_AUDIT_SHA256,
            expected_manifest_sha256=MANIFEST, expected_marker_sha256=MARKER,
            allow_windows_build_26200_to_26300=True, acknowledgment_file=None,
            config=None, approval_file=None, receipt=self.scratch/"new-audit.json")
        return argparse.Namespace(**dict(values, **changes))

    def test_historical_accepted_receipt_matches_current_evidence_and_results(self):
        result = cli.validated_historical_receipt(self.selection_args())
        self.assertEqual(result["selection"]["selected_sigma"], .15)
        self.assertEqual(result["bootstrap"]["performed_resamples"], 10000)

    def test_historical_modified_receipt_and_rebound_invalid_results_rejected(self):
        saved = cli.audit_json(ACCEPTED_AUDIT)
        target = self.scratch/"modified-audit.json"
        for key, value in (("status", "FAIL"), ("source_id", "0"*64),
                           ("analysis_sha256", "0"*64), ("protected_hashes_after", {})):
            changed = dict(saved, **{key:value})
            target.write_text(json.dumps(changed), encoding="utf-8")
            with self.subTest(key=key), self.assertRaisesRegex(ValueError, "hash mismatch"):
                cli.validated_historical_receipt(self.selection_args(historical_audit_receipt=target))
            with self.subTest(rebound_key=key), self.assertRaisesRegex(ValueError, "binding mismatch"):
                cli.validated_historical_receipt(self.selection_args(historical_audit_receipt=target,
                    expected_audit_sha256=cli.sha256(target.read_bytes()).hexdigest()))

    def test_historical_missing_and_incomplete_attestations_stop_before_replay(self):
        with patch.object(cli, "audit_historical") as replay:
            with self.assertRaisesRegex(ValueError, "separately supplied"):
                cli.historical_selection(self.selection_args(action="acknowledge-selection"))
            replay.assert_not_called()
        target = self.scratch/"incomplete-attestation.json"
        target.write_text("{}", encoding="utf-8")
        with patch.object(cli, "audit_historical") as replay:
            with self.assertRaisesRegex(ValueError, "attestation schema"):
                cli.historical_selection(self.selection_args(action="acknowledge-selection", acknowledgment_file=target))
            replay.assert_not_called()

    def test_historical_selection_requires_fresh_audit_and_keeps_execution_disabled(self):
        accepted = cli.audit_json(ACCEPTED_AUDIT)
        with patch.object(cli, "audit_historical", return_value=accepted) as replay:
            result = cli.historical_selection(self.selection_args())
            replay.assert_called_once()
        self.assertFalse(result["eligible_for_final_planning"])
        self.assertFalse(result["final_evaluation_enabled"])
        changed = dict(accepted, analysis_sha256="0"*64)
        with patch.object(cli, "audit_historical", return_value=changed):
            with self.assertRaisesRegex(ValueError, "fresh historical audit differs"):
                cli.historical_selection(self.selection_args())

    def test_validated_attestation_status_never_authorizes_execution(self):
        # In-memory validator input only: never published and never uses the
        # researcher's name or represents an actual researcher acknowledgment.
        from puf_snn.experiments import shared_noise_calibration_provenance_v2 as provenance
        value = dict(provenance.acknowledgment_bindings(BUNDLE), schema_version=provenance.ACK_VERSION,
            attestation_id="unit-validator-input", attestation_kind="recorded-researcher-attestation",
            acknowledged_by="AUTOMATED VALIDATOR TEST ONLY", acknowledged_at=datetime.now(timezone.utc).isoformat(),
            statement="I acknowledge the computed result and certified evidence identified by this record.")
        result = cli.historical_selection_status(BUNDLE, value, provenance)
        self.assertTrue(result["eligible_for_final_planning"])
        self.assertFalse(result["final_evaluation_enabled"])
        for changed in (dict(value, selected_sigma=.2), dict(value, acknowledged_by=""),
                        dict(value, acknowledged_at="2020-01-01T00:00:00+00:00")):
            with self.subTest(changed=changed), self.assertRaises(ValueError):
                cli.historical_selection_status(BUNDLE, changed, provenance)


if __name__ == "__main__":
    unittest.main()

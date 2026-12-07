"""Persistent nonfinal pathway and fail-closed production acceptance interfaces."""

from contextlib import ExitStack
from collections import Counter
from dataclasses import replace
from hashlib import sha256
import json
import os
from pathlib import Path
import secrets
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from puf_snn.experiments import shared_noise_final_production_v1 as production
from puf_snn.experiments import shared_noise_final_persistence_v1 as custody
from puf_snn.experiments import shared_noise_final_execution_v1 as execution
from puf_snn.experiments import shared_noise_final_evidence_v1 as evidence
from puf_snn.experiments import shared_noise_final_analysis_v1 as analysis
from puf_snn.experiments import shared_noise_final_plan_v1 as planning
from puf_snn.experiments import shared_noise_final_reconciliation_v1 as recon
from puf_snn.experiments import shared_noise_final_nonfinal_integration_v1 as fixture
from puf_snn.experiments import correlated_noise_v1 as noise
from test_shared_noise_final_nonfinal_integration_v1 import controlled_inputs


class ProductionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temporary = tempfile.TemporaryDirectory(prefix="fixture-production-suite-")
        cls.root = Path(cls.temporary.name)
        cls.key, cls.anchor_key = secrets.token_bytes(32), secrets.token_bytes(32)
        cls.bundle = production.prepare_nonfinal(cls.root / "bundle", cls.root / "protected", cls.key, segment_attempts=9)
        (cls.root / "anchors").mkdir(mode=0o700)
        cls.bundle.begin()
        store = custody.ProtectedStore(cls.root / "anchors", cls.anchor_key, fixture_only=True, read_only=False)
        cls.retention = custody.AnchorRetention(store, cls.bundle.binding())
        cls.bundle.run(retain_checkpoint=lambda p: cls.retention.retain(p, lambda: production.observe(cls.bundle, terminal=p["terminal"])),
                       limits=production.ResourceLimits())

    @classmethod
    def tearDownClass(cls):
        cls.temporary.cleanup()

    def setUp(self):
        self.stack = self.enterContext(ExitStack())
        for owner, name in ((planning, "compile_plan"), (planning, "study_seed"), (planning, "_identity"),
                (planning, "_enrollment"), (planning.StudyConfig, "load"), (analysis, "analyze_final"),
                (analysis, "bootstrap"), (analysis, "Random")):
            self.stack.enter_context(patch.object(owner, name, side_effect=AssertionError("reserved-boundary-forbidden")))
        derive = noise.derive_seed
        def isolated(identity, domain, reading_index=None):
            self.assertEqual(identity.master_seed, fixture.MASTER)
            self.assertEqual((identity.population_id, identity.device_id), (fixture.POPULATION, fixture.DEVICE))
            self.assertTrue(identity.noise_domain_id.startswith(fixture.VERSION + ":"))
            return derive(identity, domain, reading_index)
        self.stack.enter_context(patch.object(noise, "derive_seed", side_effect=isolated))

    def clone(self):
        temporary = self.enterContext(tempfile.TemporaryDirectory(prefix="fixture-production-copy-"))
        root = Path(temporary)
        for name in ("bundle", "protected", "anchors"):
            shutil.copytree(self.root / name, root / name)
        return root

    def open(self, root):
        return production.open_bundle(root / "bundle", root / "protected", self.key)

    def anchor(self, root, bundle, *, key=None):
        return custody.AnchorRetention(custody.ProtectedStore(root / "anchors", key or self.anchor_key,
            fixture_only=True), bundle.binding())

    def passed(self, root):
        b = self.open(root)
        first, second = production.reconcile(b, pass_id="first"), production.reconcile(b, pass_id="second")
        return b, first, second

    def new_writer(self):
        temporary = self.enterContext(tempfile.TemporaryDirectory(prefix="fixture-production-writer-"))
        root = Path(temporary)
        b = production.prepare_nonfinal(root / "bundle", root / "protected", self.key, segment_attempts=9)
        b.begin()
        self.addCleanup(lambda: b.active.close() if b.active is not None else None)
        return root, b

    def rows(self, root):
        return sorted((root / "bundle/segments").glob("*/fixture-evidence-records/*.json"))

    def mutate(self, path, change):
        value = production.read(path)
        change(value)
        path.write_bytes(planning.canonical(value))

    def reseal(self, root):
        """Untrusted writer can recompute local hashes; anchors must still refuse."""
        previous = None
        for segment in sorted((root / "bundle/segments").iterdir()):
            descriptor = production.read(segment / "segment.json")
            descriptor["previous"] = previous
            (segment / "segment.json").write_bytes(planning.canonical(descriptor))
            journal = segment / "fixture-evidence-journal"
            head = sha256((journal / "journal.json").read_bytes()).hexdigest()
            attempts = []
            events = sorted(journal.glob("*.event.json"))
            for event_path in events:
                event = production.read(event_path)
                event["previous_event_sha256"] = head
                if event["event_type"] == "completed":
                    identity = event["policy_attempt_id"]
                    digest = sha256((segment / "fixture-evidence-records" / (identity + ".json")).read_bytes()).hexdigest()
                    event["record_sha256"] = digest
                    attempts.append((identity, digest))
                del event["event_sha256"]
                head = event["event_sha256"] = planning.object_digest(event)
                event_path.write_bytes(planning.canonical(event))
            source = self.open(root).custodian
            bindings = source.bindings[descriptor["offset"]:descriptor["offset"] + len(attempts)]
            receipt = dict(descriptor=descriptor, head=head, events=len(events), attempts=attempts,
                protected_manifest_id=production.protected_segment_identity(source, bindings))
            (segment / "receipt.json").write_bytes(planning.canonical(receipt))
            previous = planning.object_digest(receipt)

    def test_18_persistent_two_passes_and_guarded_handoff(self):
        root = self.clone()
        before = self.hashes(root)
        b, first, second = self.passed(root)
        with patch.object(execution.InMemoryStoredCredentialProvider, "get_credential", side_effect=AssertionError("no-new-retrieval")):
            third = production.reconcile(b, pass_id="third")
        accepted = production.accept_nonfinal(b, first, second, self.anchor(root, b))
        self.assertEqual(accepted.summary["attempts"], 18)
        self.assertEqual((first.source_readings, first.reconstruction.replay_decodes, first.protocol_attempts), (24, 12, 18))
        self.assertEqual(first.device_records, third.device_records)
        self.assertFalse(accepted.summary["final_analysis_eligible"])
        production.nonfinal_statistical_handoff(accepted)
        self.assertEqual(before, self.hashes(root))

    def hashes(self, root):
        return {p.relative_to(root).as_posix(): sha256(p.read_bytes()).hexdigest() for p in root.rglob("*") if p.is_file()}

    def test_segment_bounds_global_order_and_predecessor(self):
        b = self.open(self.root)
        segments = list(production.inspect_segments(b, terminal=True))
        self.assertEqual([len(p) for _, p, _, _ in segments], [9, 9])
        self.assertEqual([len(f.events) for _, _, f, _ in segments], [18, 18])
        self.assertEqual(segments[1][3]["descriptor"]["offset"], 9)
        self.assertEqual(segments[1][3]["descriptor"]["previous"], planning.object_digest(segments[0][3]))
        self.assertEqual(evidence._json(segments[1][2].header)["attempts"][0]["execution_index"], 0)

    def test_binary_publication_preserves_source_and_key_bytes(self):
        temporary = self.enterContext(tempfile.TemporaryDirectory(prefix="fixture-binary-"))
        path = Path(temporary)
        raw = b"\r\n\n\x00\x1a\xff"
        evidence._publish(path, "bytes.bin", raw, evidence.Durability("fixture-process-only"))
        self.assertEqual((path / "bytes.bin").read_bytes(), raw)

    def test_source_content_changed(self):
        root = self.clone()
        source = next((root / "bundle/source").rglob("*.py"))
        source.write_bytes(source.read_bytes() + b"#changed")
        with self.assertRaisesRegex(custody.PersistenceError, "snapshot-content"):
            self.open(root)

    def test_source_identity_changed(self):
        root = self.clone()
        self.mutate(root / "bundle/run.json", lambda v: v["context"].update(source_id="0"*64))
        with self.assertRaisesRegex(custody.PersistenceError, "run-identity"):
            self.open(root)

    def test_configuration_changed(self):
        root = self.clone()
        self.mutate(root / "bundle/run.json", lambda v: v["configuration"].update(trials=10))
        with self.assertRaisesRegex(custody.PersistenceError, "configuration-content"):
            self.open(root)

    def test_plan_identity_changed(self):
        root = self.clone()
        self.mutate(root / "bundle/run.json", lambda v: v["context"].update(plan_sha256="0"*64))
        with self.assertRaisesRegex(custody.PersistenceError, "custody-plan"):
            self.open(root)

    def test_reserved_execution_and_handoff_always_disabled(self):
        for call in (production.reserved_execution, production.reserved_analysis_handoff):
            with self.assertRaisesRegex(custody.PersistenceError, "disabled"):
                call()
        with self.assertRaises(custody.PersistenceError):
            production.nonfinal_statistical_handoff(object())
        b = self.open(self.root)
        with self.assertRaisesRegex(custody.PersistenceError, "strict-independent-final"):
            production.verify_complete_study_acceptance(b, None, None, self.anchor(self.root, b))

    def test_reserved_manufacturing_refused_before_source_construction(self):
        schedule = execution.nonfinal_schedule()
        p = next(iter(schedule.attempts.values()))
        changed = replace(p, block_json=p.block_json.replace(str(fixture.MASTER).encode(), b"12345678"))
        with patch.object(fixture, "_device") as device:
            with self.assertRaises(Exception):
                execution.ExecutionCustodian(recon.ScheduleIndex([changed, *tuple(schedule.attempts.values())[1:]]))
            device.assert_not_called()

    def test_missing_enrollment(self):
        root = self.clone()
        next((root / "protected/enrollments").glob("*.json")).unlink()
        with self.assertRaises(FileNotFoundError):
            self.open(root)

    def test_modified_enrollment_and_forged_mac(self):
        root = self.clone()
        path = next((root / "protected/enrollments").glob("*.json"))
        self.mutate(path, lambda v: v["body"]["payload"].update(credential="00000000"))
        with self.assertRaisesRegex(custody.PersistenceError, "protected-integrity"):
            self.open(root)

    def test_substituted_original_retrieval_result(self):
        root = self.clone()
        b = self.open(root)
        stored = [p for p in b.bindings if p.to_dict()["attempt"]["policy"] == recon.T]
        path = b.custodian.store_files._path("invocations", stored[0].identity, 2)
        other = b.custodian.store_files._path("invocations", stored[1].identity, 5)
        path.write_bytes(other.read_bytes())
        with self.assertRaisesRegex(custody.PersistenceError, "protected-identity"):
            b.custodian.retained(stored[0])

    def test_missing_anchor(self):
        root = self.clone()
        b, first, second = self.passed(root)
        next((root / "anchors/anchors").glob("*.json")).unlink()
        with self.assertRaises(FileNotFoundError):
            production.accept_nonfinal(b, first, second, self.anchor(root, b))

    def test_forged_anchor_key(self):
        b, first, second = self.passed(self.root)
        with self.assertRaisesRegex(custody.PersistenceError, "protected-integrity"):
            production.accept_nonfinal(b, first, second, self.anchor(self.root, b, key=b"x"*32))

    def test_writer_proposal_is_not_an_authenticated_anchor(self):
        b = self.open(self.root)
        observation = production.observe(b, terminal=True)
        observation["event_count"] = 0
        root = Path(self.enterContext(tempfile.TemporaryDirectory(prefix="fixture-anchor-proposal-")))
        store = custody.ProtectedStore(root, self.anchor_key, fixture_only=True, read_only=False)
        retention = custody.AnchorRetention(store, b.binding())
        with self.assertRaisesRegex(custody.PersistenceError, "anchor-observation"):
            retention.retain(observation, lambda: production.observe(b, terminal=True))

    def test_modified_historical_journal(self):
        root = self.clone()
        path = root / "bundle/segments/000000/fixture-evidence-journal/000000000001.event.json"
        self.mutate(path, lambda v: v.update(event_sha256="0"*64))
        with self.assertRaises(Exception):
            production.reconcile(self.open(root), pass_id="modified-history")

    def test_modified_attempt(self):
        root = self.clone()
        self.mutate(self.rows(root)[0], lambda v: v.update(reconstruction_category="W"))
        with self.assertRaisesRegex(custody.PersistenceError, "journal-attempt"):
            production.reconcile(self.open(root), pass_id="changed")

    def test_misclassification_detected_after_local_rehash(self):
        root = self.clone()
        b = self.open(root)
        path = root / "bundle/segments/000000/fixture-evidence-records" / (b.bindings[0].identity + ".json")
        self.mutate(path, lambda v: v.update(reconstruction_category="W"))
        self.reseal(root)
        with self.assertRaisesRegex(custody.PersistenceError, "incorrect-reconstruction"):
            production.reconcile(self.open(root), pass_id="misclassified")

    def test_rehashed_local_evidence_does_not_replace_anchor(self):
        root = self.clone()
        # Harmless observational timing change, consistently retained by custody,
        # remains a different historical evidence population after local rehash.
        b = self.open(root)
        p = b.bindings[0]
        path = root / "bundle/segments/000000/fixture-evidence-records" / (p.identity + ".json")
        obj = production.read(path)
        obj["protocol"]["timing"][0]["duration_ns"] += 1
        path.write_bytes(planning.canonical(obj))
        store_path = b.custodian.store_files._path("protocols", p.identity, 0)
        retained = production.read(store_path)
        retained["body"]["payload"]["protocol"] = obj["protocol"]
        retained["content_sha256"] = planning.object_digest(retained["body"])
        retained["mac"] = custody.mac(self.key, retained["body"])
        store_path.write_bytes(planning.canonical(retained))
        self.reseal(root)
        changed = self.open(root)
        with self.assertRaisesRegex(custody.PersistenceError, "anchor-chain"):
            self.anchor(root, changed).verify_chain(production.anchor_observations(changed))

    def test_modified_protocol_retention(self):
        root = self.clone()
        path = next((root / "protected/protocols").rglob("*.json"))
        self.mutate(path, lambda v: v["body"]["payload"]["protocol"].update(release_count=9))
        with self.assertRaises(Exception):
            production.reconcile(self.open(root), pass_id="protocol-changed")

    def test_missing_and_duplicate_attempt_files(self):
        for duplicate in (False, True):
            with self.subTest(duplicate=duplicate):
                root = self.clone()
                path = self.rows(root)[0]
                if duplicate:
                    (path.parent / ("0"*64 + ".json")).write_bytes(path.read_bytes())
                else:
                    path.unlink()
                with self.assertRaisesRegex(custody.PersistenceError, "attempt-coverage"):
                    production.reconcile(self.open(root), pass_id="coverage")

    def test_incomplete_reconciliation_never_hands_off(self):
        b = self.open(self.root)
        with patch.object(custody.PersistentReplayProvider, "inputs_for", side_effect=RuntimeError("private-input")):
            with self.assertRaisesRegex(custody.PersistenceError, "reconciliation-incomplete"):
                production.reconcile(b, pass_id="failed")

    def test_two_passes_required(self):
        b = self.open(self.root)
        first = production.reconcile(b, pass_id="same")
        with self.assertRaisesRegex(custody.PersistenceError, "two-distinct"):
            production.accept_nonfinal(b, first, first, self.anchor(self.root, b))

    def test_unissued_read_only_receipts_refused(self):
        b = self.open(self.root)
        first = production.reconcile(b, pass_id="original")
        copied = production.ReadOnlyPass(first.reconstruction, first.observation, first.device_records,
                                        first.protocol_attempts, first.source_readings, "unchecked")
        with self.assertRaisesRegex(custody.PersistenceError, "two-distinct"):
            production.accept_nonfinal(b, first, copied, self.anchor(self.root, b))

    def test_synthetic_statistical_inputs_signed_attenuation_without_bootstrap(self):
        index = execution.nonfinal_schedule(trials=3)
        rows = []
        for p in index.attempts.values():
            b, a = p.to_dict()["block"], p.to_dict()["attempt"]
            condition, t, policy = b["condition"], b["attempt_index"], a["policy"]
            category = "C"
            if policy == recon.S and condition in ("op_rho000", "common_mode_op_rho000") and t == 0:
                category = "W"
            if policy == recon.S and condition == "op_rho050" and t < 2:
                category = "W"
            evaluated = None if policy == recon.T else analysis.evaluate_reconstruction(outcome="candidate_valid_format",
                candidate_credential=b"good" if category == "C" else b"bad!", enrollment_truth=b"good",
                effective_response=(0,)*64)
            rows.append(analysis.AttemptOutcome(p.config_sha256, p.plan_sha256, b["population_id"], b["device_id"],
                b["enrollment_id"], condition, t, b["trial_id"], policy, p.identity, a["execution_index"],
                evaluated, "success" if policy == recon.T else None))
        records = analysis.paired_records(rows)
        values = analysis.estimands(records)
        self.assertTrue(values)
        # The existing mathematical owner determines all denominator behavior.
        self.assertEqual(records[0].cells[0].benefit, 1/3)
        self.assertEqual(records[0].cells[1].benefit, 2/3)
        self.assertEqual(records[0].cells[2].benefit, 0)
        self.assertAlmostEqual(values["attenuation:op_rho050"], -1/3)
        self.assertAlmostEqual(values["attenuation:op_rho090"], 1/3)
        self.assertEqual(values["attenuation:op_rho000"], 0)

    def test_partial_study_cannot_claim_final_allocation(self):
        b = self.open(self.root)
        first = production.reconcile(b, pass_id="allocation")
        with self.assertRaisesRegex(custody.PersistenceError, "complete-final-study"):
            production.complete_study_contract(b.custodian.index, first.reconstruction.local_outcomes, final=True)
        for rows in (first.reconstruction.local_outcomes[:-1], first.reconstruction.local_outcomes + first.reconstruction.local_outcomes[:1]):
            with self.assertRaises(custody.PersistenceError):
                production.complete_study_contract(b.custodian.index, rows, final=False)

    def test_protected_no_overwrite_and_read_only_api(self):
        root = self.clone()
        b = self.open(root)
        with self.assertRaisesRegex(custody.PersistenceError, "read-only"):
            b.custodian.store_files.put("claims", "0"*64, {})
        store = custody.ProtectedStore(root / "protected", self.key, fixture_only=True, read_only=False)
        identity = next(iter(b.custodian.catalog))
        with self.assertRaises(FileExistsError):
            store.put("enrollments", identity, {})
        # The failed overwrite leaves a pending file: restore nothing in the
        # original fixture. This test uses only a copy below instead.

    def test_interrupted_protected_publication_stops_without_retrieval_retry(self):
        root, b = self.new_writer()
        actual = evidence._publish
        def interrupted(directory, name, raw, io):
            if "invocations" in directory.parts:
                (directory / (name + ".pending")).write_bytes(raw[:19])
                raise OSError("redacted")
            return actual(directory, name, raw, io)
        with patch.object(evidence, "_publish", side_effect=interrupted):
            with self.assertRaises(execution.ExecutionError):
                b.active.execute(b.bindings[0])
        self.assertTrue(tuple((root / "protected").rglob("*.pending")))
        with self.assertRaises(Exception):
            production.observe(b, terminal=True)
        with self.assertRaises(Exception):
            b.active.execute(b.bindings[0])

    def test_failed_start_has_no_custody_work(self):
        _, b = self.new_writer()
        with patch.object(b.active.journal, "append", side_effect=OSError("redacted")), \
             patch.object(b.custodian, "inputs_for") as inputs:
            with self.assertRaises(execution.ExecutionError):
                b.active.execute(b.bindings[0])
            inputs.assert_not_called()

    def test_failed_completion_preserves_started_and_protected_evidence(self):
        root, b = self.new_writer()
        actual = b.active.journal.append
        def append(identity, event, **kwargs):
            if event == "completed":
                raise OSError("redacted")
            return actual(identity, event, **kwargs)
        with patch.object(b.active.journal, "append", side_effect=append):
            with self.assertRaises(execution.ExecutionError):
                b.active.execute(b.bindings[0])
        self.assertEqual(len(self.rows(root)), 1)
        with self.assertRaises(Exception):
            production.observe(b, terminal=True)

    def test_resource_violation_stops_before_attempt(self):
        _, b = self.new_writer()
        with patch.object(b.active, "execute") as execute:
            with self.assertRaisesRegex(custody.PersistenceError, "resource-limit"):
                b.run(retain_checkpoint=lambda p: None, limits=production.ResourceLimits(max_attempts=1))
            execute.assert_not_called()

    def test_no_per_attempt_source_rehash_or_tree_scan(self):
        _, b = self.new_writer()
        b.resources(production.ResourceLimits())
        with patch.object(custody.SourceBoundary, "full", side_effect=AssertionError("full-scan")), \
             patch.object(Path, "rglob", side_effect=AssertionError("tree-scan")), \
             patch.object(execution, "source_snapshot", side_effect=AssertionError("41-file-rehash")):
            b.resources(production.ResourceLimits())
            b.active.execute(b.bindings[0])
            b.resources(production.ResourceLimits())

    def test_source_live_metadata_and_origin_contract(self):
        b = self.open(self.root)
        boundary = b.custodian.boundary
        with patch.object(boundary, "_stats", return_value={}):
            with self.assertRaisesRegex(custody.PersistenceError, "source-boundary"):
                boundary.live()
        with patch.object(boundary, "_imports", return_value={}):
            with self.assertRaisesRegex(custody.PersistenceError, "source-boundary"):
                boundary.live()

    def test_reference_and_helper_are_regenerated_not_only_redecoded(self):
        for target in ("reference", "helper"):
            with self.subTest(target=target):
                b = self.open(self.root)
                material = b.custodian.enrollment
                if target == "reference":
                    bits = tuple(v ^ int(i == 0) for i, v in enumerate(material.reference))
                    b.custodian.enrollment = replace(material, reference=bits)
                else:
                    bits = tuple(v ^ int(i == 0) for i, v in enumerate(material.helper.helper_bits))
                    b.custodian.enrollment = replace(material, helper=replace(material.helper, helper_bits=bits))
                with self.assertRaisesRegex(custody.PersistenceError, "regeneration-conflict"):
                    b.custodian.replay_provider().inputs_for(b.bindings[0])

    def test_unauthorized_release_refused(self):
        root = self.clone()
        b = self.open(root)
        p = b.bindings[0]
        record = production.read(root / "bundle/segments/000000/fixture-evidence-records" / (p.identity + ".json"))
        record["protocol"]["authorized_release_count"] = 2
        with self.assertRaises(execution.ExecutionError):
            execution.validate_protocol(p, record["source_record"], record["protocol"])

    def test_controlled_cdiw_persisted_and_regenerated(self):
        root, b = self.new_writer()
        # All six condition inputs need the complete schedule, not segment scope.
        with controlled_inputs(b.custodian):
            observations = []
            b.run(retain_checkpoint=observations.append, limits=production.ResourceLimits())
            readonly = self.open(root)
            result = production.reconcile(readonly, pass_id="controlled-cdiw")
        counts = Counter(o.reconstruction.category for o in result.reconstruction.local_outcomes if o.reconstruction)
        self.assertEqual(dict(counts), dict(C=6, D=1, I=1, W=4))
        self.assertEqual(result.protocol_attempts, 18)

    def test_termination_and_separate_read_only_recovery(self):
        root = Path(self.enterContext(tempfile.TemporaryDirectory(prefix="fixture-production-termination-")))
        # Fresh interpreters inherit neither sys.path edits nor patched guards.
        # Bootstrap both roles through the existing guarded regression context.
        tools = str(Path(__file__).resolve().parents[2] / "tools")
        bootstrap = """import sys
sys.path.insert(0, sys.argv[2])
from run_shared_noise_guarded_regressions_v1 import nonreserved_guard
with nonreserved_guard(regression=True):
    exec(sys.argv[3])
"""
        code = """import os,sys
from pathlib import Path
from puf_snn.experiments import shared_noise_final_production_v1 as p
r=Path(sys.argv[1]); b=p.prepare_nonfinal(r/'bundle',r/'protected',b'x'*32); b.begin()
b.active.guard.start(b.custodian.context,b.active._specs[b.bindings[0].identity])
os._exit(17)
"""
        result = subprocess.run([sys.executable, "-B", "-c", bootstrap, str(root), tools, code],
                                capture_output=True, timeout=60)
        self.assertEqual(result.returncode, 17)
        before = self.hashes(root)
        # A DIFFERENT interpreter inspects, reports unresolved work and never
        # resumes/retrieves. It exits successfully only for that safe refusal.
        check = """import sys
from pathlib import Path
from puf_snn.experiments import shared_noise_final_production_v1 as p
from puf_snn.experiments import shared_noise_final_evidence_v1 as e
r=Path(sys.argv[1]); b=p.open_bundle(r/'bundle',r/'protected',b'x'*32)
f=e.inspect_journal(r/'bundle/segments/000000',r/'bundle/segments/000000/fixture-evidence-journal')
assert len(f.unresolved_started)==1 and f.unknown_work_possible
try: p.reconcile(b,pass_id='interrupted-read-only')
except Exception: sys.exit(0)
sys.exit(9)
"""
        recovered = subprocess.run([sys.executable, "-B", "-c", bootstrap, str(root), tools, check],
                                   capture_output=True, timeout=60)
        self.assertEqual(recovered.returncode, 0, recovered.stderr.decode())
        self.assertEqual(before, self.hashes(root))


if __name__ == "__main__":
    unittest.main()

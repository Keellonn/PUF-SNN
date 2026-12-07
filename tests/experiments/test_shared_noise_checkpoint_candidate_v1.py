"""Real journal/record I/O, artificial completions; no acquisition or decoding."""
from contextlib import ExitStack
from dataclasses import asdict, replace
from hashlib import sha256
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

from puf_snn.experiments import shared_noise_checkpoint_candidate_v1 as candidate
from puf_snn.experiments import shared_noise_final_production_v1 as prod
from puf_snn.experiments import shared_noise_final_execution_v1 as execution
from puf_snn.experiments import shared_noise_final_evidence_v1 as ev
from puf_snn.experiments import shared_noise_final_plan_v1 as plan
from puf_snn.experiments import shared_noise_final_reconciliation_v1 as recon


class CheckpointCandidateTests(unittest.TestCase):
    def setUp(self):
        self.tmp = self.enterContext(tempfile.TemporaryDirectory(prefix="fixture-checkpoint-candidate-"))
        self.root = Path(self.tmp)
        (self.root/"segments").mkdir()
        (self.root/"run.json").write_bytes(b'{}')
        # Only isolated metadata; no manufacturing/enrollment/PUF/protocol work.
        self.index = execution.nonfinal_schedule()
        self.bindings = tuple(self.index.attempts.values())
        self.context = ev.JournalContext("fixture-candidate", "fixture-candidate", "fixture-source", "a"*64,
                                         self.index.config_sha256, self.index.plan_sha256, "fixture-run")
        source = SimpleNamespace(context=self.context, boundary=SimpleNamespace(full=Mock()), audit_enrollments=Mock())
        self.bundle = SimpleNamespace(root=self.root, metadata=dict(segment_attempts=3, snapshot={}),
            bindings=self.bindings, custodian=source, binding=lambda: dict(fixture="fixture-immutable-run-binding"))
        self.stack = self.enterContext(ExitStack())
        self.validation = self.stack.enter_context(patch.object(candidate, "validate_segment_records"))
        self.stack.enter_context(patch.object(candidate, "protected_range"))
        self.stack.enter_context(patch.object(prod, "protected_segment_identity", return_value="b"*64))
        self.stack.enter_context(patch.object(prod, "protected_coverage"))
        self.stack.enter_context(patch.object(prod, "verify_snapshot"))
        self.io, self.previous, self.ordinal = ev.Durability("fixture-process-only"), None, 0
        self.journal = None
        self.addCleanup(lambda: self.journal.close() if self.journal is not None else None)
        self.create()
        self.prefix = candidate.VerifiedPrefix(self.bundle)
        self.prefix.observe(terminal=False)

    def create(self):
        root = self.root/"segments"/f"{self.ordinal:06d}"
        root.mkdir()
        (root/"fixture-evidence-records").mkdir()
        bindings = self.bindings[self.ordinal*3:(self.ordinal+1)*3]
        specs = tuple(replace(ev.PlannedFixture.from_planned(p), execution_index=i) for i, p in enumerate(bindings))
        self.journal = ev.FixtureJournal.create(root, root/"fixture-evidence-journal", self.context, specs, durability=self.io.mode)
        self.descriptor = dict(ordinal=self.ordinal, offset=self.ordinal*3, previous=self.previous,
            bindings=[p.digest for p in bindings], header_sha256=sha256(ev.canonical(self.journal.header)).hexdigest())
        prod.publish(root, "segment.json", self.descriptor, self.io)

    def seal(self):
        root = self.root/"segments"/f"{self.ordinal:06d}"
        hashes = []
        for p in self.bindings[self.ordinal*3:(self.ordinal+1)*3]:
            raw = plan.canonical(dict(artificial_record=p.identity))
            self.journal.append(p.identity, "started")
            ev._publish(root/"fixture-evidence-records", p.identity+".json", raw, self.io)
            self.journal.append(p.identity, "completed", operations=recon.expected_operations(p.to_dict()["attempt"]["policy"]),
                                record_sha256=sha256(raw).hexdigest())
            hashes.append((p.identity, sha256(raw).hexdigest()))
        self.journal.close()
        receipt = dict(descriptor=self.descriptor, head=self.journal.previous, events=self.journal.sequence,
                       attempts=hashes, protected_manifest_id="b"*64)
        prod.publish(root, "receipt.json", receipt, self.io)
        self.previous = plan.object_digest(receipt)

    def next(self):
        self.ordinal += 1
        self.create()

    def test_complete_new_segment_and_terminal_scaling(self):
        for i in range(6):
            self.seal()
            observed = self.prefix.observe(terminal=i == 5)
            self.assertEqual(observed["checkpoint"], i+1)
            if i < 5:
                self.next()
        self.assertTrue(self.prefix.closed)
        self.assertEqual(self.prefix.segment_attempt_visits, 15+18)
        self.assertEqual(self.validation.call_count, 11)  # five new segments + six full terminal segments
        with self.assertRaises(ValueError):
            self.prefix.observe(terminal=True)

    def test_new_segment_tampering_stops_and_poisons(self):
        self.seal()
        path = next((self.root/"segments/000000/fixture-evidence-records").iterdir())
        path.write_bytes(b'{"altered":true}')
        with self.assertRaises(ValueError):
            self.prefix.observe(terminal=False)
        self.assertTrue(self.prefix.poisoned)

    def test_historical_tampering_delayed_until_terminal(self):
        self.seal(); self.prefix.observe(terminal=False); self.next()
        historical = next((self.root/"segments/000000/fixture-evidence-records").iterdir())
        historical.write_bytes(b'{"historical":true}')
        # Next checkpoint checks only segment 1; final full observation must refuse.
        self.seal(); self.prefix.observe(terminal=False); self.next()
        for i in range(2, 6):
            self.seal()
            if i == 5:
                with self.assertRaises(ValueError):
                    self.prefix.observe(terminal=True)
            else:
                self.prefix.observe(terminal=False); self.next()

    def test_foreign_reordered_missing_segment_refusal(self):
        self.seal()
        (self.root/"segments/000000").rename(self.root/"segments/000001")
        with self.assertRaises(ValueError):
            self.prefix.observe(terminal=False)

    def test_duplicate_checkpoint_and_state_loss_refused(self):
        self.seal(); self.prefix.observe(terminal=False)
        with self.assertRaises(ValueError):
            self.prefix.observe(terminal=False)
        replacement = candidate.VerifiedPrefix(self.bundle)
        with self.assertRaisesRegex(ValueError, "fresh-retention"):
            replacement.observe(terminal=False)

    def test_live_owner_requires_exact_sequence_and_independent_observation(self):
        retention = Mock()
        owner = candidate.LiveRetention(self.bundle, retention)
        with self.assertRaisesRegex(ValueError, "contiguous-sequence"):
            owner.retain(dict(checkpoint=1, terminal=False))
        retention.retain.assert_not_called()
        with self.assertRaisesRegex(ValueError, "owner-stopped"):
            owner.retain(dict(checkpoint=0, terminal=False))

"""Real temporary journal I/O, artificial callbacks only; no scientific work."""
from contextlib import ExitStack
from dataclasses import asdict, replace
from hashlib import sha256
import os
from pathlib import Path
import tempfile
from threading import Thread
import unittest
from unittest.mock import Mock, patch

from puf_snn.experiments import shared_noise_final_incremental_guard_v1 as inc
from puf_snn.experiments import shared_noise_final_controller_v1 as old
from puf_snn.experiments import shared_noise_final_evidence_v1 as ev
from puf_snn.experiments import shared_noise_final_plan_v1 as plan
from puf_snn.experiments import shared_noise_final_reconciliation_v1 as recon
from puf_snn.experiments import shared_noise_final_measurement_v1 as measurement
from puf_snn.experiments import shared_noise_final_analysis_v1 as analysis
from puf_snn.auth import credential_verifier, session


def h(value):
    return sha256(value.encode("ascii")).hexdigest()


CONTEXT = ev.JournalContext("fixture-incremental", "fixture-incremental-v1", "fixture-source-v1",
    h("source"), h("config"), h("plan"), "fixture-incremental-run")


def attempts(n=3):
    return tuple(ev.PlannedFixture(h(f"fixture-attempt-{i}"), i, h(f"fixture-binding-{i}"),
        h(f"fixture-trial-{i//3}"), "fixture-population", "fixture-device", "fixture-enrollment",
        plan.POLICIES[i%3]) for i in range(n))


class IncrementalTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix="fixture-incremental-tests-")
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.journals, self.guards = [], []
        self.addCleanup(self.dispose)
        stack = self.enterContext(ExitStack())
        self.forbidden = []
        for obj, name in ((plan, "compile_plan"), (plan, "study_seed"), (plan.StudyConfig, "load"),
                (plan, "Random"), (plan.noise, "derive_seed"), (plan.noise, "Random"),
                (plan.noise, "measure_indexed"), (plan.noise, "CorrelatedResponseReader"),
                (measurement, "acquire_measurement"), (measurement.acquisition, "acquire_response"),
                (recon, "reconstruct"), (recon, "reconcile_ledger"), (analysis, "analyze_final"),
                (analysis, "bootstrap"), (ev, "obtain_protected_inputs"),
                (credential_verifier.CredentialAdmissionService, "authorize"),
                (session.Sender, "begin_attempt"), (session.Verifier, "begin_session")):
            self.forbidden.append(stack.enter_context(patch.object(obj, name,
                side_effect=AssertionError("forbidden-scientific-operation"))))

    def tearDown(self):
        for forbidden in self.forbidden:
            forbidden.assert_not_called()

    def dispose(self):
        for guard in self.guards:
            guard.close()
        for journal in self.journals:
            journal.close()

    def create(self, n=3, *, guard=True):
        planned = attempts(n)
        path = self.root / f"fixture-evidence-case-{len(self.journals)}"
        journal = ev.FixtureJournal.create(self.root, path, CONTEXT, planned,
                                          durability="fixture-process-only")
        self.journals.append(journal)
        if not guard:
            return journal, planned
        result = inc.IncrementalGuard(journal, CONTEXT, planned)
        self.guards.append(result)
        return result, planned

    def execute(self, guard, attempt, callback=None, context=CONTEXT):
        return inc.execute_fixture(guard, context, attempt,
            Mock(return_value=old.ArtificialResult(7)) if callback is None else callback)

    def inspect(self, guard):
        return ev.inspect_journal(self.root, guard.journal.directory)

    def blocked(self, guard, attempt):
        callback = Mock(return_value=old.ArtificialResult(7))
        with self.assertRaises((inc.GuardError, old.ControllerError, ev.EvidenceError, OSError)):
            self.execute(guard, attempt, callback)
        callback.assert_not_called()
        self.assertTrue(guard.stopped)

    def test_complete_and_identical_to_original_journal_bytes(self):
        guard, planned = self.create(18)
        journal, original = self.create(18, guard=False)
        for a, b in zip(planned, original):
            self.assertEqual(self.execute(guard, a), old.execute_fixture(journal, CONTEXT, b,
                lambda: old.ArtificialResult(7)))
        found = guard.finish()
        journal.close()
        other = ev.inspect_journal(self.root, journal.directory)
        self.assertEqual(found, other)
        self.assertEqual(len(found.events), 36)
        self.assertFalse(found.requires_stop)
        self.assertEqual(found.planned_unstarted, ())
        for sequence, event in enumerate(map(ev._json, found.events), 1):
            self.assertEqual(event["sequence"], sequence)
            previous = found.events[sequence-2] if sequence > 1 else found.header
            self.assertEqual(event["previous_event_sha256"],
                ev._json(previous)["event_sha256"] if sequence > 1 else sha256(previous).hexdigest())
        self.assertEqual(ev._json(found.header)["durability_mode"], "fixture-process-only")
        self.assertFalse(ev._json(found.header)["power_loss_safety_established"])
        self.blocked(guard, planned[-1])

    def test_start_publication_all_barriers_return_before_callback(self):
        guard, planned = self.create()
        order = []
        real = guard.journal.io.sync_directory
        def sync(path):
            real(path)
            order.append("barrier")
        def callback():
            self.assertEqual(order, ["barrier", "barrier"])
            self.assertEqual(ev._json(self.inspect(guard).events[-1])["event_type"], "started")
            self.assertFalse(list(guard.journal.directory.glob("*.pending")))
            order.append("callback")
            return old.ArtificialResult(7)
        with patch.object(guard.journal.io, "sync_directory", side_effect=sync):
            self.execute(guard, planned[0], callback)
        self.assertEqual(order, ["barrier", "barrier", "callback", "barrier", "barrier"])

    def test_duplicate_out_of_order_foreign_and_binding_conflicts_stop(self):
        for kind in ("duplicate", "order", "foreign", "binding", "index", "context"):
            with self.subTest(kind=kind):
                guard, planned = self.create()
                a, context = planned[0], CONTEXT
                if kind == "duplicate":
                    self.execute(guard, a)
                elif kind == "order":
                    a = planned[1]
                elif kind == "foreign":
                    a = replace(a, policy_attempt_id=h("foreign"))
                elif kind == "binding":
                    a = replace(a, binding_sha256=h("foreign"))
                elif kind == "index":
                    a = replace(a, execution_index=1)
                else:
                    context = replace(CONTEXT, plan_sha256=h("foreign"))
                cb = Mock(return_value=old.ArtificialResult(7))
                with self.assertRaises(inc.GuardError):
                    self.execute(guard, a, cb, context)
                cb.assert_not_called()
                self.blocked(guard, planned[0])

    def test_stale_or_conflicting_writer_state(self):
        mutations = (lambda j: setattr(j, "sequence", 4), lambda j: setattr(j, "previous", h("wrong")),
            lambda j: setattr(j, "last_raw", b"wrong"), lambda j: setattr(j, "states", {}),
            lambda j: j.header.update(fixture_only=False),
            lambda j: j.header["context"].update(config_sha256=h("wrong")),
            lambda j: j.attempts[attempts()[0].policy_attempt_id].update(binding_sha256=h("wrong")),
            lambda j: j.states.update({"foreign": "completed"}))
        for mutate in mutations:
            with self.subTest(mutate=mutate):
                guard, planned = self.create()
                mutate(guard.journal)
                self.blocked(guard, planned[0])

    def test_lease_content_or_identity_mismatch(self):
        for kind in ("content", "replacement"):
            guard, planned = self.create()
            lease = guard.journal.directory/"writer.lock"
            if kind == "content":
                lease.write_bytes(b"not-the-owner")
            else:
                # Closing the test handle permits a replacement on Windows;
                # continuity must still fail on the captured file identity.
                os.close(guard._lease_fd)
                guard._lease_fd = os.open(lease, os.O_RDONLY)
                try:
                    lease.unlink()
                    lease.write_bytes(b"fixture-writer-active")
                except PermissionError:
                    lease.write_bytes(b"not-the-owner")
            self.blocked(guard, planned[0])

    def test_owner_claim_and_thread_mismatch(self):
        guard, planned = self.create()
        with self.assertRaisesRegex(inc.GuardError, "already-claimed"):
            inc.IncrementalGuard(guard.journal, CONTEXT, planned)
        failures = []
        def other_thread():
            try:
                guard.start(CONTEXT, planned[0])
            except inc.GuardError as error:
                failures.append(str(error))
        thread = Thread(target=other_thread)
        thread.start()
        thread.join()
        self.assertEqual(failures, ["writer-ownership-conflict"])
        self.blocked(guard, planned[0])

    def test_incorrect_current_tail_content(self):
        guard, planned = self.create()
        self.execute(guard, planned[0])
        path = guard.journal.directory/"000000000002.event.json"
        path.write_bytes(path.read_bytes().replace(b'"completed"', b'"corrupted"'))
        self.blocked(guard, planned[1])

    def test_unexpected_publication_residue_and_missing_event_indices(self):
        for kind in ("future", "pending", "arbitrary", "missing", "conflict"):
            with self.subTest(kind=kind):
                guard, planned = self.create()
                self.execute(guard, planned[0])
                directory = guard.journal.directory
                if kind == "missing":
                    (directory/"000000000001.event.json").unlink()
                else:
                    name = {"future":"000000000099.event.json", "pending":"orphan.pending",
                            "arbitrary":"unexpected", "conflict":"000000000003.event.json"}[kind]
                    (directory/name).write_bytes(b"artificial")
                self.blocked(guard, planned[1])

    def test_unexpected_publication_during_callback_stops_completion(self):
        guard, planned = self.create()
        def callback():
            (guard.journal.directory/"000000000099.event.json").write_bytes(b"artificial")
            return old.ArtificialResult(7)
        with self.assertRaises(inc.GuardError):
            self.execute(guard, planned[0], callback)
        self.assertEqual(guard.journal.sequence, 1)
        self.assertTrue(self.inspect(guard).unresolved_started)

    def test_start_and_completion_publication_failures(self):
        for phase in ("start", "completion"):
            for boundary in ("write", "sync_file", "publish", "sync_directory"):
                with self.subTest(phase=phase, boundary=boundary):
                    guard, planned = self.create()
                    cb = Mock(return_value=old.ArtificialResult(7))
                    real_publish = ev._publish
                    sequence = 1 if phase == "start" else 2
                    def fail(directory, name, raw, io):
                        if name == f"{sequence:012d}.event.json":
                            with patch.object(io, boundary, side_effect=OSError("private-data")):
                                return real_publish(directory, name, raw, io)
                        return real_publish(directory, name, raw, io)
                    with patch.object(ev, "_publish", side_effect=fail), self.assertRaises(old.ControllerError):
                        self.execute(guard, planned[0], cb)
                    self.assertEqual(cb.call_count, int(phase == "completion"))
                    self.assertTrue(guard.journal.poisoned)
                    self.blocked(guard, planned[0])

    def test_partial_write_and_publication_interruptions(self):
        for phase in ("start", "completion"):
            for interrupt in (False, True):
                guard, planned = self.create()
                sequence = 1 if phase == "start" else 2
                real_write = guard.journal.io.write
                writes = 0
                def partial(fd, raw):
                    nonlocal writes
                    if guard.journal.sequence + 1 == sequence:
                        writes += 1
                        if writes == 1:
                            return real_write(fd, raw[:7])
                        if interrupt:
                            raise KeyboardInterrupt()
                        return 0
                    return real_write(fd, raw)
                cb = Mock(return_value=old.ArtificialResult(7))
                with patch.object(guard.journal.io, "write", side_effect=partial):
                    with self.assertRaises(KeyboardInterrupt if interrupt else old.ControllerError):
                        self.execute(guard, planned[0], cb)
                path = guard.journal.directory/f"{sequence:012d}.event.json.pending"
                self.assertEqual(path.stat().st_size, 7)
                self.assertEqual(cb.call_count, int(phase == "completion"))
                self.blocked(guard, planned[0])

    def test_terminal_fault_and_bad_result_are_not_success(self):
        for value in (RuntimeError("private"), ArithmeticError(), MemoryError(), KeyboardInterrupt(),
                      old.ArtificialResult(True), b"private"):
            guard, planned = self.create()
            callback = Mock(side_effect=value) if isinstance(value, BaseException) else Mock(return_value=value)
            with self.assertRaises(KeyboardInterrupt if isinstance(value, KeyboardInterrupt) else old.ControllerError):
                self.execute(guard, planned[0], callback)
            self.assertEqual(callback.call_count, 1)
            found = self.inspect(guard)
            self.assertEqual(found.faulted, (planned[0].policy_attempt_id,))
            self.assertNotIn(b"private", b"".join(found.events))
            self.blocked(guard, planned[1])

    def test_attach_rejects_unresolved_fault_closed_poisoned_and_residue(self):
        for kind in ("unresolved", "fault", "closed", "poisoned", "pending", "tail"):
            journal, planned = self.create(guard=False)
            if kind in ("unresolved", "fault", "tail"):
                journal.append(planned[0].policy_attempt_id, "started")
            if kind == "fault":
                journal.append(planned[0].policy_attempt_id, "fault", fault_code="infrastructure")
            elif kind == "closed":
                journal.close()
            elif kind == "poisoned":
                journal.poisoned = True
            elif kind == "pending":
                (journal.directory/"orphan.pending").write_bytes(b"partial")
            elif kind == "tail":
                journal.last_raw = b"stale"
            with self.assertRaises((inc.GuardError, ev.EvidenceError)):
                inc.IncrementalGuard(journal, CONTEXT, planned)

    def test_one_initial_validation_of_same_live_completed_prefix(self):
        journal, planned = self.create(guard=False)
        old.execute_fixture(journal, CONTEXT, planned[0], lambda: old.ArtificialResult(7))
        with patch.object(ev, "inspect_journal", wraps=ev.inspect_journal) as scan:
            guard = inc.IncrementalGuard(journal, CONTEXT, planned)
            self.guards.append(guard)
            self.assertEqual(scan.call_count, 1)
            for a in planned[1:]:
                self.execute(guard, a)
            self.assertEqual(scan.call_count, 1)
            guard.finish()
            self.assertEqual(scan.call_count, 3)

    def test_older_in_place_rewrite_is_a_full_inspection_boundary(self):
        guard, planned = self.create()
        self.execute(guard, planned[0])
        path = guard.journal.directory/"000000000001.event.json"
        raw = path.read_bytes()
        path.write_bytes(raw.replace(b'"sequence":1', b'"sequence":9'))
        # No namespace change, and the current tail (event 2) is still exact.
        self.execute(guard, planned[1])
        self.assertTrue(self.inspect(guard).requires_stop)
        with self.assertRaisesRegex(inc.GuardError, "full-inspection-failed"):
            guard.checkpoint()
        self.blocked(guard, planned[2])

    def test_self_consistent_rewrite_cannot_replace_this_execution(self):
        guard, planned = self.create()
        self.execute(guard, planned[0])
        # The inspector alone accepts a fully rehashed metadata forgery. The
        # retained original event bytes/tail must not accept it as this execution.
        previous = sha256((guard.journal.directory/"journal.json").read_bytes()).hexdigest()
        for seq in (1, 2):
            path = guard.journal.directory/f"{seq:012d}.event.json"
            event = ev._json(path.read_bytes())
            if seq == 2:
                event["record_sha256"] = h("forged")
            event["previous_event_sha256"] = previous
            event["event_sha256"] = ev.digest({k:v for k,v in event.items() if k != "event_sha256"})
            previous = event["event_sha256"]
            path.write_bytes(ev.canonical(event))
        self.assertEqual(self.inspect(guard).issues, ("unclean-or-active-writer",))
        with self.assertRaises(inc.GuardError):
            guard.checkpoint()

    def test_completion_requires_full_coverage_and_full_prefix_verification(self):
        guard, planned = self.create()
        self.execute(guard, planned[0])
        with self.assertRaisesRegex(inc.GuardError, "scope-incomplete"):
            guard.finish()
        self.assertFalse(guard.finished)
        other, planned = self.create()
        for a in planned:
            self.execute(other, a)
        path = other.journal.directory/"000000000001.event.json"
        path.write_bytes(b"tampered")
        with self.assertRaises(inc.GuardError):
            other.finish()
        self.assertFalse(other.finished)

    def test_closed_poisoned_and_abandoned_guard_cannot_continue(self):
        for state in ("closed", "poisoned", "abandoned"):
            guard, planned = self.create()
            if state == "closed":
                # The held ownership descriptor also prevents deleting the
                # lease behind the guard on Windows. finish() releases it only
                # after comprehensive validation, then closes the journal.
                if os.name == "nt":
                    with self.assertRaises(PermissionError):
                        guard.journal.close()
                else:
                    guard.journal.close()
            elif state == "poisoned":
                guard.journal.poisoned = True
            else:
                guard.close()
            self.blocked(guard, planned[0])
            with self.assertRaises(inc.GuardError):
                inc.IncrementalGuard(guard.journal, CONTEXT, planned)

    def test_application_read_count_is_linear_without_history_inspections(self):
        for n in (3, 9, 18):
            guard, planned = self.create(n)
            with patch.object(ev, "inspect_journal", side_effect=AssertionError("history-rescan")), \
                 patch.object(ev, "_read", wraps=ev._read) as reads:
                for a in planned:
                    self.execute(guard, a)
                self.assertEqual(reads.call_count, 8*n-2)
            guard.finish()

    def test_unavailable_or_lost_native_monitor_fails_closed(self):
        journal, planned = self.create(guard=False)
        with patch.object(inc, "_NamespaceWatch", side_effect=inc.GuardError("unavailable")):
            with self.assertRaises(inc.GuardError):
                inc.IncrementalGuard(journal, CONTEXT, planned)
        guard, planned = self.create()
        guard._watch.close()
        self.blocked(guard, planned[0])

    def test_existing_evidence_file_cannot_replace_callback_or_completion(self):
        guard, planned = self.create()
        records = self.root/"fixture-evidence-records"
        records.mkdir()
        existing = records/(planned[0].policy_attempt_id+".json")
        existing.write_bytes(b'{"artificial":"preexisting-not-proof"}')
        callback = Mock(return_value=old.ArtificialResult(7))
        self.execute(guard, planned[0], callback)
        callback.assert_called_once_with()
        self.assertEqual(existing.read_bytes(), b'{"artificial":"preexisting-not-proof"}')
        self.assertEqual(guard.journal.sequence, 2)


class MetadataCompatibilityTests(unittest.TestCase):
    def test_existing_task10_bindings_round_trip_without_source_or_protocol_work(self):
        from puf_snn.experiments import shared_noise_final_nonfinal_integration_v1 as task10
        derive = plan.noise.derive_seed
        forbidden = []
        with ExitStack() as stack, tempfile.TemporaryDirectory(prefix="fixture-guard-compat-") as tmp:
            for obj, name in ((task10, "FixtureCustodian"), (task10, "_device"), (task10, "_enrollment"),
                    (task10, "reconstruct"), (recon, "reconstruct"), (plan.noise, "measure_indexed"),
                    (plan, "compile_plan"), (plan, "study_seed"), (plan.StudyConfig, "load"),
                    (analysis, "bootstrap"), (analysis, "analyze_final"),
                    (credential_verifier.CredentialAdmissionService, "authorize"),
                    (session.Sender, "begin_attempt"), (session.Verifier, "begin_session")):
                forbidden.append(stack.enter_context(patch.object(obj, name,
                    side_effect=AssertionError("forbidden-source-or-final-operation"))))
            def isolated(identity, *args, **kwargs):
                self.assertEqual((identity.master_seed, identity.population_id, identity.device_id),
                                 (task10.MASTER, task10.POPULATION, task10.DEVICE))
                self.assertTrue(identity.noise_domain_id.startswith(task10.VERSION+":"))
                return derive(identity, *args, **kwargs)
            stack.enter_context(patch.object(plan.noise, "derive_seed", side_effect=isolated))
            bindings = task10.fixture_schedule()  # Metadata ONLY, fixed fixture domains.
            snapshots = tuple(b.to_dict() for b in bindings)
            planned = tuple(ev.PlannedFixture.from_planned(b) for b in bindings)
            context = ev.JournalContext(task10.VERSION, task10.VERSION, task10.VERSION,
                task10.SOURCE, task10.CONFIG, bindings[0].plan_sha256, "fixture-guard-compat")
            journal = ev.FixtureJournal.create(Path(tmp), Path(tmp)/"fixture-evidence-journal",
                context, planned, durability="fixture-process-only")
            guard = inc.IncrementalGuard(journal, context, planned)
            try:
                for attempt in planned:
                    inc.execute_fixture(guard, context, attempt, lambda: old.ArtificialResult(7))
                found = guard.finish()
                self.assertEqual(tuple(b.to_dict() for b in bindings), snapshots)
                self.assertEqual({s["block"]["condition"] for s in snapshots}, {c[0] for c in plan.CONDITIONS})
                self.assertEqual([ev._json(raw)["binding_sha256"] for raw in found.events[1::2]],
                                 [b.digest for b in bindings])
                self.assertEqual(len(recon.ScheduleIndex(bindings).attempts), 18)
            finally:
                guard.close()
                journal.close()
            for boundary in forbidden:
                boundary.assert_not_called()


if __name__ == "__main__":
    unittest.main()

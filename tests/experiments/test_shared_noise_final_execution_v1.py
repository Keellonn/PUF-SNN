"""Bounded source-to-protocol integration; no reserved execution or bootstrap.

Positive paths use the actual simulator, BCH, independent verifier, admission,
wire protocol and release gate. Delegating spies observe actual operations.
Mocks only introduce named fault boundaries or forbid out-of-scope work.
"""

from contextlib import ExitStack
from dataclasses import replace
from hashlib import sha256
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock, patch

from puf_snn import pipeline_v2
from puf_snn.auth import session as wire
from puf_snn.auth.credential_verifier import CredentialAdmissionResult, CredentialAdmissionService
from puf_snn.auth.sender import Sender
from puf_snn.auth.verifier import VerificationResult, Verifier
from puf_snn.experiments import shared_noise_final_execution_v1 as execution
from puf_snn.experiments import shared_noise_final_nonfinal_integration_v1 as fixture
from puf_snn.experiments import shared_noise_final_evidence_v1 as evidence
from puf_snn.experiments import shared_noise_final_incremental_guard_v1 as incremental
from puf_snn.experiments import shared_noise_final_controller_v1 as old_controller
from puf_snn.experiments import shared_noise_final_plan_v1 as planning
from puf_snn.experiments import shared_noise_final_analysis_v1 as analysis
from puf_snn.experiments import shared_noise_final_reconciliation_v1 as recon
from puf_snn.experiments import correlated_noise_v1 as noise
from puf_snn.puf import acquisition
from puf_snn.reconstruction import BCHCodec
from test_shared_noise_final_nonfinal_integration_v1 import controlled_inputs


class ExecutionTests(unittest.TestCase):
    def setUp(self):
        self.stack = self.enterContext(ExitStack())
        self.forbidden = []
        for owner, name in ((planning, "compile_plan"), (planning, "study_seed"),
                (planning, "_identity"), (planning, "_enrollment"), (planning.StudyConfig, "load"),
                (analysis, "analyze_final"), (analysis, "bootstrap"), (analysis, "Random"),
                (old_controller, "execute_fixture"), (old_controller, "_active_fixture"),
                (fixture.NonfinalController, "execute"), (evidence.Inspection, "local_checkpoint")):
            self.forbidden.append(self.stack.enter_context(patch.object(owner, name,
                side_effect=AssertionError("forbidden-reserved-or-old-controller-boundary"))))
        original_seed = noise.derive_seed
        def isolated(identity, domain, reading_index=None):
            self.assertEqual((identity.master_seed, identity.population_id, identity.device_id),
                (fixture.MASTER, fixture.POPULATION, fixture.DEVICE))
            self.assertTrue(identity.noise_domain_id.startswith(fixture.VERSION + ":"))
            return original_seed(identity, domain, reading_index)
        self.stack.enter_context(patch.object(noise, "derive_seed", side_effect=isolated))
        original_open = Path.open
        def guarded_open(path, *args, **kwargs):
            self.assertFalse(any(p in ("results", "sim_results") for p in path.parts))
            self.assertNotEqual(path, planning.CONFIG_PATH)
            return original_open(path, *args, **kwargs)
        self.stack.enter_context(patch.object(Path, "open", guarded_open))

    def tearDown(self):
        for forbidden in self.forbidden:
            forbidden.assert_not_called()

    def create(self, schedule=None):
        temporary = tempfile.TemporaryDirectory(prefix="fixture-auth-execution-test-")
        self.addCleanup(temporary.cleanup)
        custodian = execution.ExecutionCustodian(schedule)
        controller = execution.ExecutionController(Path(temporary.name), custodian, durability="fixture-process-only")
        self.addCleanup(controller.close)
        return controller

    def finish(self, c):
        c.run()
        c.finish()
        return c

    def record(self, c, index=0):
        return evidence._json((c.records / (c.bindings[index].identity + ".json")).read_bytes())

    def events(self, c):
        return tuple(map(evidence._json, evidence.inspect_journal(c.journal.root, c.journal.directory).events))

    def stopped(self, c):
        self.assertTrue(c.stopped)
        with patch.object(noise, "measure_indexed") as reads, \
             patch.object(pipeline_v2, "reconstruct") as decodes, \
             patch.object(c.custodian, "inputs_for") as custody:
            with self.assertRaises(execution.ExecutionError):
                c.execute(c.bindings[0])
            reads.assert_not_called()
            decodes.assert_not_called()
            custody.assert_not_called()
        with self.assertRaises(execution.ExecutionError):
            c.reconcile()

    def test_start_before_custody_acquisition_reconstruction_and_authentication(self):
        c = self.create()
        order = []
        append = c.journal.append
        def publish(identity, kind, **metadata):
            result = append(identity, kind, **metadata)
            if kind == "started":
                order.append("started-return")
            if kind == "completed":
                self.assertEqual(order[-1], "evidence-return")
                order.append("completed-return")
            return result
        def observe(name, actual):
            def call(*args, **kwargs):
                self.assertEqual(c.journal.states[c.bindings[0].identity], "started")
                self.assertIn("started-return", order)
                order.append(name)
                return actual(*args, **kwargs)
            return call
        publication = evidence._publish
        def evidence_publish(directory, name, raw, io):
            result = publication(directory, name, raw, io)
            if directory == c.records:
                order.append("evidence-return")
            return result
        with patch.object(c.journal, "append", side_effect=publish), \
             patch.object(c.custodian, "inputs_for", side_effect=observe("custody", c.custodian.inputs_for)), \
             patch.object(noise, "measure_indexed", side_effect=observe("measurement", noise.measure_indexed)), \
             patch.object(pipeline_v2, "reconstruct", side_effect=observe("reconstruction", pipeline_v2.reconstruct)), \
             patch.object(execution, "_fresh_pipeline", side_effect=observe("endpoints", execution._fresh_pipeline)), \
             patch.object(evidence, "_publish", side_effect=evidence_publish):
            c.execute(c.bindings[0])
        self.assertEqual(order, ["started-return", "custody", "endpoints", "measurement", "reconstruction",
                                 "evidence-return", "completed-return"])

    def test_session_audit_binds_scheduled_device_instead_of_fixture_constant(self):
        from types import SimpleNamespace
        c = self.create()
        c.execute(c.bindings[0])
        record = self.record(c)
        planned = c.bindings[0]
        obj = planned.to_dict()
        alternate = "fixture-isolated-other-device"
        obj["block"]["device_id"] = alternate
        projected = SimpleNamespace(identity=planned.identity, config_sha256=planned.config_sha256,
                                    digest=planned.digest, to_dict=lambda: obj)
        for origin in ("sender_audit", "receiver_audit"):
            for audit in record["protocol"][origin]:
                if audit.get("device_id") == fixture.DEVICE:
                    audit["device_id"] = alternate
        execution.validate_protocol(projected, record["source_record"], record["protocol"])
        accepted = next(a for a in record["protocol"]["receiver_audit"]
                        if a["event_type"] == "session_establishment" and a["decision"] == "accept")
        accepted["device_id"] = fixture.DEVICE
        with self.assertRaisesRegex(execution.ExecutionError, "session-audit-binding"):
            execution.validate_protocol(projected, record["source_record"], record["protocol"])

    def test_full_18_actual_operations_sessions_windows_and_two_read_only_passes(self):
        c = self.create()
        decode, store_type = BCHCodec.decode, type(c.custodian.store)
        lookup, verify = store_type.get_credential, CredentialAdmissionService.verify
        with patch.object(noise, "measure_indexed", wraps=noise.measure_indexed) as reads, \
             patch.object(acquisition, "majority_vote3", wraps=acquisition.majority_vote3) as votes, \
             patch.object(BCHCodec, "decode", autospec=True, side_effect=decode) as decodes, \
             patch.object(store_type, "get_credential", autospec=True, side_effect=lookup) as retrievals, \
             patch.object(CredentialAdmissionService, "verify", autospec=True, side_effect=verify) as verifications:
            self.finish(c)
        self.assertEqual((reads.call_count, votes.call_count, decodes.call_count, retrievals.call_count), (24, 6, 12, 6))
        self.assertEqual(verifications.call_count, 18)
        all_records = [self.record(c, i) for i in range(18)]
        self.assertEqual(len(self.events(c)), 36)
        self.assertEqual(c.schedule_lookups, 18)
        sids = set()
        for i, record in enumerate(all_records):
            row, p = record["source_record"], record["protocol"]
            self.assertEqual(row["operations"], recon.expected_operations(c.bindings[i].to_dict()["attempt"]["policy"]))
            self.assertEqual(p["verification_outcomes"], ["verified"])
            self.assertEqual(p["receiver_admission"], "authorized")
            self.assertTrue(p["establishment"]["session_active"])
            self.assertEqual(p["window"]["decision"], "accept")
            self.assertEqual(p["release_count"], 1)
            self.assertEqual(p["sender_kdf_count"], 1)
            self.assertEqual(p["receiver_kdf_count"], 1)
            self.assertEqual(p["trained_inference_calls"], 0)
            self.assertEqual(row["downstream"]["inference_calls"], 0)
            sid = next(a["session_id"] for a in p["receiver_audit"] if a["event_type"] == "window")
            self.assertNotIn(sid, sids)
            sids.add(sid)
        for condition in range(6):
            s, m, t = [r["source_record"] for r in all_records[3*condition:3*condition+3]]
            self.assertEqual(s["readings"][0], m["readings"][0])
            bits = tuple(tuple(r["response"]) for r in m["readings"])
            self.assertEqual(m["effective_response"], list(acquisition.majority_vote3(bits)))
            self.assertEqual(t["readings"], [])
            self.assertIsNone(t["decoder"])
            if condition == 3:
                self.assertEqual(bits, (bits[0],)*3)
                self.assertEqual(s["decoder"], m["decoder"])
        for policy in (0, 1):
            self.assertEqual(all_records[policy]["source_record"]["readings"], all_records[15+policy]["source_record"]["readings"])
        before = {path: path.read_bytes() for d in (c.records, c.journal.directory) for path in d.iterdir()}
        with patch.object(store_type, "get_credential", side_effect=AssertionError("relookup")), \
             patch.object(Sender, "begin_attempt", side_effect=AssertionError("rehandshake")), \
             patch.object(Sender, "begin_stored_attempt", side_effect=AssertionError("rehandshake")), \
             patch.object(noise, "measure_indexed", wraps=noise.measure_indexed) as replay_reads, \
             patch.object(BCHCodec, "decode", autospec=True, side_effect=decode) as replay_decodes:
            first, second = c.reconcile(), c.reconcile()
        self.assertEqual((replay_reads.call_count, replay_decodes.call_count), (48, 26))
        self.assertEqual((first.protocol_attempts, first.source_readings), (18, 24))
        self.assertTrue(execution.compare_passes(first, second)["consistent"])
        self.assertEqual(before, {path: path.read_bytes() for path in before})
        self.assertTrue(c.guard.finished)
        self.assertFalse(c.journal.header["power_loss_safety_established"])
        with self.assertRaises(recon.ReconciliationError):
            first.reconstruction.analysis_handoff()

    def test_controlled_actual_c_d_i_w_with_corresponding_authentication(self):
        c = self.create()
        with controlled_inputs(c.custodian):
            self.finish(c)
            first, second = c.reconcile(), c.reconcile()
        self.assertTrue(execution.compare_passes(first, second)["consistent"])
        counts = dict.fromkeys("CDIW", 0)
        sessions = 0
        for i in range(18):
            record = self.record(c, i)
            category, protocol = record["reconstruction_category"], record["protocol"]
            if category:
                counts[category] += 1
            if category in ("D", "I"):
                self.assertEqual(protocol["verification_outcomes"], [])
                self.assertEqual(protocol["sender_kdf_count"], 0)
            elif category == "W":
                self.assertEqual(protocol["verification_outcomes"], ["credential_mismatch"])
                self.assertEqual(protocol["receiver_admission"], "not_invoked")
                self.assertEqual(protocol["sender_kdf_count"], 0)
                self.assertEqual(protocol["receiver_kdf_count"], 0)
            else:
                self.assertEqual(protocol["verification_outcomes"], ["verified"])
            expected = int(category in (None, "C"))
            self.assertEqual(protocol["release_count"], expected)
            self.assertEqual(protocol["establishment"]["session_active"], bool(expected))
            sessions += expected
        self.assertEqual(counts, dict(C=6, D=1, I=1, W=4))
        self.assertEqual(sessions, 12)

    def test_external_validated_36_attempt_schedule_and_reordered_policy_blocks(self):
        original = execution.nonfinal_schedule(2)
        ordered = sorted(original.attempts.values(), key=lambda p: p.to_dict()["attempt"]["execution_index"])
        blocks = []
        for k in range(0, 36, 3):
            b = ordered[k].to_dict()["block"]
            b["policy_order"] = list(reversed(planning.POLICIES))
            b["attempts"] = [planning._attempt(b, p, k+i) for i, p in enumerate(b["policy_order"])]
            blocks.append(b)
        digest = planning.object_digest(dict(isolated_external_blocks=blocks))
        supplied = recon.ScheduleIndex(p for b in blocks for p in recon.block_bindings(original.config_sha256, digest, b))
        c = self.finish(self.create(supplied))
        self.assertEqual(len(c.bindings), 36)
        self.assertEqual(c.bindings[0].to_dict()["attempt"]["policy"], recon.T)
        self.assertEqual(c.schedule_lookups, 36)
        self.assertEqual(c.reconcile().protocol_attempts, 36)

    def test_no_whole_history_inspection_in_loop_and_exact_linear_guard_reads(self):
        with patch.object(evidence, "inspect_journal", wraps=evidence.inspect_journal) as inspect:
            c = self.create()
            self.assertEqual(inspect.call_count, 1)
            with patch.object(evidence, "_read", wraps=evidence._read) as reads:
                c.run()
                self.assertEqual(reads.call_count, 8*18-2)
            self.assertEqual(inspect.call_count, 1)
            c.finish()
            self.assertEqual(inspect.call_count, 3)
        self.assertEqual(c.schedule_lookups, 18)

    def test_failed_start_publication_all_attempt_specific_work_is_zero(self):
        c = self.create()
        with patch.object(c.journal, "append", side_effect=OSError("injected-start")), \
             patch.object(c.custodian, "inputs_for") as custody, \
             patch.object(execution, "_fresh_pipeline") as peers, \
             patch.object(noise, "measure_indexed") as reads, \
             self.assertRaises(execution.ExecutionError):
            c.execute(c.bindings[0])
        custody.assert_not_called()
        peers.assert_not_called()
        reads.assert_not_called()
        self.assertTrue(c.journal.poisoned)
        self.stopped(c)

    def test_incorrect_source_custody_binding_stops_before_acquisition(self):
        c = self.create()
        actual = c.custodian.inputs_for
        def wrong(request):
            original = actual(request)
            return replace(original, replay_inputs=replace(original.replay_inputs, source_id="0"*64))
        with patch.object(c.custodian, "inputs_for", side_effect=wrong), \
             patch.object(noise, "measure_indexed") as reads, self.assertRaises(execution.ExecutionError):
            c.execute(c.bindings[0])
        reads.assert_not_called()
        self.assertEqual(self.events(c)[-1]["fault_code"], "integrity")
        self.stopped(c)

    def test_numerical_measurement_fault_is_terminal_not_reconstruction_failure(self):
        c = self.create()
        with patch.object(noise, "measure_indexed", side_effect=noise.CommonModeNumericalError("synthetic")), \
             patch.object(pipeline_v2, "reconstruct") as decode, self.assertRaises(execution.ExecutionError):
            c.execute(c.bindings[0])
        decode.assert_not_called()
        self.assertEqual(self.events(c)[-1]["fault_code"], "numerical_comparison")
        self.assertEqual(list(c.records.iterdir()), [])
        self.stopped(c)

    def test_incomplete_majority_acquisition_retains_completed_read_count(self):
        c = self.create()
        c.execute(c.bindings[0])
        actual, calls = noise.measure_indexed, []
        def fail_third(*args, **kwargs):
            calls.append(1)
            if len(calls) == 3:
                raise OSError("injected-third-read")
            return actual(*args, **kwargs)
        with patch.object(noise, "measure_indexed", side_effect=fail_third), \
             patch.object(pipeline_v2, "reconstruct") as decode, self.assertRaises(execution.ExecutionError):
            c.execute(c.bindings[1])
        decode.assert_not_called()
        self.assertEqual(len(calls), 3)
        self.assertEqual(self.events(c)[-1]["operations"], dict(readings=2, votes=0, reconstructions=0, bch_decodes=0, stored_retrievals=0))
        self.stopped(c)

    def test_decoder_failure_invalid_format_and_wrong_credential_do_not_reach_hkdf(self):
        c = self.create()
        with controlled_inputs(c.custodian):
            for i in range(7):
                category = {0: "W", 3: "I", 6: "D"}.get(i)
                if category:
                    with patch("puf_snn.auth.sender.derive_session_key", side_effect=AssertionError("HKDF forbidden")) as sender_kdf, \
                         patch("puf_snn.auth.verifier.derive_session_key", side_effect=AssertionError("HKDF forbidden")) as receiver_kdf:
                        c.execute(c.bindings[i])
                    sender_kdf.assert_not_called()
                    receiver_kdf.assert_not_called()
                    p = self.record(c, i)["protocol"]
                    self.assertEqual(p["verification_outcomes"], ["credential_mismatch"] if category == "W" else [])
                    self.assertEqual(p["release_count"], 0)
                else:
                    c.execute(c.bindings[i])

    def test_independent_verifier_rejection_prevents_session_and_release(self):
        c = self.create()
        with patch.object(CredentialAdmissionService, "verify", return_value=CredentialAdmissionResult("credential_mismatch")), \
             patch("puf_snn.auth.sender.derive_session_key") as hkdf:
            c.execute(c.bindings[0])
        hkdf.assert_not_called()
        record = self.record(c)
        self.assertEqual(record["reconstruction_category"], "C")
        self.assertEqual(record["protocol"]["verification_outcomes"], ["credential_mismatch"])
        self.assertEqual(record["protocol"]["release_count"], 0)

    def test_local_admission_refusal_after_actual_verification(self):
        c = self.create()
        actual = CredentialAdmissionService.verify
        def revoke(service, *args, **kwargs):
            result = actual(service, *args, **kwargs)
            service.revoke_enrollment(fixture.DEVICE, fixture.ENROLLMENT)
            return result
        with patch.object(CredentialAdmissionService, "verify", autospec=True, side_effect=revoke):
            c.execute(c.bindings[0])
        p = self.record(c)["protocol"]
        self.assertEqual(p["verification_outcomes"], ["verified"])
        self.assertEqual(p["admission_outcomes"], ["refused"])
        self.assertEqual(p["receiver_admission"], "not_invoked")
        self.assertFalse(p["establishment"]["session_active"])

    def test_receiver_admission_refusal_after_actual_local_authorization(self):
        c = self.create()
        with patch.object(CredentialAdmissionService, "consume", return_value=False):
            c.execute(c.bindings[0])
        p = self.record(c)["protocol"]
        self.assertEqual(p["admission_outcomes"], ["authorized"])
        self.assertEqual(p["receiver_admission"], "refused")
        self.assertEqual(p["receiver_kdf_count"], 0)
        self.assertEqual(p["release_count"], 0)

    def test_failed_mutual_confirmation_preserves_source_and_verification_outcomes(self):
        c = self.create()
        answer = Sender.answer_challenge
        def altered(sender, *args, **kwargs):
            actual = answer(sender, *args, **kwargs)
            return actual[:-1] + bytes([actual[-1] ^ 1])
        with patch.object(Sender, "answer_challenge", autospec=True, side_effect=altered):
            c.execute(c.bindings[0])
        record = self.record(c)
        p = record["protocol"]
        self.assertEqual(record["reconstruction_category"], "C")
        self.assertEqual(p["verification_outcomes"], ["verified"])
        self.assertEqual(p["establishment"]["reason"], "key_confirmation_failed")
        self.assertFalse(p["establishment"]["session_active"])
        self.assertEqual(p["release_count"], 0)

    def test_invalid_protected_window_never_reaches_recording_callback(self):
        c = self.create()
        seal = Sender.seal_window
        def corrupt(sender, *args, **kwargs):
            packet = json.loads(seal(sender, *args, **kwargs))
            tag = packet["authentication"]["tag_hex"]
            packet["authentication"]["tag_hex"] = ("0" if tag[0] != "0" else "1") + tag[1:]
            return json.dumps(packet).encode()
        with patch.object(Sender, "seal_window", autospec=True, side_effect=corrupt):
            c.execute(c.bindings[0])
        p = self.record(c)["protocol"]
        self.assertTrue(p["establishment"]["session_active"])
        self.assertEqual(p["window"]["reason"], "invalid_tag")
        self.assertEqual(p["release_count"], 0)
        self.assertEqual(p["callbacks"]["preprocessing"]["invocations"], 0)

    def test_actual_release_gate_rejects_forgery_and_duplicate_delivery(self):
        c = self.create()
        pipelines, results = [], []
        factory, verify = execution._fresh_pipeline, Verifier.verify_window
        def remember(*args):
            p, consumer = factory(*args)
            pipelines.append(p)
            return p, consumer
        def capture(verifier, *args, **kwargs):
            result = verify(verifier, *args, **kwargs)
            results.append(result)
            return result
        with patch.object(execution, "_fresh_pipeline", side_effect=remember), \
             patch.object(Verifier, "verify_window", autospec=True, side_effect=capture):
            c.execute(c.bindings[0])
        pipeline = pipelines[0]
        for result in (VerificationResult("reject", "invalid_tag"), VerificationResult("accept", "accepted"), results[0]):
            with self.assertRaises(ValueError):
                pipeline.release(result)
        self.assertEqual(pipeline.calls.preprocessing, 1)

    def test_rejected_source_cannot_be_replaced_with_enrollment_truth(self):
        c = self.create()
        with controlled_inputs(c.custodian), \
             patch.object(CredentialAdmissionService, "claim_candidate", side_effect=AssertionError("wrong candidate reached HKDF")) as claim:
            c.execute(c.bindings[0])
        claim.assert_not_called()
        self.assertEqual(self.record(c)["protocol"]["verification_outcomes"], ["credential_mismatch"])

    def test_sender_hkdf_receives_actual_reconstructed_candidate_object(self):
        c = self.create()
        decoded, candidates = [], []
        reconstruct, derive = pipeline_v2.reconstruct, Sender._derive_key
        def remember(*args, **kwargs):
            result = reconstruct(*args, **kwargs)
            decoded.append(result)
            return result
        def key(sender, credential, transcript):
            candidates.append(credential)
            return derive(sender, credential, transcript)
        with patch.object(pipeline_v2, "reconstruct", side_effect=remember), \
             patch.object(Sender, "_derive_key", autospec=True, side_effect=key):
            c.execute(c.bindings[0])
        self.assertEqual(len(candidates), 1)
        self.assertIs(candidates[0], decoded[0].candidate_credential)
        self.assertIsNot(candidates[0], c.custodian.enrollment.credential)

    def test_unavailable_malformed_stored_retrievals_never_authorize(self):
        for result, outcome in ((None, "unavailable"), (b"malformed", "malformed")):
            with self.subTest(outcome=outcome):
                c = self.create()
                c.execute(c.bindings[0]); c.execute(c.bindings[1])
                c.custodian.store = Mock()
                c.custodian.store.get_credential.return_value = result
                with patch.object(noise, "measure_indexed") as reads, patch.object(pipeline_v2, "reconstruct") as decode:
                    c.execute(c.bindings[2])
                reads.assert_not_called(); decode.assert_not_called()
                c.custodian.store.get_credential.assert_called_once()
                record = self.record(c, 2)
                self.assertEqual(record["source_record"]["retrieval_outcome"], outcome)
                self.assertEqual(record["protocol"]["verification_outcomes"], [])
                self.assertEqual(record["protocol"]["release_count"], 0)
                for planned in c.bindings[3:]:
                    c.execute(planned)
                c.finish()
                with patch.object(c.custodian.store, "get_credential", side_effect=AssertionError("relookup")):
                    first, second = c.reconcile(), c.reconcile()
                self.assertTrue(execution.compare_passes(first, second)["consistent"])

    def test_failed_stored_provider_is_terminal_with_zero_puf_fallback(self):
        c = self.create()
        c.execute(c.bindings[0]); c.execute(c.bindings[1])
        c.custodian.store = Mock()
        c.custodian.store.get_credential.side_effect = OSError("private-source-error")
        with patch.object(noise, "measure_indexed") as reads, patch.object(pipeline_v2, "reconstruct") as decode, \
             self.assertRaises(execution.ExecutionError):
            c.execute(c.bindings[2])
        reads.assert_not_called(); decode.assert_not_called()
        self.assertEqual(self.events(c)[-1]["fault_code"], "infrastructure")
        self.stopped(c)

    def test_wrong_stored_candidate_is_independently_rejected_then_integrity_stops(self):
        c = self.create()
        c.execute(c.bindings[0]); c.execute(c.bindings[1])
        original = c.custodian.store.get_credential(device_id=fixture.DEVICE, enrollment_id=fixture.ENROLLMENT,
            reconstruction_id=c.custodian.enrollment.helper.config.version)
        c.custodian.store = Mock()
        c.custodian.store.get_credential.return_value = replace(original, credential4=b"Wrng")
        verify, observations = CredentialAdmissionService.verify, []
        def observe(service, *args, **kwargs):
            result = verify(service, *args, **kwargs)
            observations.append(result.outcome)
            return result
        with patch.object(CredentialAdmissionService, "verify", autospec=True, side_effect=observe), \
             patch("puf_snn.auth.sender.derive_session_key") as hkdf, self.assertRaises(execution.ExecutionError):
            c.execute(c.bindings[2])
        hkdf.assert_not_called()
        self.assertEqual(observations, ["credential_mismatch"])
        self.assertEqual(self.events(c)[-1]["fault_code"], "integrity")
        self.stopped(c)

    def test_resource_and_decoder_backend_faults_are_not_ordinary_d(self):
        for boundary in ("resource", "decoder"):
            with self.subTest(boundary=boundary):
                c = self.create()
                owner, name, fault = (noise, "measure_indexed", MemoryError) if boundary == "resource" else (BCHCodec, "decode", OSError)
                with patch.object(owner, name, side_effect=fault), self.assertRaises(execution.ExecutionError):
                    c.execute(c.bindings[0])
                self.assertEqual(self.events(c)[-1]["fault_code"], "resource" if boundary == "resource" else "infrastructure")
                self.assertEqual(list(c.records.iterdir()), [])
                self.stopped(c)

    def test_callback_failure_is_terminal_and_cannot_be_released_again(self):
        c = self.create()
        with patch.object(execution.runtime.RecordingConsumer, "consume", side_effect=OSError("callback-fault")), \
             self.assertRaises(execution.ExecutionError):
            c.execute(c.bindings[0])
        self.assertEqual(self.events(c)[-1]["event_type"], "fault")
        self.assertEqual(self.events(c)[-1]["operations"], recon.expected_operations(recon.S))
        self.stopped(c)

    def test_stored_handoff_is_one_use_and_invocation_bound(self):
        c = self.create()
        c.execute(c.bindings[0]); c.execute(c.bindings[1]); c.execute(c.bindings[2])
        material = c.custodian._retained[c.bindings[2].identity]
        handoff = execution._InvocationHandoff(material)
        binding = dict(device_id=fixture.DEVICE, enrollment_id=fixture.ENROLLMENT,
                       reconstruction_id=c.custodian.enrollment.helper.config.version)
        self.assertIs(handoff.get_credential(**binding), material.retrieval_evidence.stored_record)
        with self.assertRaises(execution.ExecutionError):
            handoff.get_credential(**binding)
        with self.assertRaises(execution.ExecutionError):
            execution._InvocationHandoff(material).get_credential(**(binding | dict(device_id="foreign")))

    def test_verifier_key_or_issuance_infrastructure_fault_is_terminal(self):
        for boundary in ("verification", "issuance"):
            with self.subTest(boundary=boundary):
                c = self.create()
                if boundary == "verification":
                    owner, name, outcome = CredentialAdmissionService, "verify", CredentialAdmissionResult("key_unavailable")
                else:
                    owner, name, outcome = CredentialAdmissionService, "authorize_with_outcome", (None, "verified", "infrastructure_error")
                with patch.object(owner, name, return_value=outcome), self.assertRaises(execution.ExecutionError):
                    c.execute(c.bindings[0])
                self.assertEqual(self.events(c)[-1]["event_type"], "fault")
                self.stopped(c)

    def test_failed_evidence_publication_retains_residue_and_unresolved_start(self):
        c = self.create()
        actual = evidence._publish
        def fail(directory, name, raw, io):
            if directory == c.records:
                (directory / (name + ".pending")).write_bytes(raw[:19])
                raise OSError("injected-evidence-publication")
            return actual(directory, name, raw, io)
        with patch.object(evidence, "_publish", side_effect=fail), self.assertRaises(execution.ExecutionError):
            c.execute(c.bindings[0])
        self.assertEqual([e["event_type"] for e in self.events(c)], ["started"])
        self.assertEqual(next(c.records.iterdir()).stat().st_size, 19)
        self.assertTrue(c.journal.poisoned)
        self.stopped(c)

    def test_failed_completion_publication_never_retries_or_replaces(self):
        c = self.create()
        actual = c.journal.append
        def fail(identity, kind, **metadata):
            if kind == "completed":
                raise OSError("injected-completion")
            return actual(identity, kind, **metadata)
        with patch.object(c.journal, "append", side_effect=fail), self.assertRaises(execution.ExecutionError):
            c.execute(c.bindings[0])
        self.assertEqual(len(list(c.records.iterdir())), 1)
        self.assertEqual([e["event_type"] for e in self.events(c)], ["started"])
        self.stopped(c)

    def test_existing_evidence_is_not_overwritten_or_inferred_completed(self):
        c = self.create()
        target = c.records / (c.bindings[0].identity + ".json")
        target.write_bytes(b"preexisting-evidence")
        with self.assertRaises(execution.ExecutionError):
            c.execute(c.bindings[0])
        self.assertEqual(target.read_bytes(), b"preexisting-evidence")
        self.assertEqual([e["event_type"] for e in self.events(c)], ["started"])
        self.stopped(c)

    def test_duplicate_out_of_order_and_foreign_attempts_stop_before_work(self):
        for kind in ("duplicate", "order", "foreign"):
            with self.subTest(kind=kind):
                c = self.create()
                attempt = c.bindings[1]
                if kind == "duplicate":
                    c.execute(c.bindings[0]); attempt = c.bindings[0]
                elif kind == "foreign":
                    attempt = replace(c.bindings[0], plan_sha256="0"*64)
                with patch.object(c.custodian, "inputs_for") as custody, self.assertRaises(execution.ExecutionError):
                    c.execute(attempt)
                custody.assert_not_called()
                self.stopped(c)

    def test_source_change_before_start_prevents_any_custody_work(self):
        c = self.create()
        c.custodian.snapshot["files"]["src/python/puf_snn/auth/session.py"] = "0"*64
        with patch.object(c.custodian, "inputs_for") as custody, self.assertRaises(execution.ExecutionError):
            c.execute(c.bindings[0])
        custody.assert_not_called()
        self.assertEqual(self.events(c), ())
        self.stopped(c)

    def test_changed_attempt_evidence_blocks_replay_before_acquisition(self):
        c = self.finish(self.create())
        c.reconcile()
        path = c.records / (c.bindings[0].identity + ".json")
        path.write_bytes(path.read_bytes() + b" ")
        with patch.object(noise, "measure_indexed") as reads, self.assertRaisesRegex(execution.ExecutionError, "evidence-changed"):
            c.reconcile()
        reads.assert_not_called()

    def test_historical_journal_tampering_prevents_comprehensive_finish(self):
        c = self.create()
        c.run()
        path = c.journal.directory / "000000000001.event.json"
        path.write_bytes(path.read_bytes().replace(b'"sequence":1', b'"sequence":9'))
        with self.assertRaises(incremental.GuardError):
            c.finish()
        self.assertFalse(c.guard.finished)
        self.stopped(c)

    def test_full_history_tampering_after_finish_blocks_reconciliation(self):
        c = self.finish(self.create())
        path = c.journal.directory / "000000000001.event.json"
        path.write_bytes(path.read_bytes() + b" ")
        with self.assertRaisesRegex(execution.ExecutionError, "history-conflict"):
            c.reconcile()

    def test_protocol_invariants_reject_forged_release_audit_and_admission(self):
        c = self.create()
        c.execute(c.bindings[0])
        for mutate in (lambda p: p.update(verification_outcomes=[]),
                lambda p: p.update(receiver_admission="refused"),
                lambda p: p.update(release_count=2),
                lambda p: p["receiver_audit"][-2].update(authentication_result="fail"),
                lambda p: p.update(sender_kdf_count=0),
                lambda p: p.update(trained_inference_calls=1)):
            record = self.record(c)
            mutate(record["protocol"])
            with self.assertRaises(execution.ExecutionError):
                execution.validate_protocol(c.bindings[0], record["source_record"], record["protocol"])

    def test_source_replay_regenerates_instead_of_trusting_rehashed_response_bits(self):
        c = self.create()
        c.execute(c.bindings[0])
        row = self.record(c)["source_record"]
        row["readings"][0]["response"][0] ^= 1
        row["readings"][0]["response_sha256"] = planning.object_digest(row["readings"][0]["response"])
        raw = planning.canonical(row)
        verifier = recon.ReplayVerifier(c.custodian.replay_provider(), run_id=c.context.run_id, source_id=c.context.source_id)
        with patch.object(noise, "measure_indexed", wraps=noise.measure_indexed) as reads, \
             self.assertRaisesRegex(recon.ReconciliationError, "reading-source-comparison-mismatch"):
            verifier.verify(c.bindings[0], recon.RecordedExecution(raw, sha256(raw).hexdigest()))
        self.assertEqual(reads.call_count, 1)

    def test_window_observation_must_match_actual_audit_before_publication(self):
        c = self.create()
        observe = execution._protocol
        def contradictory(*args, **kwargs):
            protocol = observe(*args, **kwargs)
            protocol["window_verifications"][0]["authenticated"] = False
            return protocol
        with patch.object(execution, "_protocol", side_effect=contradictory), \
             self.assertRaises(execution.ExecutionError):
            c.execute(c.bindings[0])
        self.assertEqual(list(c.records.iterdir()), [])
        self.assertEqual(self.events(c)[-1]["fault_code"], "integrity")
        self.stopped(c)

    def test_retained_window_observation_cannot_contradict_audit(self):
        c = self.create()
        c.execute(c.bindings[0])
        for field, value in (("decision", "reject"), ("reason", "invalid_tag"),
                             ("sequence_number", 1), ("authenticated", False)):
            with self.subTest(field=field):
                record = self.record(c)
                record["protocol"]["window_verifications"][0][field] = value
                with self.assertRaises(execution.ExecutionError):
                    execution.validate_protocol(c.bindings[0], record["source_record"], record["protocol"])

    def test_final_identities_and_oversized_inputs_refused_before_source_construction(self):
        index = execution.nonfinal_schedule()
        planned = next(iter(index.attempts.values()))
        obj = planned.to_dict()
        obj["block"]["noise_identity"]["master_seed"] = 2026102811
        bad = replace(planned, block_json=planning.canonical(obj["block"]))
        index.attempts = {bad.identity: bad}
        with patch.object(fixture, "_device") as device, self.assertRaisesRegex(execution.ExecutionError, "isolated-source"):
            execution.ExecutionCustodian(index)
        device.assert_not_called()
        with self.assertRaises(execution.ExecutionError):
            execution.nonfinal_schedule(11)

    def test_completion_mandatory_and_paths_remain_temporary_only(self):
        c = self.create()
        with self.assertRaisesRegex(execution.ExecutionError, "mandatory-finish"):
            c.reconcile()
        c.execute(c.bindings[0])
        with self.assertRaises(incremental.GuardError):
            c.finish()
        self.stopped(c)
        with self.assertRaises(evidence.EvidenceError):
            execution.ExecutionController(planning.ROOT, execution.ExecutionCustodian(), durability="fixture-process-only")

    def test_public_record_has_no_private_credentials_keys_or_candidate_slots(self):
        c = self.create()
        c.execute(c.bindings[0]); c.execute(c.bindings[1]); c.execute(c.bindings[2])
        forbidden = {"candidate_message", "candidate_credential", "credential4", "credential", "session_key", "verifier_key", "key"}
        def inspect(obj):
            if isinstance(obj, dict):
                self.assertFalse(set(obj) & forbidden)
                for value in obj.values(): inspect(value)
            elif isinstance(obj, list):
                for value in obj: inspect(value)
        for i in range(3): inspect(self.record(c, i))


if __name__ == "__main__":
    unittest.main()

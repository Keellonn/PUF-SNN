"""Bounded nonfinal PUF-to-Authentication-v2 execution candidate.

The execution loop accepts an externally validated ScheduleIndex. Its enabled
source adapter admits ONLY Task 10's isolated manufacturing/enrollment namespace,
one device and at most ten matched trials per condition. There is no final-mode
flag, reserved planner/bootstrap call, resume, retry, receipt or analysis handoff.

Task 12 owns start/complete/fault and mandatory full-history finish. Task 8 owns
every durable publication barrier. The existing v2 pipeline owns acquisition,
one reconstruction, independent verification, local/receiver admission, mutual
confirmation and verifier-controlled release. Week 8/9 observation wrappers call
the real implementations unchanged; they are instrumentation, not substitutes.

Stored inputs are retrieved once by the existing custodian AFTER start. A one-use
provider hands that exact invocation result to the existing stored admission
entry; it performs no second store lookup. Independent replay regenerates PUF
inputs, while protocol validation inspects the retained actual audit observations.
Fresh OS randomness and timing are deliberately not regenerated.

Custody and protocol retention are in-memory logical boundaries, NOT protected
persistence or authenticated external anchors. Raw simulated response evidence is
fixture-only. No credential, verifier key or session key is serialized. Windows
fixture-process-only publication is unqualified for power-loss durability.
"""

from collections import Counter
from dataclasses import asdict, dataclass, replace
from functools import lru_cache
from hashlib import sha256
from importlib.metadata import version
import os
import platform
from random import Random
from types import MappingProxyType

from jsonschema import Draft202012Validator

from puf_snn.auth.audit import Provenance
from puf_snn.auth.config import AuthConfig
from puf_snn.auth.credential_verifier import (
    CredentialVerifierRecord, InMemoryCredentialVerifierKeyProvider,
)
from puf_snn.auth.session import Failure
from puf_snn.auth.stored_credential import InMemoryStoredCredentialProvider, StoredCredentialRecord
from . import correlated_noise_v1 as noise
from . import majority3_auth_runtime_v1 as runtime
from . import shared_noise_final_analysis_v1 as analysis
from . import shared_noise_final_evidence_v1 as evidence
from . import shared_noise_final_incremental_guard_v1 as incremental
from . import shared_noise_final_nonfinal_integration_v1 as fixture
from . import shared_noise_final_plan_v1 as planning
from . import shared_noise_final_reconciliation_v1 as recon
from .three_arm_auth_runtime_v1 import Capture, instrument, STAGES

VERSION = "fixture-auth-execution-v1"
MAX_ATTEMPTS = 180
AUTH_PATH = planning.ROOT / "configs/authentication_v2.json"
# Narrow live source set, including observation, source/replay, serialization and
# publication owners. This snapshot is local integrity evidence, not provenance.
SOURCE_PATHS = tuple("src/python/puf_snn/" + p for p in (
    "__init__.py", "pipeline_v2.py", "integration.py",
    "auth/__init__.py", "auth/audit.py", "auth/binary_window.py", "auth/config.py",
    "auth/inference_gate.py", "auth/window_message.py",
    "auth/credential_verifier.py", "auth/stored_credential.py", "auth/session.py",
    "auth/sender.py", "auth/verifier.py", "puf/__init__.py", "puf/acquisition.py",
    "puf/device.py", "puf/ro_puf.py", "puf/variables.py",
    "reconstruction/__init__.py", "reconstruction/bch.py", "reconstruction/credential.py",
    "experiments/__init__.py", "experiments/correlated_noise_v1.py", "experiments/majority3_auth_runtime_v1.py",
    "experiments/majority3_auth_v1.py", "experiments/majority3_auth_analysis_v1.py",
    "experiments/three_arm_auth_v1.py", "experiments/three_arm_auth_runtime_v1.py",
    "experiments/shared_noise_final_plan_v1.py", "experiments/shared_noise_final_analysis_v1.py",
    "experiments/shared_noise_final_measurement_v1.py", "experiments/shared_noise_final_reconciliation_v1.py",
    "experiments/shared_noise_final_evidence_v1.py", "experiments/shared_noise_final_controller_v1.py",
    "experiments/shared_noise_final_incremental_guard_v1.py",
    "experiments/shared_noise_final_nonfinal_integration_v1.py",
    "experiments/shared_noise_final_execution_v1.py",
)) + ("configs/authentication_v2.json", "schemas/auth-audit-v1.schema.json",
      "schemas/shared-noise-final-attempt-v1.schema.json")


class ExecutionError(ValueError):
    """Fixed public stop code; never serialize exception payloads."""


def check(ok, code):
    if not ok:
        raise ExecutionError(code)


def environment_identity():
    return dict(python=platform.python_version(), implementation=platform.python_implementation(),
            platform=platform.platform(), packages={p: version(p) for p in
                ("numpy", "galois", "numba", "llvmlite", "jsonschema")})


def source_snapshot():
    return dict(files={p: sha256((planning.ROOT / p).read_bytes()).hexdigest() for p in SOURCE_PATHS},
                environment=environment_identity())


def configuration(trials):
    check(type(trials) is int and 1 <= trials <= MAX_ATTEMPTS // 18, "nonfinal-trial-bound")
    return dict(version=VERSION, source_namespace=fixture.VERSION, master=fixture.MASTER,
        population=fixture.POPULATION, device=fixture.DEVICE, enrollment=fixture.ENROLLMENT,
        oscillators=128, manufacturing_std=1., conditions=planning.CONDITIONS,
        credential="task10-synthetic-32-bit-fixture", trials=trials,
        authentication=AuthConfig.load(AUTH_PATH).to_dict(), harness_warmups=0)


def nonfinal_schedule(trials=1):
    """Small metadata convenience; never a reserved planner or schedule RNG.

    The loop below is not required by the controller: callers may supply another
    validated order with these explicitly isolated source identities.
    """
    config = planning.object_digest(configuration(trials))
    blocks, operating = [], {}
    for c, (condition, sigma, rho, domain) in enumerate(planning.CONDITIONS):
        for t in range(trials):
            identity = replace(fixture._identity(domain), attempt_id=t)
            common = c == 5
            block = dict(schema_version=planning.VERSION + ":planned-block", experiment_id=planning.VERSION,
                config_sha256=config, population_id=fixture.POPULATION, device_id=fixture.DEVICE,
                enrollment_id=fixture.ENROLLMENT, condition=condition, attempt_index=t, sigma=sigma, rho=rho,
                common_offset=(-1, 1)[Random(fixture._checked_seed(identity, noise.COMMON_MODE)).randrange(2)] if common else 0,
                noise_identity=asdict(identity), noise_shared_seed_sha256=planning.seed_digest(identity, noise.SESSION),
                reading_seed_sha256=[planning.seed_digest(identity, noise.READING, r) for r in range(3)],
                common_offset_seed_sha256=planning.seed_digest(identity, noise.COMMON_MODE) if common else None,
                linked_operating_trial_id=operating[t] if common else None)
            block["trial_id"] = planning.trial_id(block)
            if c == 0:
                operating[t] = block["trial_id"]
            block.update(policy_order=list(planning.POLICIES), block_index=len(blocks))
            block["attempts"] = [planning._attempt(block, p, 3*len(blocks)+i)
                                 for i, p in enumerate(block["policy_order"])]
            blocks.append(block)
    digest = planning.object_digest(dict(version=VERSION, blocks=blocks))
    return recon.ScheduleIndex(b for block in blocks for b in recon.block_bindings(config, digest, block))


def _isolated_schedule(index):
    check(type(index) is recon.ScheduleIndex and not index._final_checked, "nonfinal-schedule-required")
    bindings = tuple(index.attempts.values())
    check(0 < len(bindings) <= MAX_ATTEMPTS, "nonfinal-attempt-bound")
    # Check namespace BEFORE any source construction or seed validation. An
    # externally supplied final ScheduleIndex cannot authorize this adapter.
    for p in bindings:
        b = p.to_dict()["block"]
        identity = b["noise_identity"]
        check((b["population_id"], b["device_id"], b["enrollment_id"])
              == (fixture.POPULATION, fixture.DEVICE, fixture.ENROLLMENT)
              and identity["master_seed"] == fixture.MASTER
              and identity["noise_domain_id"].startswith(fixture.VERSION + ":"), "isolated-source-required")
    copied = recon.ScheduleIndex(bindings)
    trials = {p.to_dict()["block"]["attempt_index"] for p in bindings}
    check(trials == set(range(len(trials))) and len(bindings) == 18*len(trials)
          and copied.config_sha256 == planning.object_digest(configuration(len(trials))), "nonfinal-config-conflict")
    ordered = tuple(sorted(bindings, key=lambda p: p.to_dict()["attempt"]["execution_index"]))
    return copied, ordered


class ExecutionCustodian(fixture.FixtureCustodian):
    """Reuse Task 10's source custody and deterministic replay, with supplied plan.

    Fixed isolated device/enrollment factories are deliberately the ONLY enabled
    source. The inherited provider regenerates inputs and retains exact T results.
    Protocol bytes are a separate locally retained observation, not an external
    authenticated anchor or persistent secret store.
    """

    def __init__(self, schedule=None, *, run_id="fixture-auth-execution-run"):
        self.index, self.bindings = _isolated_schedule(nonfinal_schedule() if schedule is None else schedule)
        self.snapshot = source_snapshot()
        self.context = evidence.JournalContext(VERSION, VERSION, VERSION, planning.object_digest(self.snapshot),
            self.index.config_sha256, self.index.plan_sha256, run_id)
        self.device = fixture._device()
        self.enrollment = fixture._enrollment(self.device)
        self.store = InMemoryStoredCredentialProvider((StoredCredentialRecord(fixture.DEVICE, fixture.ENROLLMENT,
            self.enrollment.helper.config.version, self.enrollment.credential),))
        self._attempted, self._retained, self._retrievals = set(), {}, {}
        self._planned = MappingProxyType({p.identity: p for p in self.bindings})
        self._protocol = {}
        self.authentication = AuthConfig.load(AUTH_PATH)
        self.key_provider = InMemoryCredentialVerifierKeyProvider.generate("fixture-execution-verifier-key")
        self.verifier_record = CredentialVerifierRecord.enroll(device_id=fixture.DEVICE,
            enrollment_id=fixture.ENROLLMENT, reconstruction_id=self.enrollment.helper.config.version,
            verifier_key_id="fixture-execution-verifier-key", credential4=self.enrollment.credential,
            key_provider=self.key_provider)

    def validate_source(self):
        check(source_snapshot() == self.snapshot and planning.object_digest(self.snapshot) == self.context.source_id,
              "source-or-environment-changed")

    def inputs_for(self, request):
        # Task 10's source constructor labels ReplayInputs with its static local
        # source label. Rebind that projection to this invocation's actual source
        # snapshot. Its original retrieval provenance already hashes the complete
        # request context through invocation_id; retain that exact original object.
        original = super().inputs_for(request)
        result = replace(original, replay_inputs=replace(original.replay_inputs, source_id=self.context.source_id))
        self._retained[request.planned.policy_attempt_id] = result
        return result

    def retain_protocol(self, identity, raw):
        check(identity in self._retained and identity not in self._protocol and type(raw) is bytes,
              "protocol-custody-conflict")
        self._protocol[identity] = raw

    def replay_provider(self):
        provider = super().replay_provider()
        # The inherited implementation only tests membership of this container.
        # Keep its real regeneration/retrieval checks, with indexed membership.
        provider.bindings = frozenset(self.bindings)
        return provider


class _InvocationHandoff:
    """One-use delivery of an ALREADY retrieved result; no store or fallback."""

    def __init__(self, inputs):
        self.inputs, self.calls = inputs, 0

    def get_credential(self, **binding):
        self.calls += 1
        p = self.inputs.request.planned
        check(self.calls == 1 and binding == dict(device_id=p.device_id, enrollment_id=p.enrollment_id,
            reconstruction_id=self.inputs.replay_inputs.enrollment.helper.config.version), "retrieval-handoff-conflict")
        return self.inputs.retrieval_evidence.stored_record


def _fresh_pipeline(custodian, policy):
    # Reuse the Week 8 factory, including audited endpoints, independent service,
    # reference-side registry and recording-only consumers. It never decodes.
    from types import SimpleNamespace
    material = custodian.enrollment
    enrollment = SimpleNamespace(device=custodian.device, helper=material.helper,
        credential=material.credential, verifier_record=custodian.verifier_record, key_provider=custodian.key_provider)
    config = SimpleNamespace(to_dict=lambda: dict(authentication=custodian.authentication.to_dict()))
    return runtime.fresh_pipeline(config, enrollment, recon.S if policy == recon.T else policy)


def _counts(capture, retrievals):
    completed = Counter(s["stage"] for s in capture.spans if not s["exception"])
    return dict(readings=completed["reading"], votes=completed["voting"],
        reconstructions=completed["reconstruction"], bch_decodes=completed["bch_decode"], stored_retrievals=retrievals)


def _protocol(pipeline, consumer, capture, session, window, activation, handoff):
    return dict(verification_outcomes=capture.verifications, authorization_outcomes=capture.authorizations,
        authorization_diagnostics=capture.authorization_diagnostics, admission_outcomes=capture.admissions,
        establishment=asdict(session), handshake=capture.handshake_outcomes, endpoint_state=activation,
        receiver_admission=("not_invoked" if not capture.handshake_outcomes else
            "authorized" if capture.handshake_outcomes[0]["result"] == "accept" else "refused"),
        window=window, window_verifications=capture.window_verifications,
        release_count=len(consumer.records), authorized_release_count=len(pipeline.consumed_event_ids),
        release_event_ids=list(pipeline.consumed_event_ids),
        release_attempts=sum(s["stage"] == "release" for s in capture.spans),
        release_completions=sum(s["stage"] == "release" and not s["exception"] for s in capture.spans),
        callbacks=capture.callbacks, recording_calls=asdict(pipeline.calls), trained_inference_calls=0,
        sender_kdf_count=len(pipeline.sender.kdf_timings_ns), receiver_kdf_count=len(pipeline.verifier.kdf_timings_ns),
        sender_audit=list(pipeline.sender.audit_records), receiver_audit=list(pipeline.verifier.audit_records),
        operation_counts={stage: sum(s["stage"] == stage for s in capture.spans) for stage in STAGES},
        timing=capture.spans, stored_handoff_count=handoff.calls if handoff else 0)


@lru_cache(maxsize=1)
def _audit_validator():
    schema = planning.read_json((planning.ROOT / "schemas/auth-audit-v1.schema.json").read_bytes())
    Draft202012Validator.check_schema(schema)
    return Draft202012Validator(schema)


def validate_protocol(planned, row, protocol):
    """Closed projection and actual audit invariants, separate from BCH replay.

    This validates retained observations; it cannot authenticate a hostile writer
    or prove a historical handshake independently of the in-memory custodian.
    """
    keys = ("verification_outcomes", "authorization_outcomes", "authorization_diagnostics", "admission_outcomes",
        "establishment", "handshake", "endpoint_state", "receiver_admission", "window", "window_verifications", "release_count",
        "authorized_release_count", "release_event_ids", "release_attempts", "release_completions", "callbacks",
        "recording_calls", "trained_inference_calls", "sender_kdf_count", "receiver_kdf_count", "sender_audit",
        "receiver_audit", "operation_counts", "timing", "stored_handoff_count")
    check(type(protocol) is dict and set(protocol) == set(keys), "protocol-fields-conflict")
    p, d = protocol, row["downstream"]
    stored = planned.to_dict()["attempt"]["policy"] == recon.T
    eligible = row["retrieval_outcome"] == "success" if stored else row["decoder"]["outcome"] == "candidate_valid_format"
    check(p["verification_outcomes"] in (["verified"], ["credential_mismatch"], ["record_disabled"]) if eligible
          else p["verification_outcomes"] == [], "verification-reachability-conflict")
    verified = p["verification_outcomes"] == ["verified"]
    check(p["authorization_outcomes"] in ([True], [False]) if eligible else p["authorization_outcomes"] == [],
          "authorization-count-conflict")
    admitted = p["authorization_outcomes"] == [True]
    check(not admitted or verified, "authorization-without-verification")
    check(p["admission_outcomes"] == (["authorized" if admitted else "refused"] if eligible else []),
          "admission-observation-conflict")
    check(p["authorization_diagnostics"] == ([] if not eligible else
        ["issued" if admitted else "credential_mismatch" if p["verification_outcomes"] == ["credential_mismatch"] else "policy_refusal"]),
        "authorization-diagnostic-conflict")
    check(d["verification"] == (p["verification_outcomes"][0] if eligible else "not_invoked")
          and d["admission"] == ("authorized" if admitted else "refused" if eligible else "not_invoked"),
          "downstream-admission-conflict")
    session = p["establishment"]
    expected_fields = {"decision", "stage", "reason", "reconstruction_outcome", "request_emitted", "session_active"}
    check(type(session) is dict and set(session) == expected_fields | ({"credential_status"} if stored else set()),
          "session-fields-conflict")
    active = session["session_active"]
    check(type(active) is bool and active == d["session_active"]
          and (not active or admitted and session["decision"] == "accept" and session["reason"] == "accepted")
          and p["endpoint_state"] == dict(sender_active=active, receiver_active=active), "session-state-conflict")
    if stored:
        status = session["credential_status"]
        check(status == dict(retrieval_outcome=row["retrieval_outcome"],
            verification_outcome=p["verification_outcomes"][0] if eligible else None,
            admission_outcome=d["admission"], credential_source=recon.T,
            attempt_id=planned.identity, preparation_failure=None), "stored-status-conflict")
    check(session["reconstruction_outcome"] == (None if stored else row["decoder"]["outcome"]),
          "session-source-conflict")
    stages = [h["stage"] for h in p["handshake"]]
    full = ["receiver_challenge", "sender_confirmation", "receiver_confirmation", "sender_activation"]
    check(stages == (full if active else full[:len(stages)]) and (not stages or admitted), "handshake-order-conflict")
    check(p["receiver_admission"] == ("not_invoked" if not stages else
        "authorized" if p["handshake"][0]["result"] == "accept" else "refused"), "receiver-admission-conflict")
    if active:
        check(all(h == dict(stage=stage, result="accept", reason="accepted") for h, stage in zip(p["handshake"], full)),
              "handshake-acceptance-conflict")
    if not admitted:
        check(not active and not stages and p["sender_kdf_count"] == p["receiver_kdf_count"] == 0,
              "rejected-credential-reached-session")
    if active:
        check(p["sender_kdf_count"] == p["receiver_kdf_count"] == 1, "session-kdf-count-conflict")
    window = p["window"]
    check((window is not None) == active, "window-eligibility-conflict")
    if window is not None:
        check(type(window) is dict and set(window) == {"stage", "decision", "reason", "sequence_number", "event_id"},
              "window-fields-conflict")
        check(window["stage"] in ("sender_sealing", "window_verification")
              and window["decision"] in ("accept", "reject") and window["reason"] != "internal_error"
              and (window["decision"] != "accept" or window["stage"] == "window_verification"
                   and window["reason"] == "accepted"), "window-decision-conflict")
    accepted = window is not None and window["decision"] == "accept"
    releases = int(accepted)
    check(p["release_count"] == p["authorized_release_count"] == p["release_attempts"] == p["release_completions"]
          == d["authorized_releases"] == releases and d["inference_calls"] == p["trained_inference_calls"] == 0,
          "recording-release-conflict")
    check(p["callbacks"] == {k: dict(invocations=releases, completions=releases) for k in ("preprocessing", "motion", "anomaly")}
          and p["recording_calls"] == dict(preprocessing=releases, motion=releases, anomaly=releases),
          "recording-callback-conflict")
    check(p["release_event_ids"] == ([window["event_id"]] if accepted else []), "release-event-conflict")
    check(p["stored_handoff_count"] == int(stored), "stored-handoff-count-conflict")
    ids = set()
    provenance = dict(run_id=row["run_id"], source_id=row["source_id"], config_sha256=planned.config_sha256,
        input_artifact_sha256=planned.digest, source_record_id=planned.identity)
    for origin in ("sender", "receiver"):
        audit = p[origin + "_audit"]
        check(type(audit) is list, "audit-list-required")
        for audit_row in audit:
            check(next(_audit_validator().iter_errors(audit_row), None) is None, "invalid-auth-audit")
            check(audit_row["event_id"] not in ids and audit_row["origin"] == ("verifier" if origin == "receiver" else origin)
                  and audit_row["provenance"] == provenance, "auth-audit-binding-conflict")
            ids.add(audit_row["event_id"])
    receiver_windows = [a for a in p["receiver_audit"] if a["event_type"] == "window"]
    check(len(receiver_windows) == len(p["window_verifications"]) == int(active and window["stage"] == "window_verification"),
          "window-audit-count-conflict")
    if receiver_windows:
        a = receiver_windows[0]
        # Capture's public observation and the verifier's own audit describe the
        # same actual decision. Checking only their lengths would allow a
        # contradictory authenticated/decision/sequence observation to complete.
        check(p["window_verifications"] == [dict(decision=window["decision"], reason=window["reason"],
            sequence_number=window["sequence_number"], authenticated=accepted)], "window-observation-conflict")
        # Rejected results intentionally redact untrusted claimed identities;
        # the audit alone may retain their parsed sequence/device/session fields.
        check((a["decision"], a["reason"], a["event_id"])
              == (window["decision"], window["reason"], window["event_id"])
              and window["sequence_number"] == (a["sequence_number"] if accepted else None), "window-audit-conflict")
        if accepted:
            check(a["identity_authenticated"] and a["authentication_result"] == a["order_result"] == "pass"
                  and a["sequence_number"] == 0 and a["last_accepted_before"] is None and a["last_accepted_after"] == 0
                  and a["authenticated_bytes_sha256"] is not None, "accepted-window-invariant")
    established = [a for a in p["receiver_audit"] if a["event_type"] == "session_establishment" and a["decision"] == "accept"]
    check(len(established) == int(active), "session-audit-count-conflict")
    if active:
        a = established[0]
        check(a["device_id"] == planned.to_dict()["block"]["device_id"] and a["identity_authenticated"] and a["authentication_result"] == "pass"
              and all(w["session_id"] == a["session_id"] for w in receiver_windows), "session-audit-binding-conflict")
    check(type(p["operation_counts"]) is dict and set(p["operation_counts"]) == set(STAGES), "protocol-count-fields-conflict")
    check(all(type(n) is int and n >= 0 for n in p["operation_counts"].values()), "protocol-count-conflict")
    check(not any(s["exception"] for s in p["timing"]), "protocol-instrumentation-fault")
    observed = Counter(s["stage"] for s in p["timing"])
    check(all(p["operation_counts"][s] == observed[s] for s in STAGES), "protocol-span-count-conflict")
    expected = recon.expected_operations(recon.T if stored else planned.to_dict()["attempt"]["policy"])
    check(row["operations"] == expected and _counts(CaptureView(p["timing"]), expected["stored_retrievals"]) == expected,
          "source-operation-observation-conflict")
    check(observed["measurement"] == expected["readings"]
          and observed["verification"] == observed["authorization"] == int(eligible)
          and observed["admission_request"] == observed["establishment"] == 1
          and observed["sender_hkdf"] == p["sender_kdf_count"]
          and observed["receiver_hkdf"] == p["receiver_kdf_count"]
          and observed["first_window"] == observed["window_seal"] == int(active)
          and observed["window_verify"] == len(receiver_windows)
          and observed["release"] == releases, "protocol-operation-observation-conflict")


@dataclass(frozen=True)
class CaptureView:
    spans: list


@dataclass(frozen=True)
class ExecutionAssessment:
    reconstruction: recon.ReconciliationAssessment
    record_hashes: tuple
    protocol_attempts: int
    source_readings: int
    journal_head: str


class _NonfinalBoundary:
    """Original bounded constructor, kept separate from reusable execution."""

    def __init__(self, fixture_root, custodian, *, durability=None):
        check(type(custodian) is ExecutionCustodian, "execution-custodian-required")
        self.index, self.bindings = _isolated_schedule(custodian.index)
        check(self.bindings == custodian.bindings, "custody-schedule-conflict")
        self.custodian, self.context = custodian, custodian.context
        self._planned = MappingProxyType({p.identity: p for p in self.bindings})
        self._specs = {p.identity: evidence.PlannedFixture.from_planned(p) for p in self.bindings}
        custodian.validate_source()
        self.records = evidence._checked_path(fixture_root, os.path.join(fixture_root, "fixture-evidence-auth-records"))
        self.records.mkdir(exist_ok=False)
        self.journal = evidence.FixtureJournal.create(fixture_root,
            os.path.join(fixture_root, "fixture-evidence-auth-journal"), self.context,
            tuple(self._specs[p.identity] for p in self.bindings),
            durability=durability or ("fixture-process-only" if os.name == "nt" else "directory-fsync"))
        try:
            self.journal.io.sync_directory(self.records.parent)
            self.guard = incremental.IncrementalGuard(self.journal, self.context, tuple(self._specs[p.identity] for p in self.bindings))
        except BaseException:
            self.journal.poisoned = True
            self.journal.close()
            raise
        self.stopped, self.schedule_lookups, self._finished = False, 0, None


class ExecutionEngine:
    """Reusable single-segment machinery; adapters own initialization/authority.

    Supply custody, indexed bindings, publication destinations and the incremental
    start/complete/fault guard. This class has no provisioning or final entry.
    """

    def invocation_for(self, planned):
        return fixture._invocation(self.context, planned)

    def source_for(self, planned):
        return fixture._source(planned)

    def publish_attempt(self, planned, raw):
        evidence._checked_path(self.journal.root, self.records)
        evidence._publish(self.records, planned.identity + ".json", raw, self.journal.io)

    def execute(self, planned):
        check(not self.stopped and not self.guard.stopped, "execution-controller-stopped")
        started, retrievals, pipeline, cleaned, source_error = False, 0, None, False, None
        capture = Capture()
        counts = dict.fromkeys(recon.OPERATIONS, 0)
        try:
            self.schedule_lookups += 1
            check(type(planned) is recon.PlannedAttempt and self._planned.get(planned.identity) == planned,
                  "planned-attempt-conflict")
            spec = self._specs[planned.identity]
            request = evidence.CustodyRequest(evidence.CUSTODY_VERSION, self.context, spec,
                self.invocation_for(planned))
            self.custodian.validate_source()
            self.custodian.validate(request, planned)
            self.guard.start(self.context, spec)
            started = True
            inputs = evidence.obtain_protected_inputs(self.custodian, request, planned)
            retrievals = int(planned.identity in self.custodian._retrievals)
            check(inputs.manufacturing_state == self.custodian.device
                  and inputs.deterministic_source_inputs == self.source_for(planned)
                  and inputs.replay_inputs.enrollment == self.custodian.enrollment, "source-custody-conflict")
            material = inputs.replay_inputs.enrollment
            pipeline, consumer = _fresh_pipeline(self.custodian, spec.policy)
            pipeline._prepare = capture.callback("preprocessing", pipeline._prepare)
            pipeline._motion = capture.callback("motion", pipeline._motion)
            pipeline._anomaly = capture.callback("anomaly", pipeline._anomaly)
            local = Provenance(self.context.run_id, self.context.source_id, planned.config_sha256,
                               planned.digest, planned.identity)
            readings, handoff = [], None
            reader = None if spec.policy == recon.T else noise.CorrelatedResponseReader(inputs.manufacturing_state,
                inputs.deterministic_source_inputs.spec.noise_config, inputs.deterministic_source_inputs.spec.identity,
                pipeline.acquisition_config)

            def read():
                nonlocal source_error
                try:
                    with capture.span("reading"):
                        value = reader()
                except BaseException as error:
                    # The existing pipeline redacts backend exceptions. Preserve
                    # only the type for journal fault classification, not payloads.
                    source_error = type(error)
                    raise
                readings.append(value)
                return value

            window = None
            with instrument(capture):
                with capture.span("establishment"):
                    session = None
                    try:
                        if spec.policy == recon.T:
                            handoff = _InvocationHandoff(inputs)
                            session = pipeline.establish_stored(handoff, planned.identity, local_provenance=local)
                        else:
                            session = pipeline.establish(read, planned.identity, local_provenance=local)
                    finally:
                        capture.end_handshake(failed=session is None)
                activation = dict(sender_active=pipeline.sender.state == "ACTIVE",
                    receiver_active=bool(pipeline.verifier.active_session_ids))
                if session.session_active:
                    with capture.span("first_window"):
                        packet = pipeline.sender.seal_window(runtime.fixed_window(), local_provenance=local)
                        if isinstance(packet, Failure):
                            window = dict(stage="sender_sealing", decision="reject", reason=packet.reason,
                                          sequence_number=None, event_id=None)
                        else:
                            result = pipeline.process_envelope(packet, local_provenance=local)
                            window = dict(stage="window_verification", decision=result.decision, reason=result.reason,
                                          sequence_number=result.sequence_number, event_id=result.event_id)
            check(not pipeline.sender.incomplete and not pipeline.verifier.incomplete, "endpoint-evidence-incomplete")
            # Close via the protocol owner before retaining its final audit. The
            # activation snapshot above still describes mutual confirmation.
            pipeline.verifier.close_all_sessions()
            cleaned = True
            counts = _counts(capture, retrievals)
            check(counts == recon.expected_operations(spec.policy), "actual-operation-count-conflict")
            if reader is not None:
                check(reader.measurement_count == counts["readings"] == len(readings), "actual-reading-count-conflict")
            effective, decoded = capture.values.get("acquisition"), capture.values.get("reconstruction")
            category = None if decoded is None else analysis.evaluate_reconstruction(outcome=decoded.outcome,
                candidate_credential=decoded.candidate_credential, enrollment_truth=material.credential,
                effective_response=effective).category
            if spec.policy == recon.T:
                # Evaluate trusted-store integrity AFTER actual independent
                # admission, never use evaluator truth to authorize/replace it.
                check(fixture._retrieval_outcome(inputs.retrieval_evidence.stored_record, material)
                      == pipeline.sender.stored_credential_status.retrieval_outcome, "retrieval-outcome-conflict")
            protocol = _protocol(pipeline, consumer, capture, session, window, activation, handoff)
            a = planned.to_dict()["attempt"]
            eligible = bool(capture.verifications)
            row = dict(schema_version=recon.VERSION + ":record", planned=planned.to_dict(), run_id=self.context.run_id,
                source_id=self.context.source_id, enrollment_sha256=material.public_digest, state="completed", fault_code=None,
                operations=counts, readings=[dict(index=r, response=list(bits), response_sha256=planning.object_digest(bits),
                    input_seed_sha256=a["reading_seed_sha256"][r]) for r, bits in enumerate(readings)],
                effective_response=list(effective) if effective is not None else None,
                effective_sha256=planning.object_digest(effective) if effective is not None else None,
                decoder=recon.decoder_record(decoded) if decoded is not None else None,
                retrieval_outcome=pipeline.sender.stored_credential_status.retrieval_outcome if spec.policy == recon.T else None,
                downstream=dict(verification=capture.verifications[0] if eligible else "not_invoked",
                    admission=capture.admissions[0] if eligible else "not_invoked", session_active=session.session_active,
                    authorized_releases=protocol["authorized_release_count"], inference_calls=0))
            validate_protocol(planned, row, protocol)
            raw = planning.canonical(dict(schema_version=VERSION + ":attempt", source_record=row,
                invocation_id=request.invocation_id, reconstruction_category=category, protocol=protocol))
            self.custodian.retain_protocol(planned.identity, planning.canonical(protocol))
            try:
                self.publish_attempt(planned, raw)
            except BaseException:
                self.journal.poisoned = True
                raise
            self.guard.complete(spec, operations=counts, record_sha256=sha256(raw).hexdigest())
            return sha256(raw).hexdigest()
        except BaseException as error:
            self.stopped = True
            if started:
                retrievals = int(planned.identity in self.custodian._retrievals)
            counts = _counts(capture, retrievals)
            if started and not self.journal.poisoned and not self.guard.stopped:
                code = ("resource" if isinstance(error, MemoryError)
                        or source_error is not None and issubclass(source_error, MemoryError) else
                    "numerical_comparison" if isinstance(error, (ArithmeticError, noise.CommonModeNumericalError))
                        or source_error is not None and issubclass(source_error, (ArithmeticError, noise.CommonModeNumericalError)) else
                    "infrastructure" if isinstance(error, evidence.EvidenceError) and str(error) == "protected-inputs-unavailable" else
                    "integrity" if isinstance(error, (ExecutionError, fixture.IntegrationError, evidence.EvidenceError, recon.ReconciliationError)) else
                    "infrastructure" if isinstance(error, Exception) else "operator_stop")
                self.guard.fault(spec, fault_code=code, operations=counts)
            self.guard.close()
            if isinstance(error, Exception):
                raise ExecutionError("nonfinal-execution-stopped") from None
            raise
        finally:
            if pipeline is not None and not cleaned and not pipeline.verifier.incomplete:
                pipeline.verifier.close_all_sessions()

    def run(self):
        for planned in self.bindings:
            self.execute(planned)

    def finish(self):
        try:
            check(not self.stopped, "execution-controller-stopped")
            self.custodian.validate_source()
            self._finished = self.guard.finish()
            self.stopped = True
            return self._finished
        except BaseException:
            self.stopped = True
            self.guard.close()
            raise

    def close(self):
        self.stopped = True
        self.guard.close()
        self.journal.close()

    def reconcile(self):
        """Read-only source replay AND retained protocol validation; no authority.

        A new provider/verifier for each pass, no retrieval or protocol rerun.
        Local expected snapshots do not supply an authenticated external anchor.
        """
        check(self.guard.finished and self._finished is not None, "mandatory-finish-required")
        self.custodian.validate_source()
        found = evidence.inspect_journal(self.journal.root, self.journal.directory)
        check(not found.requires_stop and not found.planned_unstarted
              and found.file_hashes == self._finished.file_hashes, "journal-history-conflict")
        evidence._checked_path(self.journal.root, self.records)
        check({p.name for p in self.records.iterdir()} == {p.identity + ".json" for p in self.bindings},
              "evidence-coverage-conflict")
        completed = {e["policy_attempt_id"]: e for e in map(planning.read_json, found.events) if e["event_type"] == "completed"}
        projected, hashes, categories, sessions = [], [], {}, set()
        for planned in self.bindings:
            raw = evidence._read(self.records / (planned.identity + ".json"), 1_048_576)
            digest = sha256(raw).hexdigest()
            check(digest == completed[planned.identity]["record_sha256"], "attempt-evidence-changed")
            record = evidence._json(raw)
            check(set(record) == {"schema_version", "source_record", "invocation_id", "reconstruction_category", "protocol"}
                  and record["schema_version"] == VERSION + ":attempt"
                  and record["invocation_id"] == fixture._invocation(self.context, planned), "integrated-record-fields-conflict")
            row, protocol = record["source_record"], record["protocol"]
            check(planning.canonical(protocol) == self.custodian._protocol.get(planned.identity), "retained-protocol-conflict")
            validate_protocol(planned, row, protocol)
            if protocol["establishment"]["session_active"]:
                sid = next(a["session_id"] for a in protocol["receiver_audit"]
                    if a["event_type"] == "session_establishment" and a["decision"] == "accept")
                check(sid not in sessions, "reused-session-identity")
                sessions.add(sid)
            check(row["operations"] == completed[planned.identity]["operations"], "journal-source-count-conflict")
            projection = planning.canonical(row)
            projected.append(recon.RecordedExecution(projection, sha256(projection).hexdigest()))
            hashes.append((planned.identity, digest))
            categories[planned.identity] = record["reconstruction_category"]
        provider = self.custodian.replay_provider()
        verifier = recon.ReplayVerifier(provider, run_id=self.context.run_id, source_id=self.context.source_id)
        result = recon.reconcile_ledger(self.index, projected, verifier=verifier)
        check(result.verified_scope_complete, "source-replay-incomplete")
        for outcome in result.local_outcomes:
            check(categories[outcome.policy_attempt_id] == (outcome.reconstruction.category if outcome.reconstruction else None),
                  "reconstruction-classification-conflict")
        return ExecutionAssessment(result, tuple(hashes), len(hashes), provider.source_readings, found.head_sha256)


class ExecutionController(_NonfinalBoundary, ExecutionEngine):
    """Original isolated, at-most-180-attempt nonfinal entry; unchanged limits."""


def compare_passes(first, second):
    check(type(first) is ExecutionAssessment and type(second) is ExecutionAssessment and first is not second,
          "distinct-execution-assessments-required")
    return dict(consistent=recon.compare_passes(first.reconstruction, second.reconstruction)["consistent"]
        and first.record_hashes == second.record_hashes and first.journal_head == second.journal_head
        and first.protocol_attempts == second.protocol_attempts,
        scope="nonfinal-local-source-replay-and-retained-protocol-only", final_execution_authorized=False,
        authenticated_external_anchor=False, trained_inference_calls=0)

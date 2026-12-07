"""Persistent research custody and independently retained anchor interfaces.

Trusted roles: provisioning/custody owner controls the protected root and MAC key;
execution receives narrow append/read access; verifier receives read-only custody;
anchor owner controls a DIFFERENT key and retention root, inaccessible to writer.
These Python APIs do not enforce separation against malicious same-user Python.
POSIX owner/mode checks supplement, never replace, reviewed account/ACL isolation.
Windows nonfinal qualification may select windows-file-sync-v1 explicitly.
OS ACL provisioning is external; fixture_only never certifies access separation.
No encryption/security claim is made.
All payloads here are protected, including protocol audit and response evidence.
Public output must contain only identities/counts. No generic pickle is accepted.
"""

from dataclasses import asdict
from hashlib import sha256
import hmac
import os
from pathlib import Path
import re
import stat
import sys
from random import Random

from puf_snn.auth.config import AuthConfig
from puf_snn.auth.credential_verifier import CredentialVerifierRecord, InMemoryCredentialVerifierKeyProvider
from puf_snn.auth.stored_credential import StoredCredentialRecord, InMemoryStoredCredentialProvider
from puf_snn.puf.device import Device
from puf_snn.puf.ro_puf import generate_response
from puf_snn.puf.variables import ReadConditions
from puf_snn.reconstruction import HelperData, enroll
from . import correlated_noise_v1 as noise
from . import shared_noise_final_evidence_v1 as ev
from . import shared_noise_final_execution_v1 as execution
from . import shared_noise_final_measurement_v1 as measurement
from . import shared_noise_final_nonfinal_integration_v1 as fixture
from . import shared_noise_final_plan_v1 as plan
from . import shared_noise_final_reconciliation_v1 as recon

VERSION = "shared-noise-final-persistence-v1"
LIMIT = 4 * 1024 * 1024
SHARD = 1024


def environment_identity():
    """Versioned runtime identity; native host qualification remains separate.

    Bind interpreter and actual package entry origins/bytes, in addition to
    recorded package versions. This does not certify the complete native library
    closure, filesystem/CPU behavior or OS environment; freeze/host review must
    supply those independently. No environment is installed or changed here.
    """
    identity = execution.environment_identity()
    artifacts = {}
    for path in {Path(sys.executable).resolve(), Path(getattr(sys, "_base_executable", sys.executable)).resolve()}:
        artifacts[str(path)] = sha256(path.read_bytes()).hexdigest()
    packages = {}
    for name in ("numpy", "galois", "numba", "llvmlite", "jsonschema"):
        module = sys.modules[name]
        path = Path(module.__file__).resolve()
        packages[name] = str(path)
        artifacts[str(path)] = sha256(path.read_bytes()).hexdigest()
    return dict(identity, interpreter=str(Path(sys.executable).resolve()), package_imports=packages, artifacts=artifacts)


class PersistenceError(ValueError):
    """Fixed diagnostic only; never include protected input values."""


def require(ok, code):
    if not ok:
        raise PersistenceError(code)


def safe_root(path, *, fixture_only):
    raw = os.fspath(path)
    require(not raw.startswith(("\\\\", "//")) and ".." not in re.split(r"[/\\]", raw), "unsafe-root")
    result = Path(path).absolute()
    for p in (result, *result.parents):
        require(not p.is_symlink() and not p.is_junction() and p.name.rstrip(" .") == p.name,
                "linked-or-aliased-root")
        require(p.name.casefold() not in ("results", "sim_results", ".git", ".codex", ".agents"),
                "reserved-destination")
    if fixture_only:
        import tempfile
        require(any(result.is_relative_to(p.resolve()) and result != p.resolve()
                    for p in (Path(tempfile.gettempdir()), plan.ROOT / "tmp")), "fixture-root-required")
    else:
        require(os.name == "posix", "strict-posix-host-required")
    return result


def private_directory(path, io):
    path.mkdir(mode=0o700, exist_ok=False)
    io.sync_directory(path.parent)


def checked_private(path, *, fixture_only, directory=False):
    info = path.lstat()
    require(not path.is_symlink() and not path.is_junction(), "linked-protected-path")
    require(stat.S_ISDIR(info.st_mode) if directory else stat.S_ISREG(info.st_mode) and info.st_nlink == 1,
            "unsafe-protected-path")
    if not fixture_only:
        require(os.name == "posix" and info.st_uid == os.geteuid() and not info.st_mode & 0o077,
                "protected-access-policy-conflict")


def mac(key, value):
    require(type(key) is bytes and len(key) == 32, "custody-key-required")
    return hmac.new(key, VERSION.encode() + b"\0" + plan.canonical(value), sha256).hexdigest()


class ProtectedStore:
    """Explicit schema envelopes; exclusive publication; no reopen-as-writer API.

    read_only is an API restriction, not an OS access grant. The host owner must
    separately enforce no-write ACLs for verification and deny writer the anchor
    root/key. A .pending file or interrupted claim is retained and never resumed.
    """

    def __init__(self, root, key, *, fixture_only, read_only=True, durability=None):
        self.root = safe_root(root, fixture_only=fixture_only)
        self.key, self.fixture_only, self.read_only = key, fixture_only, read_only
        mode = durability or ("fixture-process-only" if fixture_only else "directory-fsync")
        # There is intentionally no Windows final-custody adapter yet. Policy
        # review and real ACL qualification must precede changing that contract.
        require(fixture_only or mode == "directory-fsync", "final-custody-policy-review-required")
        self.io = ev.Durability(mode)
        checked_private(self.root, fixture_only=fixture_only, directory=True)

    def __repr__(self):
        return "ProtectedStore(<redacted>)"

    def check_path(self, path, *, directory=False):
        checked_private(path, fixture_only=self.fixture_only, directory=directory)

    def _path(self, kind, identity, ordinal=None, *, create=False):
        require(kind in ("enrollments", "invocations", "protocols", "claims", "anchors"), "unknown-protected-kind")
        require(recon._digest(identity) and (ordinal is None or type(ordinal) is int and ordinal >= 0), "invalid-protected-id")
        parts = [kind] + ([f"{ordinal // SHARD:06d}"] if ordinal is not None else [])
        directory = self.root
        for part in parts:
            directory = directory / part
            if create and not directory.exists():
                private_directory(directory, self.io)
            self.check_path(directory, directory=True)
        return directory / (identity + ".json")

    def put(self, kind, identity, payload, ordinal=None):
        require(not self.read_only, "read-only-custody")
        target = self._path(kind, identity, ordinal, create=True)
        body = dict(version=VERSION, kind=kind, identity=identity, ordinal=ordinal, payload=payload,
                    fixture_only=self.fixture_only)
        envelope = dict(body=body, content_sha256=plan.object_digest(body), mac=mac(self.key, body))
        raw = plan.canonical(envelope)
        require(len(raw) <= LIMIT, "protected-record-cap")
        ev._publish(target.parent, target.name, raw, self.io)
        return sha256(raw).hexdigest()

    def get(self, kind, identity, ordinal=None):
        target = self._path(kind, identity, ordinal)
        require(not target.with_suffix(".json.pending").exists(), "interrupted-protected-publication")
        self.check_path(target)
        obj = ev._json(ev._read(target, LIMIT))
        require(set(obj) == {"body", "content_sha256", "mac"}, "protected-envelope-fields")
        body = obj["body"]
        require(set(body) == {"version", "kind", "identity", "ordinal", "payload", "fixture_only"}
                and (body["version"], body["kind"], body["identity"], body["ordinal"], body["fixture_only"])
                == (VERSION, kind, identity, ordinal, self.fixture_only), "protected-identity-conflict")
        require(obj["content_sha256"] == plan.object_digest(body) and hmac.compare_digest(obj["mac"], mac(self.key, body)),
                "protected-integrity-conflict")
        return body["payload"]


def encode_enrollment(device, material, record, key_provider):
    """Protected-only serialization. Credential/verifier key must never be logged."""
    return dict(version=VERSION, device=asdict(device), population_id=material.population_id,
        enrollment_id=material.enrollment_id, reference=list(material.reference),
        helper_bits=list(material.helper.helper_bits), reconstruction=asdict(material.helper.config),
        credential=material.credential.hex(), verifier={**asdict(record), "tag": record.tag.hex()},
        verifier_key=key_provider.get_key(record.verifier_key_id).hex())


def decode_enrollment(obj):
    require(set(obj) == {"version", "device", "population_id", "enrollment_id", "reference", "helper_bits",
        "reconstruction", "credential", "verifier", "verifier_key"} and obj["version"] == VERSION, "enrollment-fields")
    d = obj["device"]
    require(set(d) == {"device_id", "manufacturing_variation", "aging_state"}, "manufacturing-fields")
    device = Device(d["device_id"], tuple(d["manufacturing_variation"]),
                    tuple(d["aging_state"]) if d["aging_state"] is not None else None)
    helper = HelperData(tuple(obj["helper_bits"]), enrollment_id=obj["enrollment_id"])
    require(plan.canonical(obj["reconstruction"]) == plan.canonical(asdict(helper.config)), "reconstruction-identity")
    material = recon.EnrollmentMaterial(obj["population_id"], device.device_id, obj["enrollment_id"],
        tuple(obj["reference"]), helper, bytes.fromhex(obj["credential"]))
    fields = dict(obj["verifier"])
    fields["tag"] = bytes.fromhex(fields["tag"])
    record = CredentialVerifierRecord(**fields)
    provider = InMemoryCredentialVerifierKeyProvider(record.verifier_key_id, bytes.fromhex(obj["verifier_key"]))
    expected = CredentialVerifierRecord.enroll(device_id=device.device_id, enrollment_id=material.enrollment_id,
        reconstruction_id=helper.config.version, verifier_key_id=record.verifier_key_id,
        credential4=material.credential, key_provider=provider)
    require(record == expected, "verifier-enrollment-conflict")
    return device, material, record, provider


def enrollment_identity(planned):
    b = planned.to_dict()["block"]
    return plan.object_digest({k: b[k] for k in ("population_id", "device_id", "enrollment_id")})


def invocation(context, planned):
    return plan.object_digest(dict(version=VERSION, context=asdict(context), binding=planned.digest))


def source_for(planned):
    b = planned.to_dict()["block"]
    spec = measurement.MeasurementSpec(b["condition"], noise.AttemptIdentity(**b["noise_identity"]), b["common_offset"])
    return fixture.SourceInputs(spec, b["noise_shared_seed_sha256"], tuple(b["reading_seed_sha256"]))


def encode_stored(value):
    if value is None:
        return dict(kind="unavailable")
    if type(value) is not StoredCredentialRecord:
        # An opaque malformed result has no admissible credential. Preserve that
        # original typed disposition; never perform a substitute retrieval.
        return dict(kind="malformed")
    return dict(kind="record", device_id=value.device_id, enrollment_id=value.enrollment_id,
                reconstruction_id=value.reconstruction_id, credential4=value.credential4.hex())


def decode_stored(value):
    if value == {"kind": "unavailable"}:
        return None
    if value == {"kind": "malformed"}:
        return object()
    require(set(value) == {"kind", "device_id", "enrollment_id", "reconstruction_id", "credential4"}
            and value["kind"] == "record", "stored-evidence-fields")
    return StoredCredentialRecord(value["device_id"], value["enrollment_id"], value["reconstruction_id"],
                                  bytes.fromhex(value["credential4"]))


class _RetrievalMembership:
    def __init__(self, custodian):
        self.custodian = custodian

    def __contains__(self, identity):
        p = self.custodian.index.attempts.get(identity)
        if p is None or p.to_dict()["attempt"]["policy"] != recon.T:
            return False
        try:
            path = self.custodian.store_files._path("invocations", identity, p.to_dict()["attempt"]["execution_index"])
            return path.exists()
        except FileNotFoundError:
            return False


class PersistentCustodian:
    """Catalog supplied by provisioning owner; execution never makes enrollments.

    One current device is cached. Invocation claims are durably reserved before
    lookup; original result is published before return. Recovery is read-only.
    A process death between claim and result means unknown work, never a retry.
    """

    def __init__(self, index, context, store, catalog, source_boundary, *, writer=False):
        require(type(index) is recon.ScheduleIndex, "custody-context-required")
        ev.planned_type_for(context)
        require(type(context) is ev.JournalContext or index._final_checked and not store.fixture_only,
                "final-custody-validated-plan-required")
        require((context.config_sha256, context.plan_sha256) == (index.config_sha256, index.plan_sha256), "custody-plan-conflict")
        self.index, self.context, self.store_files, self.catalog = index, context, store, dict(catalog)
        self.boundary, self.writer = source_boundary, writer
        self.bindings = tuple(sorted(index.attempts.values(), key=lambda p: p.to_dict()["attempt"]["execution_index"]))
        require(set(self.catalog) == {enrollment_identity(p) for p in self.bindings}, "custody-catalog-coverage")
        self.custody_id = plan.object_digest(self.catalog)
        self._current, self._retrievals = None, _RetrievalMembership(self)
        self.authentication = AuthConfig.load(execution.AUTH_PATH)
        self.select(self.bindings[0])

    def __repr__(self):
        return "PersistentCustodian(<redacted>)"

    def select(self, planned):
        identity = enrollment_identity(planned)
        if identity != self._current:
            obj = self.store_files.get("enrollments", identity)
            require(plan.object_digest(obj) == self.catalog[identity], "enrollment-catalog-conflict")
            self.device, self.enrollment, self.verifier_record, self.key_provider = decode_enrollment(obj)
            self.store = InMemoryStoredCredentialProvider((StoredCredentialRecord(self.device.device_id,
                self.enrollment.enrollment_id, self.enrollment.helper.config.version, self.enrollment.credential),))
            self._current = identity

    def validate_source(self):
        self.boundary.live()

    def validate(self, request, planned):
        require(self.index.attempts.get(planned.identity) == planned and request.context == self.context
            and request.planned == ev.planned_for(self.context, planned)
            and request.invocation_id == invocation(self.context, planned), "custody-binding-conflict")
        self.select(planned)

    def inputs_for(self, request):
        require(self.writer and not self.store_files.read_only, "read-only-custody")
        planned = self.index.attempts[request.planned.policy_attempt_id]
        self.validate(request, planned)
        ordinal = planned.to_dict()["attempt"]["execution_index"]
        identity = planned.identity
        self.store_files.put("claims", identity, dict(invocation_id=request.invocation_id), ordinal)
        stored, retrieval = None, None
        if request.planned.policy == recon.T:
            stored = self.store.get_credential(device_id=self.device.device_id, enrollment_id=self.enrollment.enrollment_id,
                reconstruction_id=self.enrollment.helper.config.version)
        payload = dict(invocation_id=request.invocation_id, context=asdict(self.context), binding=planned.digest,
            enrollment_id=enrollment_identity(planned), source=asdict(source_for(planned)),
            stored=encode_stored(stored) if request.planned.policy == recon.T else None)
        self.store_files.put("invocations", identity, payload, ordinal)
        if request.planned.policy == recon.T:
            retrieval = ev.InvocationRetrievalEvidence(request, stored, plan.object_digest(payload))
        return ev.ProtectedInputs(request, recon.ReplayInputs(planned.digest, self.context.run_id,
            self.context.source_id, self.enrollment, (), stored), self.device, source_for(planned), retrieval)

    def retain_protocol(self, identity, raw):
        p = self.index.attempts[identity]
        self.store_files.put("protocols", identity, dict(invocation_id=invocation(self.context, p),
            protocol=ev._json(raw)), p.to_dict()["attempt"]["execution_index"])

    def retained(self, planned):
        self.select(planned)
        ordinal = planned.to_dict()["attempt"]["execution_index"]
        obj = self.store_files.get("invocations", planned.identity, ordinal)
        claim = self.store_files.get("claims", planned.identity, ordinal)
        require(set(obj) == {"invocation_id", "context", "binding", "enrollment_id", "source", "stored"}
            and claim == dict(invocation_id=invocation(self.context, planned))
            and obj["context"] == asdict(self.context) and obj["binding"] == planned.digest
            and obj["invocation_id"] == claim["invocation_id"]
            and obj["enrollment_id"] == enrollment_identity(planned)
            and obj["source"] == plan.read_json(plan.canonical(asdict(source_for(planned)))), "retained-invocation-conflict")
        stored = decode_stored(obj["stored"]) if planned.to_dict()["attempt"]["policy"] == recon.T else None
        require(stored is not None or obj["stored"] in (None, {"kind": "unavailable"}), "unexpected-stored-evidence")
        return stored

    def protocol(self, planned):
        obj = self.store_files.get("protocols", planned.identity, planned.to_dict()["attempt"]["execution_index"])
        require(set(obj) == {"invocation_id", "protocol"} and obj["invocation_id"] == invocation(self.context, planned),
                "retained-protocol-binding")
        return obj["protocol"]

    def audit_enrollments(self):
        for identity, expected in self.catalog.items():
            obj = self.store_files.get("enrollments", identity)
            require(plan.object_digest(obj) == expected, "enrollment-catalog-conflict")
            decode_enrollment(obj)

    def replay_provider(self):
        return PersistentReplayProvider(self)


class PersistentReplayProvider:
    def __init__(self, custodian):
        self.custodian, self.source_readings = custodian, 0
        self.reference_regenerations, self.helper_regenerations = 0, 0
        self._enrollments_checked = set()

    def inputs_for(self, planned):
        c = self.custodian
        stored = c.retained(planned)
        identity = enrollment_identity(planned)
        if identity not in self._enrollments_checked:
            # Noiseless enrollment replay uses persisted manufacturing, not a
            # new manufacturing/enrollment/credential stream. Zero sigma consumes
            # no Gaussian draws; this isolated RNG is never a reserved seed.
            reference = generate_response(c.device, noise.PAIRS, noise.NOMINAL_FREQUENCY,
                ReadConditions(0., 0.), rng=Random(0))
            self.reference_regenerations += 1
            require(reference == c.enrollment.reference, "enrollment-reference-regeneration-conflict")
            helper = enroll(reference, c.enrollment.credential, enrollment_id=c.enrollment.enrollment_id)
            self.helper_regenerations += 1
            require(helper == c.enrollment.helper, "enrollment-helper-regeneration-conflict")
            self._enrollments_checked.add(identity)
        source = source_for(planned)
        readings = []
        if planned.to_dict()["attempt"]["policy"] != recon.T:
            shared = noise.generate_shared_disturbance(source.spec.identity)
            for r in range(1 if planned.to_dict()["attempt"]["policy"] == recon.S else 3):
                readings.append(noise.measure_indexed(c.device, source.spec.noise_config, source.spec.identity, shared, r).response)
                self.source_readings += 1
        return recon.ReplayInputs(planned.digest, c.context.run_id, c.context.source_id, c.enrollment, tuple(readings), stored)


class SourceBoundary:
    """Reviewed trusted-process boundary, not hostile Python containment.

    Full SHA256 pre/checkpoint/post; immutable expected file list/environment;
    per-attempt metadata plus exact imported file origins. Strict execution MUST
    import project modules from the protected snapshot. Fixture working-tree
    mode is explicit and cannot qualify a final host. Same-user metadata forgery,
    in-memory monkeypatches and malicious native code require OS isolation/review.
    """

    def __init__(self, root, snapshot, *, fixture_only):
        self.root, self.snapshot, self.fixture_only = Path(root).resolve(), snapshot, fixture_only
        self.identity = plan.object_digest(snapshot)
        self._metadata = None
        self.full_checks = 0
        if not fixture_only:
            self.validate_access()
        self.full()

    def validate_access(self):
        require(os.name == "posix" and not os.access(self.root, os.W_OK)
            and all(not os.access(self.root / p, os.W_OK) for p in self.snapshot["files"]),
            "protected-read-only-execution-snapshot-required")

    def _imports(self):
        result = {}
        for name, module in tuple(sys.modules.items()):
            path = getattr(module, "__file__", None)
            if name == "puf_snn" or name.startswith("puf_snn."):
                require(path is not None, "import-origin-missing")
                location = Path(path).resolve()
                require(location.is_relative_to(self.root / "src/python"), "import-origin-conflict")
                relative = location.relative_to(self.root).as_posix()
                require(relative in self.snapshot["files"], "unfrozen-project-import")
                result[name] = relative
        return result

    def _stats(self):
        result = {}
        for name in self.snapshot["files"]:
            path = self.root / name
            require(not path.is_symlink() and not path.is_junction(), "linked-source")
            info = path.stat()
            result[name] = (info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns, info.st_ctime_ns)
        return result

    def full(self):
        require(set(self.snapshot) == {"files", "environment"} and plan.object_digest(self.snapshot) == self.identity,
                "source-snapshot-conflict")
        before = self._stats()
        require(all(sha256((self.root / p).read_bytes()).hexdigest() == h for p, h in self.snapshot["files"].items()),
                "source-content-conflict")
        require(environment_identity() == self.snapshot["environment"], "environment-conflict")
        origins = self._imports()
        require(before == self._stats(), "source-changed-during-validation")
        if self._metadata is not None:
            require(before == self._metadata and origins == self._origins, "source-boundary-changed")
        self._metadata, self._origins = before, origins
        self.full_checks += 1

    def live(self):
        require(self._stats() == self._metadata and self._imports() == self._origins, "source-boundary-changed")


class AnchorRetention:
    """Separate owner/service API. No writer-supplied authenticated=True flag.

    observe is a trusted read-only inspection callback, supplied by retention
    process code, NOT execution writer. The returned proposal must match those
    observed bytes. Verification requires this trusted store, its out-of-band key
    and an expected run/initial binding. Receipt copies in the run are insufficient.
    Fixture keys/owners test plumbing only and are always labeled fixture_only.
    """

    def __init__(self, store, run_binding):
        self.store, self.run_binding = store, run_binding
        self.identity = plan.object_digest(run_binding)

    def retain(self, proposed, observe):
        observed = observe()
        require(observed == proposed and proposed["binding"] == self.run_binding, "anchor-observation-conflict")
        sequence = proposed["checkpoint"]
        require(type(sequence) is int and sequence >= 0, "anchor-checkpoint-conflict")
        previous = None
        if sequence:
            previous = plan.object_digest(self.verify(sequence - 1))
        body = dict(version=VERSION + ":anchor", fixture_only=self.store.fixture_only,
            retention_identity=self.identity, previous=previous, observation=observed)
        self.store.put("anchors", plan.object_digest(dict(run=self.identity, checkpoint=sequence)), body)
        return body

    def verify(self, sequence):
        body = self.store.get("anchors", plan.object_digest(dict(run=self.identity, checkpoint=sequence)))
        require(set(body) == {"version", "fixture_only", "retention_identity", "previous", "observation"}
            and body["version"] == VERSION + ":anchor" and body["fixture_only"] == self.store.fixture_only
            and body["retention_identity"] == self.identity and body["observation"]["binding"] == self.run_binding
            and body["observation"]["checkpoint"] == sequence, "anchor-binding-conflict")
        return body

    def verify_chain(self, observations):
        previous = None
        for i, observation in enumerate(observations):
            body = self.verify(i)
            require(body["previous"] == previous and body["observation"] == observation, "anchor-chain-conflict")
            previous = plan.object_digest(body)
        return previous

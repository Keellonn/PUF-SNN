"""Segmented production-path candidate with a permanently disabled final entry.

Reusable engine/storage/acceptance mechanics consume validated schedules. The only
enabled provisioning/entry adapter is isolated nonfinal research input. No final
authorization, completion marker, reserved RNG or bootstrap call exists here.
Immutable Task 8 journals and Task 12 guards operate per bounded segment. Global
bindings remain unchanged; segment journal indices are explicitly LOCAL indices.
Segment descriptors bind offset, full plan, original binding digest and predecessor.
"""

from collections import Counter
from dataclasses import asdict, dataclass, field, replace
from datetime import datetime, timezone
from hashlib import sha256
import os
from pathlib import Path
import shutil
import sys
import time
from types import MappingProxyType

from . import shared_noise_final_analysis_v1 as analysis
from . import shared_noise_final_evidence_v1 as ev
from . import shared_noise_final_execution_v1 as execution
from . import shared_noise_final_incremental_guard_v1 as incremental
from . import shared_noise_final_plan_v1 as plan
from . import shared_noise_final_reconciliation_v1 as recon
from . import shared_noise_final_persistence_v1 as custody

VERSION = "shared-noise-final-production-v1"
SEGMENT_ATTEMPTS = 512
require = custody.require


def reserved_execution(*args, **kwargs):
    raise custody.PersistenceError("reserved-execution-disabled-pending-reviewed-authorization-and-qualified-host")


def reserved_analysis_handoff(*args, **kwargs):
    # Deliberately no call into analyze_final/bootstrap, even for complete input.
    raise custody.PersistenceError("reserved-analysis-disabled-pending-reviewed-authorization")


def publish(directory, name, value, io):
    ev._publish(directory, name, plan.canonical(value), io)


def read(path, limit=128 * 1024 * 1024):
    return ev._json(ev._read(Path(path), limit))


def current_snapshot():
    # Close the adapter import set BEFORE a SourceBoundary captures origins.
    # These imports define contracts only; they never prepare or sample a study.
    from . import shared_noise_final_candidate_v1
    from . import shared_noise_checkpoint_candidate_v1
    paths = set(execution.SOURCE_PATHS)
    paths.update({"tools/run_shared_noise_production_fixture_v1.py", "tools/profile_desktop_final_readiness_v1.py"})
    paths.update({"tools/run_shared_noise_windows_v1.py", "tools/shared_noise_windows_ops_v1.py",
                  "tools/run_shared_noise_guarded_regressions_v1.py"})
    paths.update({"tools/run_shared_noise_final_candidate_v1.py", "tools/shared_noise_candidate_ops_v1.py",
                  "tools/run_shared_noise_incremental_candidate_v1.py"})
    paths.update("src/python/puf_snn/experiments/"+name for name in (
        "shared_noise_final_journal_v1.py", "shared_noise_checkpoint_candidate_v1.py",
        "shared_noise_final_contracts_v1.py", "shared_noise_final_candidate_v1.py",
        "shared_noise_final_reporting_v1.py"))
    paths.update({"schemas/shared-noise-final-plan-v1.schema.json", "schemas/shared-noise-final-config-v1.schema.json"})
    paths.update({"configs/shared_noise_final_v1.json", "docs/archive/week8-three-arm-auth-tests.patch",
                  "docs/week11/week11-final-correlated-noise-study-specification-v1-proposed.md"})
    for name, module in tuple(sys.modules.items()):
        if name == "puf_snn" or name.startswith("puf_snn."):
            path = getattr(module, "__file__", None)
            if path:
                location = Path(path).resolve()
                require(location.is_relative_to(plan.ROOT), "foreign-project-import")
                paths.add(location.relative_to(plan.ROOT).as_posix())
    return dict(files={p: sha256((plan.ROOT / p).read_bytes()).hexdigest() for p in sorted(paths)},
                environment=custody.environment_identity())


def _freeze(root, snapshot, io):
    custody.private_directory(root, io)
    for name, digest in snapshot["files"].items():
        path = root / name
        relative = Path(name)
        require(not relative.is_absolute() and ".." not in relative.parts, "snapshot-path-conflict")
        current = root
        for part in relative.parts[:-1]:
            current = current / part
            if not current.exists():
                custody.private_directory(current, io)
        raw = (plan.ROOT / name).read_bytes()
        require(sha256(raw).hexdigest() == digest, "source-changed-during-freeze")
        ev._publish(path.parent, path.name, raw, io)


def verify_snapshot(root, snapshot):
    expected = set(snapshot["files"])
    actual = {p.relative_to(root).as_posix() for p in root.rglob("*") if p.is_file()}
    require(actual == expected, "snapshot-coverage-conflict")
    for name, expected_hash in snapshot["files"].items():
        raw = ev._read(root / name, 4 * 1024 * 1024)
        require(sha256(raw).hexdigest() == expected_hash, "snapshot-content-conflict")


def prepare_nonfinal(bundle, protected_root, key, *, trials=1, segment_attempts=SEGMENT_ATTEMPTS,
                     durability="fixture-process-only"):
    """ONLY isolated provisioning entry. No final config or planner is loaded."""
    require(type(segment_attempts) is int and 1 <= segment_attempts <= SEGMENT_ATTEMPTS, "segment-resource-bound")
    bundle = custody.safe_root(bundle, fixture_only=True)
    protected_root = custody.safe_root(protected_root, fixture_only=True)
    require(bundle != protected_root and not bundle.is_relative_to(protected_root)
            and not protected_root.is_relative_to(bundle), "separate-custody-root-required")
    require(not bundle.exists() and not protected_root.exists(), "new-namespaces-required")
    require(durability in ("fixture-process-only", "windows-file-sync-v1"), "nonfinal-policy-required")
    io = ev.Durability(durability)
    custody.private_directory(bundle, io)
    custody.private_directory(protected_root, io)
    custody.private_directory(bundle / "segments", io)
    index = execution.nonfinal_schedule(trials)
    original = execution.ExecutionCustodian(index, run_id="fixture-persistent-production-run")
    snapshot = current_snapshot()
    boundary = custody.SourceBoundary(plan.ROOT, snapshot, fixture_only=True)
    context = ev.JournalContext("fixture-persistent-production", "fixture-persistent-production", "fixture-persistent-production",
        boundary.identity, index.config_sha256, index.plan_sha256, "fixture-persistent-production-run")
    store = custody.ProtectedStore(protected_root, key, fixture_only=True, read_only=False, durability=durability)
    identity = custody.enrollment_identity(original.bindings[0])
    enrollment = custody.encode_enrollment(original.device, original.enrollment, original.verifier_record, original.key_provider)
    store.put("enrollments", identity, enrollment)
    catalog = {identity: plan.object_digest(enrollment)}
    metadata = dict(version=VERSION, fixture_only=True, durability=durability,
        power_loss_safety_established=False, context=asdict(context), snapshot=snapshot,
        configuration=execution.configuration(trials), catalog=catalog, custody_id=plan.object_digest(catalog),
        segment_attempts=segment_attempts, schedule=[p.to_dict() for p in original.bindings])
    _freeze(bundle / "source", snapshot, io)
    publish(bundle, "run.json", metadata, io)
    return open_bundle(bundle, protected_root, key, writer=True)


def open_bundle(bundle, protected_root, key, *, writer=False):
    bundle = custody.safe_root(bundle, fixture_only=True)
    metadata = read(bundle / "run.json")
    require(set(metadata) == {"version", "fixture_only", "durability", "power_loss_safety_established", "context", "snapshot",
        "configuration", "catalog", "custody_id", "segment_attempts", "schedule"}
        and metadata["version"] == VERSION and metadata["fixture_only"] is True
        and metadata["durability"] in ("fixture-process-only", "windows-file-sync-v1")
        and metadata["power_loss_safety_established"] is False,
        "nonfinal-bundle-required")
    require(type(metadata["segment_attempts"]) is int and 1 <= metadata["segment_attempts"] <= SEGMENT_ATTEMPTS,
            "segment-resource-bound")
    bindings = tuple(recon.PlannedAttempt(p["config_sha256"], p["plan_sha256"],
        plan.canonical(p["block"]), plan.canonical(p["attempt"])) for p in metadata["schedule"])
    # Preserve the ORIGINAL Task 13 boundary. Its bounds are never enlarged.
    index, ordered = execution._isolated_schedule(recon.ScheduleIndex(bindings))
    require(metadata["configuration"] == plan.read_json(plan.canonical(execution.configuration(len(ordered) // 18))),
            "configuration-content-conflict")
    context = ev.JournalContext(**metadata["context"])
    require(context.source_id == plan.object_digest(metadata["snapshot"])
            and metadata["custody_id"] == plan.object_digest(metadata["catalog"]), "run-identity-conflict")
    verify_snapshot(bundle / "source", metadata["snapshot"])
    boundary = custody.SourceBoundary(plan.ROOT, metadata["snapshot"], fixture_only=True)
    store = custody.ProtectedStore(protected_root, key, fixture_only=True, read_only=not writer,
                                   durability=metadata["durability"])
    source = custody.PersistentCustodian(index, context, store, metadata["catalog"], boundary, writer=writer)
    source.audit_enrollments()
    # The file retains the complete plan. After validation, keep the immutable
    # indexed bindings rather than a second full deserialized schedule graph.
    return Bundle(bundle, {k: v for k, v in metadata.items() if k != "schedule"}, source)


class SegmentGuard:
    """Translate global indices to bounded journal indices; no changed identities."""
    def __init__(self, guard, bindings):
        self.inner = guard
        self.local = {p.identity: replace(ev.planned_for(guard._context, p), execution_index=i) for i, p in enumerate(bindings)}

    @property
    def stopped(self):
        return self.inner.stopped

    @property
    def finished(self):
        return self.inner.finished

    def start(self, context, attempt):
        return self.inner.start(context, self.local[attempt.policy_attempt_id])

    def complete(self, attempt, **kwargs):
        return self.inner.complete(self.local[attempt.policy_attempt_id], **kwargs)

    def fault(self, attempt, **kwargs):
        return self.inner.fault(self.local[attempt.policy_attempt_id], **kwargs)

    def close(self):
        return self.inner.close()

    def finish(self):
        return self.inner.finish()


class SegmentEngine(execution.ExecutionEngine):
    def __init__(self, bundle, ordinal, bindings, previous):
        self.bundle, self.custodian = bundle, bundle.custodian
        self.context, self.bindings, self.index = self.custodian.context, tuple(bindings), self.custodian.index
        self._planned = MappingProxyType({p.identity: p for p in bindings})
        self._specs = {p.identity: ev.planned_for(self.context, p) for p in bindings}
        root = bundle.root / "segments" / f"{ordinal:06d}"
        custody.private_directory(root, bundle.io)
        self.records = root / "fixture-evidence-records"
        custody.private_directory(self.records, bundle.io)
        specs = tuple(replace(self._specs[p.identity], execution_index=i) for i, p in enumerate(bindings))
        self.journal = getattr(bundle, "journal_class", ev.FixtureJournal).create(root, root / "fixture-evidence-journal", self.context, specs,
                                                durability=bundle.io.mode, io=bundle.io)
        self.guard = SegmentGuard(incremental.IncrementalGuard(self.journal, self.context, specs), bindings)
        self.stopped, self.schedule_lookups, self._finished = False, 0, None
        self.descriptor = dict(ordinal=ordinal, offset=bindings[0].to_dict()["attempt"]["execution_index"],
            previous=previous, bindings=[p.digest for p in bindings], header_sha256=sha256(self.guard.inner._header_raw).hexdigest())
        publish(root, "segment.json", self.descriptor, bundle.io)

    def invocation_for(self, planned):
        return custody.invocation(self.context, planned)

    def source_for(self, planned):
        return custody.source_for(planned)

    def publish_attempt(self, planned, raw):
        ev._publish(self.records, planned.identity + ".json", raw, self.journal.io)

    def seal_segment(self):
        found = self.finish()
        receipt = dict(descriptor=self.descriptor, head=found.head_sha256, events=len(found.events),
            attempts=[(p.identity, sha256(ev._read(self.records / (p.identity + ".json"), custody.LIMIT)).hexdigest())
                      for p in self.bindings], protected_manifest_id=protected_segment_identity(self.custodian, self.bindings))
        publish(self.journal.root, "receipt.json", receipt, self.journal.io)
        return plan.object_digest(receipt)


@dataclass(frozen=True)
class ResourceLimits:
    max_attempts: int = 180
    seconds: float = 300.
    max_bytes: int = 1024 ** 3
    max_files: int = 10000
    min_free_bytes: int = 2 * 1024 ** 3
    max_process_bytes: int = 4 * 1024 ** 3

    def __post_init__(self):
        require(type(self.max_attempts) is int and 1 <= self.max_attempts <= 180
            and all(type(x) is int and x > 0 for x in
                (self.max_bytes, self.max_files, self.min_free_bytes, self.max_process_bytes))
            and type(self.seconds) in (int, float) and 0 < self.seconds <= 300, "nonfinal-resource-limits-required")


def process_bytes():
    if os.name == "nt":
        import ctypes
        from ctypes import wintypes
        class Counters(ctypes.Structure):
            _fields_ = [("cb", wintypes.DWORD), ("PageFaultCount", wintypes.DWORD)] + [
                (name, ctypes.c_size_t) for name in ("PeakWorkingSetSize", "WorkingSetSize", "QuotaPeakPagedPoolUsage",
                "QuotaPagedPoolUsage", "QuotaPeakNonPagedPoolUsage", "QuotaNonPagedPoolUsage", "PagefileUsage",
                "PeakPagefileUsage", "PrivateUsage")]
        counters = Counters()
        counters.cb = ctypes.sizeof(counters)
        kernel = ctypes.WinDLL("kernel32", use_last_error=True)
        kernel.GetCurrentProcess.restype = wintypes.HANDLE
        psapi = ctypes.WinDLL("psapi", use_last_error=True)
        psapi.GetProcessMemoryInfo.argtypes = [wintypes.HANDLE, ctypes.c_void_p, wintypes.DWORD]
        require(psapi.GetProcessMemoryInfo(kernel.GetCurrentProcess(), ctypes.byref(counters), counters.cb), "resource-monitor-unavailable")
        return max(counters.PeakWorkingSetSize, counters.PeakPagefileUsage, counters.PrivateUsage)
    import resource
    return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss * (1 if sys.platform == "darwin" else 1024)


class Bundle:
    def __init__(self, root, metadata, custodian):
        self.root, self.metadata, self.custodian = root, metadata, custodian
        self.io, self.active = custodian.store_files.io, None
        self.bindings = custodian.bindings
        self.started_at, self.stopped = time.monotonic(), False
        self.peaks = dict(bytes=0, files=0, process_bytes=0)
        self._usage = None

    def resources(self, limits):
        require(type(limits) is ResourceLimits, "explicit-resource-limits-required")
        if self._usage is None:
            # One preexecution inventory, then account every owned immutable
            # publication. No per-attempt whole-tree walk or schedule membership
            # scan. Exclusive namespace ownership is part of the host contract.
            size, count = 0, 0
            for root in (self.root, self.custodian.store_files.root):
                for path in root.rglob("*"):
                    if path.is_file():
                        size, count = size + path.stat().st_size, count + 1
            self._usage = [size, count]
            original = self.io.publish
            def accounted(pending, target):
                added = pending.stat().st_size
                require(self._usage[0] + added <= limits.max_bytes and self._usage[1] + 1 <= limits.max_files,
                        "publication-resource-limit-stop")
                original(pending, target)
                self._usage[0] += added
                self._usage[1] += 1
            self.io.publish = accounted
        size, count = self._usage
        memory = process_bytes()
        self.peaks = {k: max(self.peaks[k], v) for k, v in dict(bytes=size, files=count, process_bytes=memory).items()}
        require(len(self.bindings) <= limits.max_attempts and time.monotonic() - self.started_at <= limits.seconds
            and size <= limits.max_bytes and count <= limits.max_files and memory <= limits.max_process_bytes
            and shutil.disk_usage(self.root).free >= limits.min_free_bytes, "resource-limit-stop")

    def begin(self):
        require(self.custodian.writer and not self.stopped and self.active is None, "new-writer-required")
        # Exclusive run-wide tombstone. It is NEVER removed, even on success.
        ev._publish(self.root, "execution-claim.json", plan.canonical(dict(version=VERSION)), self.io)
        self.custodian.boundary.full()
        count = self.metadata["segment_attempts"]
        self.active = SegmentEngine(self, 0, self.bindings[:count], None)

    def binding(self):
        first = read(self.root / "segments/000000/segment.json")
        return dict(run_id=self.custodian.context.run_id, source_id=self.custodian.context.source_id,
            configuration_id=self.custodian.index.config_sha256, plan_id=self.custodian.index.plan_sha256,
            custody_id=self.custodian.custody_id, metadata_sha256=sha256(ev._read(self.root / "run.json", 128*1024*1024)).hexdigest(),
            initial_journal_id=first["header_sha256"])

    def run(self, *, retain_checkpoint, limits, progress=None, checkpoint_observer=None,
            checkpoint_progress=False, terminal_progress=None, liveness=None):
        """Retention callback is transport only; acceptance reopens trusted store.

        Fixture workflow runs it in a DIFFERENT interpreter. Production transport
        must cross reviewed owner/account boundary. No retained receipt => stop.
        """
        require(self.active is not None and not self.stopped and callable(retain_checkpoint), "begun-writer-required")
        try:
            observer = checkpoint_observer or (lambda terminal: observe(self, terminal=terminal))
            last_progress = time.monotonic()
            self.resources(limits)
            retain_checkpoint(observer(False))
            ordinal, previous = 0, None
            while self.active is not None:
                engine = self.active
                for p in engine.bindings:
                    if liveness is not None:
                        liveness()
                    self.resources(limits)
                    engine.execute(p)
                    self.resources(limits)
                    row = dict(completed=p.to_dict()["attempt"]["execution_index"] + 1,
                            planned=len(self.bindings), segment=ordinal,
                            elapsed_seconds=time.monotonic() - self.started_at,
                            resource_peaks=dict(self.peaks), final_analysis_eligible=False)
                    if progress is not None and not checkpoint_progress:
                        progress(row)
                    if terminal_progress is not None and time.monotonic()-last_progress >= 1:
                        terminal_progress(row)
                        last_progress = time.monotonic()
                previous = engine.seal_segment()
                self.custodian.boundary.full()
                offset = engine.descriptor["offset"] + len(engine.bindings)
                terminal = offset == len(self.bindings)
                retain_checkpoint(observer(terminal))
                if progress is not None and checkpoint_progress:
                    progress(dict(row, retained_checkpoint=ordinal+1))
                if terminal:
                    self.active = None
                else:
                    ordinal += 1
                    count = self.metadata["segment_attempts"]
                    self.active = SegmentEngine(self, ordinal, self.bindings[offset:offset + count], previous)
            self.custodian.boundary.full()
            self.stopped = True
        except BaseException as error:
            self.stopped = True
            if self.active is not None:
                self.active.close()
            code = ("resource" if isinstance(error, MemoryError) or isinstance(error, custody.PersistenceError)
                and "resource" in str(error) else "operator_stop" if not isinstance(error, Exception) else "execution-integrity-or-infrastructure")
            try:
                publish(self.root, "disposition.json", dict(version=VERSION, status="incomplete", code=code,
                    timestamp=datetime.now(timezone.utc).isoformat(), automatic_resume_permitted=False,
                    active_segment=None if self.active is None else self.active.descriptor["ordinal"],
                    active_started=0 if self.active is None else len(self.active.journal.states),
                    active_completed=0 if self.active is None else sum(v == "completed" for v in self.active.journal.states.values()),
                    unknown_unrecorded_work_possible=True), self.io)
            except BaseException:
                pass  # Publication uncertainty is evidence, never a repair request.
            # Unknown work is represented by retained lease/pending/unresolved
            # evidence; never repair, retry or regenerate that work.
            raise


def protected_segment_identity(source, bindings):
    digest = sha256()
    for p in bindings:
        ordinal = p.to_dict()["attempt"]["execution_index"]
        for kind in ("claims", "invocations", "protocols"):
            source.store_files.get(kind, p.identity, ordinal)
            path = source.store_files._path(kind, p.identity, ordinal)
            digest.update(bytes.fromhex(sha256(ev._read(path, custody.LIMIT)).hexdigest()))
    return digest.hexdigest()


def protected_coverage(source, completed):
    root = source.store_files.root
    require({p.name for p in root.iterdir()} == {"enrollments"} | (
        {"claims", "invocations", "protocols"} if completed else set()), "protected-namespace-conflict")
    for kind in ("claims", "invocations", "protocols"):
        directory = root / kind
        if not completed:
            continue
        count = 0
        for shard in directory.iterdir():
            require(shard.is_dir() and not shard.is_symlink() and not shard.is_junction(), "protected-shard-conflict")
            files = tuple(shard.iterdir())
            require(0 < len(files) <= custody.SHARD, "protected-shard-bound")
            for path in files:
                p = source.index.attempts.get(path.stem)
                require(p is not None and path.suffix == ".json", "foreign-or-interrupted-protected-record")
                ordinal = p.to_dict()["attempt"]["execution_index"]
                require(ordinal < completed and shard.name == f"{ordinal // custody.SHARD:06d}", "unresolved-protected-attempt")
                count += 1
        require(count == completed, "protected-attempts-missing")


def inspect_segments(bundle, *, terminal, start=0, previous=None, end=None):
    """Bounded raw graphs per segment; global plan/ID index is intentionally O(N)."""
    directories = sorted((bundle.root / "segments").iterdir())
    require(bool(directories) and [p.name for p in directories] == [f"{i:06d}" for i in range(len(directories))],
            "segment-coverage-conflict")
    require(type(start) is int and 0 <= start < len(directories)
            and (start != 0 or previous is None), "segment-range-conflict")
    stop = len(directories) if end is None else end
    require(type(stop) is int and start < stop <= len(directories), "segment-range-conflict")
    offset = start * bundle.metadata["segment_attempts"]
    for ordinal in range(start, stop):
        root = directories[ordinal]
        require(not root.is_symlink() and not root.is_junction(), "linked-segment")
        require({p.name for p in root.iterdir()} == {"segment.json", "fixture-evidence-records", "fixture-evidence-journal"}
            | ({"receipt.json"} if (root / "receipt.json").exists() else set()), "segment-residue")
        descriptor = read(root / "segment.json")
        count = bundle.metadata["segment_attempts"]
        bindings = bundle.bindings[offset:offset + count]
        found = getattr(bundle, "journal_class", ev.FixtureJournal).inspector(root, root / "fixture-evidence-journal")
        expected = dict(ordinal=ordinal, offset=offset, previous=previous, bindings=[p.digest for p in bindings],
                        header_sha256=sha256(found.header).hexdigest())
        require(descriptor == expected, "segment-binding-conflict")
        header = ev._json(found.header)
        require(header["context"] == asdict(bundle.custodian.context) and header["attempts"] == [
            asdict(replace(ev.planned_for(bundle.custodian.context, p), execution_index=i)) for i, p in enumerate(bindings)],
            "segment-header-plan-conflict")
        sealed = (root / "receipt.json").exists()
        require(found.issues == (() if sealed else ("unclean-or-active-writer",))
            and not found.unresolved_started and not found.faulted, "journal-requires-disposition")
        require(sealed or not terminal and ordinal == len(directories) - 1 and not found.events,
                "incomplete-segment")
        if sealed:
            require(not found.planned_unstarted, "segment-missing-attempts")
            attempts = []
            records = root / "fixture-evidence-records"
            require({p.name for p in records.iterdir()} == {p.identity + ".json" for p in bindings}, "attempt-coverage-conflict")
            events = tuple(map(ev._json, found.events))
            for i, p in enumerate(bindings):
                started, completed = events[2*i:2*i+2]
                raw = ev._read(records / (p.identity + ".json"), custody.LIMIT)
                digest = sha256(raw).hexdigest()
                require(started["event_type"] == "started" and completed["event_type"] == "completed"
                    and started["policy_attempt_id"] == completed["policy_attempt_id"] == p.identity
                    and completed["record_sha256"] == digest, "journal-attempt-evidence-conflict")
                attempts.append((p.identity, digest))
            receipt = dict(descriptor=descriptor, head=found.head_sha256, events=len(found.events), attempts=attempts,
                           protected_manifest_id=protected_segment_identity(bundle.custodian, bindings))
            require(plan.canonical(read(root / "receipt.json")) == plan.canonical(receipt), "segment-manifest-conflict")
            previous = plan.object_digest(receipt)
        else:
            require(not any((root / "fixture-evidence-records").iterdir()), "unrecorded-attempt-evidence")
            receipt = None
        yield root, bindings, found, receipt
        offset += len(bindings)
    require(not terminal or start == 0 and stop == len(directories) and offset == len(bundle.bindings),
            "study-schedule-incomplete")


def observe(bundle, *, terminal):
    require(not (bundle.root / "disposition.json").exists(), "incomplete-run-requires-external-disposition")
    if hasattr(bundle, "verify_metadata"):
        bundle.verify_metadata()
    bundle.custodian.boundary.full()
    verify_snapshot(bundle.root / "source", bundle.metadata["snapshot"])
    bundle.custodian.audit_enrollments()
    heads, manifests, events = [], [], 0
    sealed, completed = 0, 0
    for root, bindings, found, receipt in inspect_segments(bundle, terminal=terminal):
        heads.append(dict(segment=root.name, initial=sha256(found.header).hexdigest(), head=found.head_sha256,
                          events=len(found.events)))
        events += len(found.events)
        if receipt is not None:
            manifests.append(plan.object_digest(receipt))
            sealed += 1
            completed += len(bindings)
    protected_coverage(bundle.custodian, completed)
    return dict(binding=bundle.binding(), checkpoint=sealed, terminal=terminal, heads=heads, event_count=events,
                attempt_manifest_id=plan.object_digest(manifests))


def anchor_observations(bundle):
    """Reconstruct every accepted prefix without trusting writer proposals."""
    heads, manifests = [], []
    count = len(tuple((bundle.root / "segments").iterdir()))
    for i, (root, _, found, receipt) in enumerate(inspect_segments(bundle, terminal=True)):
        if i == 0:
            yield dict(binding=bundle.binding(), checkpoint=0, terminal=False,
                heads=[dict(segment="000000", initial=sha256(found.header).hexdigest(), head=sha256(found.header).hexdigest(), events=0)],
                event_count=0, attempt_manifest_id=plan.object_digest([]))
        heads.append(dict(segment=root.name, initial=sha256(found.header).hexdigest(), head=found.head_sha256, events=len(found.events)))
        manifests.append(plan.object_digest(receipt))
        yield dict(binding=bundle.binding(), checkpoint=i+1, terminal=i == count-1,
            heads=list(heads), event_count=sum(h["events"] for h in heads), attempt_manifest_id=plan.object_digest(manifests))


@dataclass(frozen=True)
class ReadOnlyPass:
    reconstruction: recon.ReconciliationAssessment
    observation: dict
    device_records: tuple
    protocol_attempts: int
    source_readings: int
    pass_id: str
    reference_regenerations: int = 0
    helper_regenerations: int = 0
    _origin: object = field(init=False, repr=False, default=None)


_READ_ONLY_PASS = object()


def reconcile(bundle, *, pass_id):
    """Stream protocol/attempt records into unchanged BCH/evaluator contracts."""
    require(not bundle.custodian.writer and type(pass_id) is str and bool(pass_id), "read-only-pass-required")
    before = observe(bundle, terminal=True)
    sessions, categories, protocol_count = set(), {}, 0
    def records():
        nonlocal protocol_count
        for root, bindings, found, receipt in inspect_segments(bundle, terminal=True):
            for p, (_, digest) in zip(bindings, receipt["attempts"]):
                raw = ev._read(root / "fixture-evidence-records" / (p.identity + ".json"), custody.LIMIT)
                require(sha256(raw).hexdigest() == digest, "attempt-changed-during-replay")
                record = ev._json(raw)
                require(set(record) == {"schema_version", "source_record", "invocation_id", "reconstruction_category", "protocol"}
                    and record["schema_version"] == execution.VERSION + ":attempt"
                    and record["invocation_id"] == custody.invocation(bundle.custodian.context, p), "attempt-envelope-conflict")
                row, protocol = record["source_record"], record["protocol"]
                require(protocol == bundle.custodian.protocol(p), "retained-protocol-conflict")
                execution.validate_protocol(p, row, protocol)
                if protocol["establishment"]["session_active"]:
                    sid = next(a["session_id"] for a in protocol["receiver_audit"]
                        if a["event_type"] == "session_establishment" and a["decision"] == "accept")
                    require(sid not in sessions, "reused-session-identity")
                    sessions.add(sid)
                require(row["operations"] == recon.expected_operations(p.to_dict()["attempt"]["policy"]), "actual-operations-conflict")
                categories[p.identity] = record["reconstruction_category"]
                protocol_count += 1
                projection = plan.canonical(row)
                yield recon.RecordedExecution(projection, sha256(projection).hexdigest())
    provider = bundle.custodian.replay_provider()
    verifier = recon.ReplayVerifier(provider, run_id=bundle.custodian.context.run_id, source_id=bundle.custodian.context.source_id)
    result = recon.reconcile_ledger(bundle.custodian.index, records(), verifier=verifier, compact=True)
    require(result.verified_scope_complete, "reconciliation-incomplete")
    for outcome in result.local_outcomes:
        require(categories[outcome.policy_attempt_id] == (outcome.reconstruction.category if outcome.reconstruction else None),
                "incorrect-reconstruction-classification")
    device_records = analysis.paired_records(result.local_outcomes)
    require(observe(bundle, terminal=True) == before, "evidence-changed-during-reconciliation")
    receipt = ReadOnlyPass(result, before, device_records, protocol_count, provider.source_readings, pass_id,
        reference_regenerations=provider.reference_regenerations, helper_regenerations=provider.helper_regenerations)
    object.__setattr__(receipt, "_origin", _READ_ONLY_PASS)
    return receipt


def complete_study_contract(index, outcomes, *, final):
    """Coverage/ordinary-outcome contract, independent of inference authorization.

    `final` selects required ALLOCATION only and grants no authority. Final plan
    certification must come from ScheduleIndex.from_final_plan. No RNG is drawn.
    """
    require(type(index) is recon.ScheduleIndex, "validated-schedule-required")
    expected = index.attempts
    seen, devices, blocks, cells, device_cells = set(), {}, set(), Counter(), Counter()
    for row in outcomes:
        require(type(row) is analysis.AttemptOutcome and row.policy_attempt_id in expected
                and row.policy_attempt_id not in seen and row.execution_status == "completed" and row.fault_code is None,
                "incomplete-or-duplicate-study-attempt")
        planned = expected[row.policy_attempt_id].to_dict()
        b, a = planned["block"], planned["attempt"]
        require((row.config_sha256, row.plan_sha256) == (index.config_sha256, index.plan_sha256)
            and all(getattr(row, k) == b[k] for k in ("population_id", "device_id", "enrollment_id", "condition", "attempt_index", "trial_id"))
            and (row.policy, row.execution_index) == (a["policy"], a["execution_index"]), "study-outcome-plan-conflict")
        seen.add(row.policy_attempt_id)
        require(devices.setdefault(row.device_id, row.population_id) == row.population_id, "study-device-group-conflict")
        blocks.add(row.trial_id)
        cells[row.condition, row.policy] += 1
        device_cells[row.device_id, row.condition, row.policy] += 1
    require(seen == set(expected), "study-attempts-missing")
    require(set(cells) == {(c[0], p) for c in plan.CONDITIONS for p in plan.POLICIES}, "study-condition-policy-coverage")
    if final:
        require(index._final_checked and len(devices) == 120 and len(blocks) == 36000 and len(seen) == 108000
                and set(cells.values()) == {6000} and set(device_cells.values()) == {50}
                and len(Counter(devices.values())) == 20 and set(Counter(devices.values()).values()) == {6},
                "complete-final-study-allocation-required")
    return dict(devices=len(devices), blocks=len(blocks), attempts=len(seen), final_allocation_checked=final)


@dataclass(frozen=True, init=False)
class AcceptedNonfinal:
    records: tuple
    summary: dict
    _origin: object = field(repr=False)

    def __init__(self, *args, **kwargs):
        raise TypeError("two-read-only-passes-required")


_ACCEPTOR = object()


def accept_nonfinal(bundle, first, second, retention):
    require(type(first) is ReadOnlyPass and type(second) is ReadOnlyPass and first is not second
            and first.pass_id != second.pass_id and first._origin is second._origin is _READ_ONLY_PASS,
            "two-distinct-read-only-passes-required")
    require(recon.compare_passes(first.reconstruction, second.reconstruction)["consistent"]
        and first.observation == second.observation == observe(bundle, terminal=True)
        and first.device_records == second.device_records and first.protocol_attempts == second.protocol_attempts,
        "two-pass-conflict")
    require(retention.run_binding == bundle.binding(), "trusted-anchor-run-conflict")
    anchor_head = retention.verify_chain(anchor_observations(bundle))
    counts = complete_study_contract(bundle.custodian.index, first.reconstruction.local_outcomes, final=False)
    result = object.__new__(AcceptedNonfinal)
    object.__setattr__(result, "records", first.device_records)
    object.__setattr__(result, "_origin", _ACCEPTOR)
    object.__setattr__(result, "summary", dict(version=VERSION, fixture_only=True, **counts, read_only_passes=2,
        protocol_attempts=first.protocol_attempts, retained_anchor_head=anchor_head,
        independently_authenticated_final_anchor=False, final_analysis_eligible=False,
        reserved_scientific_attempts=0, reserved_bootstrap_draws=0))
    return result


def verify_complete_study_acceptance(bundle, first, second, retention):
    """Eventual FINAL evidence contract; pure checking, never an execution permit.

    No enabled adapter currently issues a nonfixture Bundle or final pass. Host
    qualification and the later authorization entry must supply that boundary.
    This interface cannot convert fixture anchors into independent authentication
    and cannot call statistical inference or consume a reserved bootstrap stream.
    """
    require(os.name == "posix" and bundle.io.mode == "directory-fsync"
        and bundle.metadata["fixture_only"] is False and retention.store.fixture_only is False
        and bundle.custodian.boundary.fixture_only is False, "strict-independent-final-evidence-required")
    require(not bundle.custodian.writer and type(first) is ReadOnlyPass and type(second) is ReadOnlyPass
        and first is not second and first.pass_id != second.pass_id
        and first._origin is second._origin is _READ_ONLY_PASS, "two-distinct-read-only-passes-required")
    require(first.reconstruction.verified_scope_complete and second.reconstruction.verified_scope_complete
        and not first.reconstruction.issues and not second.reconstruction.issues
        and recon.compare_passes(first.reconstruction, second.reconstruction)["consistent"]
        and first.observation == second.observation == observe(bundle, terminal=True)
        and first.device_records == second.device_records
        and first.protocol_attempts == second.protocol_attempts == 108000
        and first.source_readings == second.source_readings == 144000
        and first.reconstruction.replay_decodes == second.reconstruction.replay_decodes == 72000
        and first.reconstruction.enrollment_check_decodes == second.reconstruction.enrollment_check_decodes == 120,
        "complete-study-replay-and-protocol-verification-required")
    require(first.reference_regenerations == second.reference_regenerations == 120
        and first.helper_regenerations == second.helper_regenerations == 120,
        "complete-enrollment-regeneration-required")
    require(retention.run_binding == bundle.binding(), "trusted-anchor-run-conflict")
    anchor_head = retention.verify_chain(anchor_observations(bundle))
    counts = complete_study_contract(bundle.custodian.index, first.reconstruction.local_outcomes, final=True)
    return dict(version=VERSION + ":evidence-contract", **counts, terminal_anchor=anchor_head,
                statistical_handoff_enabled=False, final_execution_authorized=False)


def nonfinal_statistical_handoff(accepted):
    """Only validated device observations reach the existing mathematical helper.

    No bootstrap and no final inference. Synthetic fixtures can test signed
    estimands through the same helper separately, without execution authority.
    """
    require(type(accepted) is AcceptedNonfinal and accepted._origin is _ACCEPTOR, "accepted-nonfinal-scope-required")
    return analysis.estimands(accepted.records)

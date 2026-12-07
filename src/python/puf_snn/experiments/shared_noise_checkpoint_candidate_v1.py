"""Proposed incremental checkpoint policy; no authorization or recovery API.

Historical bytes are comprehensively reobserved at terminal. Nonterminal checks
inspect only the actual new segment and its protected shard namespace. Each
observer owns a separate live context. No context can be loaded from disk.
"""
from dataclasses import asdict
from hashlib import sha256

from . import shared_noise_final_evidence_v1 as ev
from . import shared_noise_final_execution_v1 as execution
from . import shared_noise_final_persistence_v1 as custody
from . import shared_noise_final_plan_v1 as plan
from . import shared_noise_final_production_v1 as prod
from . import shared_noise_final_reconciliation_v1 as recon

POLICY = "incremental-segments-terminal-full-v1-proposed"
require = custody.require


def validate_segment_records(bundle, root, bindings, receipt):
    """Complete recorded source/protocol bindings; replay remains a final pass."""
    for p, (identity, digest) in zip(bindings, receipt["attempts"]):
        require(identity == p.identity, "checkpoint-attempt-order")
        raw = ev._read(root / "fixture-evidence-records" / (identity + ".json"), custody.LIMIT)
        require(sha256(raw).hexdigest() == digest, "checkpoint-record-changed")
        record = ev._json(raw)
        require(set(record) == {"schema_version", "source_record", "invocation_id", "reconstruction_category", "protocol"}
                and record["schema_version"] == execution.VERSION + ":attempt"
                and record["invocation_id"] == custody.invocation(bundle.custodian.context, p),
                "checkpoint-record-envelope")
        row_raw = plan.canonical(record["source_record"])
        row = recon._parse(recon.RecordedExecution(row_raw, sha256(row_raw).hexdigest()))
        require(row["planned"] == p.to_dict() and row["state"] == "completed" and row["fault_code"] is None
                and row["run_id"] == bundle.custodian.context.run_id
                and row["source_id"] == bundle.custodian.context.source_id
                and row["operations"] == recon.expected_operations(p.to_dict()["attempt"]["policy"]),
                "checkpoint-source-record-binding")
        bundle.custodian.retained(p)  # MAC + claim/invocation/source/enrollment binding
        protocol = bundle.custodian.protocol(p)
        require(record["protocol"] == protocol, "checkpoint-protocol-binding")
        execution.validate_protocol(p, row, protocol)


def protected_range(bundle, start, completed):
    """Inspect namespaces touching new evidence, including shared shard edges.

    Historical shard *names* remain checked. Raw historical records are not
    reopened. Terminal protected_coverage performs the complete namespace audit.
    """
    source = bundle.custodian
    expected_roots = {"enrollments"} | ({"claims", "invocations", "protocols"} if completed else set())
    require({p.name for p in source.store_files.root.iterdir()} == expected_roots, "protected-namespace-conflict")
    if not completed:
        return
    for kind in ("claims", "invocations", "protocols"):
        directory = source.store_files.root / kind
        shards = list(directory.iterdir())
        require({p.name for p in shards} == {f"{i:06d}" for i in range((completed-1)//custody.SHARD+1)}
                and all(p.is_dir() and not p.is_symlink() and not p.is_junction() for p in shards),
                "protected-shard-coverage")
        for ordinal in range(start//custody.SHARD, (completed-1)//custody.SHARD+1):
            lo, hi = ordinal*custody.SHARD, min((ordinal+1)*custody.SHARD, completed)
            expected = {p.identity + ".json" for p in bundle.bindings[lo:hi]}
            require({p.name for p in (directory / f"{ordinal:06d}").iterdir()} == expected,
                    "protected-range-coverage")


class VerifiedPrefix:
    """Bounded O(segments) live state; any refusal permanently poisons context."""
    def __init__(self, bundle):
        self.bundle, self.heads, self.manifests = bundle, [], []
        self.initial = self.binding = None
        self.started = self.closed = self.poisoned = False
        self.metadata_hash = sha256(ev._read(bundle.root / "run.json", getattr(bundle, "metadata_limit", 128*1024**2))).hexdigest()
        self.segment_attempt_visits = 0

    def _integrity(self):
        b = self.bundle
        require(not self.closed and not self.poisoned and not (b.root / "disposition.json").exists(),
                "live-retention-context-required")
        b.custodian.boundary.full()
        prod.verify_snapshot(b.root / "source", b.metadata["snapshot"])
        b.custodian.audit_enrollments()
        require(sha256(ev._read(b.root / "run.json", getattr(b, "metadata_limit", 128*1024**2))).hexdigest()
                == self.metadata_hash, "checkpoint-metadata-changed")

    def _observation(self, terminal):
        return dict(binding=self.binding, checkpoint=len(self.manifests), terminal=terminal,
                    heads=[dict(h) for h in self.heads], event_count=sum(h["events"] for h in self.heads),
                    attempt_manifest_id=plan.object_digest(self.manifests))

    def observe(self, *, terminal):
        try:
            self._integrity()
            b = self.bundle
            if not self.started:
                require(not terminal, "initial-checkpoint-required")
                initial = prod.observe(b, terminal=False)
                require(initial["checkpoint"] == 0 and len(initial["heads"]) == 1
                        and initial["event_count"] == 0, "fresh-retention-context-required")
                self.initial, self.binding, self.started = initial, initial["binding"], True
                return initial
            if terminal:
                # Complete raw observation on writer AND retainer, not cached acceptance.
                observed = prod.observe(b, terminal=True)
                identities = []
                for root, bindings, found, receipt in prod.inspect_segments(b, terminal=True):
                    validate_segment_records(b, root, bindings, receipt)
                    identities.append(plan.object_digest(receipt))
                    self.segment_attempt_visits += len(bindings)
                require(observed["heads"][:len(self.heads)] == self.heads
                        and identities[:len(self.manifests)] == self.manifests
                        and len(identities) == len(self.manifests)+1
                        and observed["binding"] == self.binding, "terminal-historical-prefix-conflict")
                self.heads, self.manifests, self.closed = observed["heads"], identities, True
                return observed
            ordinal = len(self.manifests)
            rows = list(prod.inspect_segments(b, terminal=False, start=ordinal,
                        previous=self.manifests[-1] if self.manifests else None))
            require(len(rows) == 1 and rows[0][3] is not None, "exactly-one-new-segment-required")
            root, bindings, found, receipt = rows[0]
            validate_segment_records(b, root, bindings, receipt)
            completed = receipt["descriptor"]["offset"] + len(bindings)
            require(completed < len(b.bindings), "terminal-full-observation-required")
            protected_range(b, receipt["descriptor"]["offset"], completed)
            self.segment_attempt_visits += len(bindings)
            self.heads.append(dict(segment=root.name, initial=sha256(found.header).hexdigest(),
                                   head=found.head_sha256, events=len(found.events)))
            self.manifests.append(plan.object_digest(receipt))
            return self._observation(False)
        except BaseException:
            self.poisoned = True
            raise


class LiveRetention:
    """A single separate owner process calls this; never restart after loss."""
    def __init__(self, bundle, retention):
        self.prefix, self.retention, self.next = VerifiedPrefix(bundle), retention, 0
        self.poisoned = False

    def retain(self, proposal):
        require(not self.poisoned, "retention-owner-stopped")
        try:
            require(proposal["checkpoint"] == self.next, "retention-contiguous-sequence-required")
            result = self.retention.retain(proposal, lambda: self.prefix.observe(terminal=proposal["terminal"]))
            self.next += 1
            return result
        except BaseException:
            self.poisoned = True
            raise

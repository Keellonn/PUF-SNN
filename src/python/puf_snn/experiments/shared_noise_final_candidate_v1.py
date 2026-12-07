"""Reviewable Windows FINAL adapter with explicit versioned trust policies.

Historical RSA/SID custody remains available. Proposed v2 trusts one real
researcher while retaining exact identities, single use and complete replay.
Importing this module never generates a plan or touches a scientific RNG.
"""
from dataclasses import asdict, replace
from hashlib import sha256
import os
from pathlib import Path
from random import Random
import secrets
import time
import uuid

from . import correlated_noise_v1 as noise
from . import shared_noise_checkpoint_candidate_v1 as checkpoint
from . import shared_noise_final_analysis_v1 as analysis
from . import shared_noise_final_contracts_v1 as contract
from . import shared_noise_final_evidence_v1 as ev
from . import shared_noise_final_persistence_v1 as custody
from . import shared_noise_final_plan_v1 as plan
from . import shared_noise_final_production_v1 as prod
from . import shared_noise_final_reconciliation_v1 as recon
from . import shared_noise_final_reporting_v1 as reporting
from .shared_noise_final_journal_v1 import FinalJournal, FinalJournalContext
from .shared_noise_windows_execution_v1 import population

require = contract.require


class Release:
    """Authenticated externally controlled decisions, never caller booleans."""
    def __init__(self, path, key, *, role):
        import shared_noise_candidate_ops_v1 as ops
        self.ops, self.path, self.key = ops, Path(path), key
        self.value = contract.verified_release(path, key)
        self.binding, self.paths = self.value["binding"], self.value["paths"]
        required_binding = {"source_id", "runtime_id", "configuration_id", "plan_id", "run_id", "output",
                            "host", "limits", "checkpoint_policy", "durability", "custody_id", "anchor_identity", "release_context_sha256"}
        require(set(self.binding) == required_binding and self.binding["limits"] == asdict(ops.FinalLimits())
                and self.binding["checkpoint_policy"] == checkpoint.POLICY
                and self.binding["durability"] == "windows-file-sync-v1", "closed-reviewed-final-binding-required")
        self.operator_sid = ops.sid()
        require(role in self.value["roles"] and self.operator_sid == self.value["roles"][role], "reviewed-real-role-token-required")
        self.trusted_operator = self.value["version"] == contract.TRUSTED_VERSION
        if self.trusted_operator:
            contract.validate_operator(self.value)
        require(self.trusted_operator or (set(self.value["roles"]) == {"supervisor", "setup", "writer", "retainer", "pass-1", "pass-2", "acceptance"}
                and self.value["roles"]["retainer"] != self.value["roles"]["writer"]
                and self.value["roles"]["writer"] not in (self.value["roles"]["pass-1"], self.value["roles"]["pass-2"])),
                "real-access-separation-required")
        require(self.binding["host"] == dict(computer=os.environ.get("COMPUTERNAME"), platform=os.name),
                "reviewed-execution-host-required")
        for name in ("run", "bundle", "protected", "anchors", "control", "source", "ledger", "custody_key",
                     "anchor_key", "verification_key"):
            require(name in self.paths, "complete-reviewed-paths-required")
            ops.path_safe(self.paths[name])
        run = Path(self.paths["run"]).absolute()
        base = plan.ROOT / "results/week-9/will/shared-noise-final-v1"
        require(run.parent == base and run.name == self.binding["run_id"]
                and str(run) == self.binding["output"] and Path(self.paths["bundle"]) == run / "bundle"
                and Path(self.paths["source"]).resolve() == plan.ROOT, "exact-final-output-and-protected-source-required")
        roots = [Path(self.paths[k]).absolute() for k in ("run", "protected", "anchors", "control", "ledger")]
        require(all(a != b and not a.is_relative_to(b) and not b.is_relative_to(a)
                    for i, a in enumerate(roots) for b in roots[i+1:]), "disjoint-evidence-owners-required")
        self.role = role
        self.verify_source()

    def check_access(self, name, path=None, *, directory=False):
        root = Path(self.paths[name]).absolute()
        path = self.ops.path_safe(root if path is None else path)
        require(path == root or path.is_relative_to(root), "access-boundary-path-conflict")
        if not self.trusted_operator:
            policy = self.value["access"][name]
            if path == root:
                expected = [policy["root_security_sha256"]]
            else:
                expected = policy["directory_security_sha256" if directory else "file_security_sha256"]
            require(self.ops.security_identity(path) in expected, "qualified-dacl-identity-conflict")
        else:
            require(self.operator_sid == self.value["access"]["operator_sid"], "reviewed-operator-token-required")
        if directory:
            require(path.is_dir(), "ordinary-directory-required")
        if not directory:
            require(path.is_file() and path.stat().st_nlink == 1, "ordinary-single-link-file-required")

    def verify_source(self):
        self.check_access("source", directory=True)
        snapshot = prod.current_snapshot()
        require(plan.object_digest(snapshot) == self.binding["source_id"]
                and plan.object_digest(snapshot["environment"]) == self.binding["runtime_id"], "reviewed-source-runtime-required")
        for name in snapshot["files"]:
            self.check_access("source", plan.ROOT / name)
        if self.binding["plan_id"] is not None:
            freeze = contract.read(self.value["records"][self.value["gates"]["source-runtime-freeze"]["record"]], contract.CONTROL_LIMIT)
            for name in ("run.json", "plan.json"):
                require(sha256(ev._read(Path(self.paths["bundle"])/name, contract.RUN_LIMIT)).hexdigest()
                        == freeze["prepared_artifacts"][name], "reviewed-prepared-artifact-bytes-required")
        return snapshot

    def key_at(self, name):
        self.check_access(name)
        raw = ev._read(Path(self.paths[name]), 32)
        require(len(raw) == 32, "32-byte-role-key-required")
        return raw

    def permit(self, permit, action):
        self.check_access("ledger", directory=True)
        if self.trusted_operator and action == "prepare-final":
            # Same genuine preparation decision, consumed by the live supervisor
            # before any worker can join. Never create a second authorization.
            value = contract.verify_authority(contract.read(permit, contract.CONTROL_LIMIT), None)
            require(value["action"] == "supervise-prepare" and value["binding"] == self.binding,
                    "bound-supervised-preparation-decision-required")
            claim = contract.read(Path(self.paths["ledger"])/(value["authorization_id"]+".json"), contract.CONTROL_LIMIT)
            require(claim["version"] == contract.TRUSTED_VERSION and claim["permit_sha256"] == contract.digest(value)
                    and claim["binding_sha256"] == contract.digest(self.binding), "consumed-preparation-decision-required")
            from run_shared_noise_final_candidate_v1 import supervisor_live
            live = supervisor_live(Path(self.paths["control"]))
            require(live["binding_sha256"] == contract.digest(self.binding), "same-preparation-supervisor-required")
            return value
        return contract.consume(permit, self.key, binding=self.binding, action=action, ledger=self.paths["ledger"])


class WindowsStore(custody.ProtectedStore):
    """Real Windows DACL contract; never passes fixture_only=True to production."""
    def __init__(self, release, name, key, *, read_only=True):
        self.release, self.name = release, name
        self.root = release.ops.path_safe(release.paths[name])
        self.key, self.fixture_only, self.read_only = key, False, read_only
        self.io = ev.Durability("windows-file-sync-v1")
        self.check_path(self.root, directory=True)

    def check_path(self, path, *, directory=False):
        self.release.check_access(self.name, path, directory=directory)


class WindowsSourceBoundary(custody.SourceBoundary):
    def __init__(self, release, snapshot):
        self.release = release
        super().__init__(plan.ROOT, snapshot, fixture_only=False)

    def validate_access(self):
        self.release.check_access("source", directory=True)
        for name in self.snapshot["files"]:
            self.release.check_access("source", self.root / name)

    def full(self):
        self.validate_access()
        return super().full()


class FinalBundle(prod.Bundle):
    metadata_limit = contract.RUN_LIMIT
    journal_class = FinalJournal

    def verify_metadata(self):
        for name, expected in self.prepared_hashes.items():
            require(sha256(ev._read(self.root / name, contract.RUN_LIMIT)).hexdigest() == expected,
                    "final-prepared-evidence-changed")

    def binding(self):
        first = prod.read(self.root / "segments/000000/segment.json", custody.LIMIT)
        return dict(run_id=self.custodian.context.run_id, source_id=self.custodian.context.source_id,
            configuration_id=self.custodian.index.config_sha256, plan_id=self.custodian.index.plan_sha256,
            custody_id=self.custodian.custody_id, metadata_sha256=self.metadata_sha256,
            initial_journal_id=first["header_sha256"])

    def resources(self, limits):
        from shared_noise_candidate_ops_v1 import FinalLimits
        require(type(limits) is FinalLimits and len(self.bindings) == 108000, "final-only-exact-resources-required")
        require(time.monotonic()-self.started_at <= limits.writer_seconds, "writer-wall-limit-stop")
        # Kernel job caps memory; supervisor samples all owners/host/disk at 1s.
        # Source live checks and per-attempt publications remain unchanged.
        if time.monotonic()-getattr(self, "_last_resource", 0.) >= 1:
            memory = prod.process_bytes()
            require(memory <= limits.process_commit, "writer-memory-stop")
            self.peaks["process_bytes"] = max(self.peaks["process_bytes"], memory)
            self._last_resource = time.monotonic()


def prepare(release, permit):
    """First reserved operation occurs only AFTER the preparation permit claim.

    Plan preparation is a separately authorized phase. Review its retained plan,
    custody catalog and anchors in the execution release before issuing execution
    authorization. Nothing in this function issues either authorization.
    """
    require(release.role == "setup" and release.binding["plan_id"] is None
            and release.binding["custody_id"] is None, "preparation-release-required")
    root, protected = (Path(release.paths[k]) for k in ("run", "protected"))
    require(not root.exists() and protected.is_dir() and not any(protected.iterdir()), "fresh-final-provisioning-required")
    config = plan.StudyConfig.load()
    require(config.digest == release.binding["configuration_id"], "reviewed-configuration-required")
    snapshot = release.verify_source()
    release.permit(permit, "prepare-final")  # consumption before compile/manufacture/enroll
    io = ev.Durability("windows-file-sync-v1")
    custody.private_directory(root, io)
    bundle = root / "bundle"
    custody.private_directory(bundle, io)
    custody.private_directory(bundle / "segments", io)
    scheduled = plan.compile_plan(config)
    # Canonical final validation is the authorized planner pathway, not a fixture limit change.
    index = recon.ScheduleIndex.from_final_plan(config, scheduled)
    store = WindowsStore(release, "protected", release.key_at("custody_key"), read_only=False)
    catalog = {}
    from puf_snn.puf.device import create_device
    from puf_snn.puf.ro_puf import generate_response
    from puf_snn.puf.variables import ReadConditions
    from puf_snn.reconstruction import enroll
    from puf_snn.auth.credential_verifier import CredentialVerifierRecord, InMemoryCredentialVerifierKeyProvider
    for enrollment in scheduled["enrollments"]:
        identity = noise.AttemptIdentity(**enrollment["noise_identity"])
        device = create_device(enrollment["device_id"], 128, 1., rng=Random(noise.derive_seed(identity, noise.MANUFACTURING)))
        reference = generate_response(device, noise.PAIRS, 100, ReadConditions(0, 0),
                                      rng=Random(noise.derive_seed(identity, noise.ENROLLMENT)))
        credential = Random(noise.derive_seed(identity, noise.CREDENTIAL)).getrandbits(32).to_bytes(4, "big")
        helper = enroll(reference, credential, enrollment_id=enrollment["enrollment_id"])
        provider = InMemoryCredentialVerifierKeyProvider("final-independent-verifier", secrets.token_bytes(32))
        verifier = CredentialVerifierRecord.enroll(device_id=device.device_id, enrollment_id=helper.enrollment_id,
            reconstruction_id=helper.config.version, verifier_key_id="final-independent-verifier",
            credential4=credential, key_provider=provider)
        material = recon.EnrollmentMaterial(enrollment["population_id"], device.device_id, helper.enrollment_id,
                                           reference, helper, credential)
        enrollment_id = plan.object_digest({k: enrollment[k] for k in ("population_id", "device_id", "enrollment_id")})
        payload = custody.encode_enrollment(device, material, verifier, provider)
        store.put("enrollments", enrollment_id, payload)
        catalog[enrollment_id] = plan.object_digest(payload)
    context = FinalJournalContext(plan.VERSION, plan.VERSION, contract.VERSION, plan.object_digest(snapshot),
                                  config.digest, scheduled["plan_sha256"], release.binding["run_id"])
    metadata = dict(version=contract.VERSION, fixture_only=False, durability="windows-file-sync-v1",
        checkpoint_policy=checkpoint.POLICY, power_loss_safety_established=False, context=asdict(context),
        snapshot=snapshot, configuration=config.to_dict(), catalog=catalog, custody_id=plan.object_digest(catalog),
        segment_attempts=512, schedule=[p.to_dict() for p in index.attempts.values()])
    require(len(plan.canonical(metadata)) <= contract.RUN_LIMIT, "final-run-envelope-limit")
    prod._freeze(bundle / "source", snapshot, io)
    prod.publish(bundle, "plan.json", scheduled, io)
    prod.publish(bundle, "run.json", metadata, io)
    first = tuple(index.attempts.values())[:512]
    header = FinalJournal.header_builder(context, tuple(replace(FinalJournal.planned_type.from_planned(p), execution_index=i)
        for i,p in enumerate(first)), "windows-file-sync-v1")
    initial_binding = dict(run_id=context.run_id, source_id=context.source_id, configuration_id=config.digest,
        plan_id=index.plan_sha256, custody_id=plan.object_digest(catalog),
        metadata_sha256=sha256((bundle/"run.json").read_bytes()).hexdigest(),
        initial_journal_id=sha256(plan.canonical(header)).hexdigest())
    prod.publish(root, "prepared.json", dict(plan_id=index.plan_sha256, custody_id=plan.object_digest(catalog),
        source_id=context.source_id, run_metadata_sha256=sha256((bundle / "run.json").read_bytes()).hexdigest(),
        initial_binding=initial_binding, anchor_identity=plan.object_digest(dict(path=release.paths["anchors"],
            retention_identity=plan.object_digest(initial_binding))),
        prepared_artifacts={name:sha256((bundle/name).read_bytes()).hexdigest() for name in ("run.json","plan.json")},
        status="PREPARED_INCOMPLETE_PENDING_EXECUTION_REVIEW", scientific_attempts=0), io)


def open_final(release, *, writer=False):
    release.verify_source()
    root = Path(release.paths["bundle"])
    metadata = contract.read(root / "run.json", contract.RUN_LIMIT)
    require(set(metadata) == {"version", "fixture_only", "durability", "checkpoint_policy", "power_loss_safety_established",
        "context", "snapshot", "configuration", "catalog", "custody_id", "segment_attempts", "schedule"}
        and metadata["version"] == contract.VERSION and metadata["fixture_only"] is False
        and metadata["durability"] == "windows-file-sync-v1" and metadata["checkpoint_policy"] == checkpoint.POLICY
        and metadata["segment_attempts"] == 512 and metadata["power_loss_safety_established"] is False,
        "closed-final-metadata-required")
    config = plan.StudyConfig.from_dict(metadata["configuration"])
    require(config.digest == release.binding["configuration_id"], "final-config-release-conflict")
    scheduled = contract.read(root / "plan.json", contract.RUN_LIMIT)
    require(scheduled["plan_sha256"] == release.binding["plan_id"], "reviewed-final-plan-required")
    index = recon.ScheduleIndex.from_final_plan(config, scheduled)
    require(len(index.attempts) == len(metadata["schedule"]) == 108000
            and all(p.to_dict() == row for p, row in zip(index.attempts.values(), metadata["schedule"])),
            "complete-reviewed-run-schedule-required")
    context = FinalJournalContext(**metadata["context"])
    require((context.run_id, context.source_id, context.config_sha256, context.plan_sha256)
            == (release.binding["run_id"], release.binding["source_id"], config.digest, index.plan_sha256)
            and metadata["custody_id"] == release.binding["custody_id"] == plan.object_digest(metadata["catalog"]),
            "final-run-custody-binding-conflict")
    prod.verify_snapshot(root / "source", metadata["snapshot"])
    store = WindowsStore(release, "protected", release.key_at("custody_key"), read_only=not writer)
    source = custody.PersistentCustodian(index, context, store, metadata["catalog"],
                    WindowsSourceBoundary(release, metadata["snapshot"]), writer=writer)
    source.audit_enrollments()
    result = FinalBundle(root, {k: v for k, v in metadata.items() if k != "schedule"}, source)
    result.metadata_sha256 = sha256(ev._read(root / "run.json", contract.RUN_LIMIT)).hexdigest()
    result.prepared_hashes = {name: sha256(ev._read(root / name, contract.RUN_LIMIT)).hexdigest()
                              for name in ("run.json", "plan.json")}
    return result


class FinalAnchorRetention(custody.AnchorRetention):
    def verify_chain(self, observations):
        expected=[]
        def captured():
            for sequence,observation in enumerate(observations):
                expected.append(plan.object_digest(dict(run=self.identity,checkpoint=sequence))+".json")
                yield observation
        result=super().verify_chain(captured())
        require({p.name for p in self.store.root.iterdir()}=={"anchors"}
                and {p.name for p in (self.store.root/"anchors").iterdir()}==set(expected), "exact-final-anchor-namespace")
        return result


def retention(release, bundle, *, writer=False):
    result = FinalAnchorRetention(WindowsStore(release, "anchors", release.key_at("anchor_key"),
                                                 read_only=not writer), bundle.binding())
    require(plan.object_digest(dict(path=release.paths["anchors"], retention_identity=result.identity))
            == release.binding["anchor_identity"], "independently-delivered-anchor-identity-required")
    return result


def issue_pass(release, bundle, pass_id):
    require(release.role == pass_id and not bundle.custodian.writer, "independent-final-replay-role-required")
    started = time.monotonic()
    result = prod.reconcile(bundle, pass_id=pass_id)
    counts = prod.complete_study_contract(bundle.custodian.index, result.reconstruction.local_outcomes, final=True)
    require(result.reconstruction.verified_scope_complete and not result.reconstruction.issues, "complete-final-replay-required")
    head = retention(release, bundle).verify_chain(prod.anchor_observations(bundle))
    rows = population(result)
    report = reporting.collect(bundle)
    body = dict(version=contract.VERSION+":receipt", pass_id=pass_id, verifier_pid=os.getpid(), process_instance=uuid.uuid4().hex,
        binding=release.binding, observation=result.observation, retained_anchor_head=head, counts=counts, population=rows,
        population_sha256=contract.digest(rows), record_hashes=dict(result.reconstruction.record_hashes),
        device_records=[asdict(r) for r in result.device_records], estimands=analysis.estimands(result.device_records),
        resources=dict(seconds=time.monotonic()-started, process_peak_bytes=prod.process_bytes()),
        work=dict(protocol_attempts=result.protocol_attempts, source_readings=result.source_readings,
            replay_decodes=result.reconstruction.replay_decodes, enrollment_check_decodes=result.reconstruction.enrollment_check_decodes,
            reference_regenerations=result.reference_regenerations, helper_regenerations=result.helper_regenerations), reporting=report)
    contract.validate_receipt(body)
    require(prod.observe(bundle, terminal=True) == result.observation, "current-final-evidence-before-receipt")
    value = contract.envelope(body, release.key_at("verification_key"))
    raw = plan.canonical(value)
    require(len(raw) <= contract.RECEIPT_LIMIT, "final-receipt-envelope-limit")
    ev._publish(Path(release.paths["control"]), pass_id+".json", raw, bundle.io)


def accept_and_analyze(release, bundle):
    require(release.role == "acceptance" and not bundle.custodian.writer, "read-only-final-acceptance-required")
    control = Path(release.paths["control"])
    key = release.key_at("verification_key")
    first, second = (contract.load_receipt(control / (name+".json"), key) for name in ("pass-1", "pass-2"))
    contract.compare_receipts(first, second)
    require(first["binding"] == release.binding and first["observation"] == prod.observe(bundle, terminal=True),
            "complete-current-evidence-required")
    anchors = retention(release, bundle)
    require(anchors.verify_chain(prod.anchor_observations(bundle)) == first["retained_anchor_head"], "complete-final-anchor-chain")
    expected = [p.identity for p in bundle.bindings]
    require([r["policy_attempt_id"] for r in first["population"]] == expected, "final-exact-scheduled-population")
    # Compare current raw source-record hashes with the replay-authenticated map.
    current = {}
    for root, bindings, found, receipt in prod.inspect_segments(bundle, terminal=True):
        for p in bindings:
            row = prod.read(root / "fixture-evidence-records" / (p.identity+".json"), custody.LIMIT)["source_record"]
            current[p.identity] = plan.object_digest(row)
    require(current == first["record_hashes"], "current-replayed-record-population-conflict")
    records = tuple(analysis.DeviceRecord(r["device_id"], r["population_id"], tuple(analysis.DeviceCell(
        **{k: tuple(tuple(v) if isinstance(v, list) else v for v in value) if isinstance(value, list) else value
           for k, value in cell.items()}) for cell in r["cells"])) for r in first["device_records"])
    require(len(records) == 120 and all(c.n == 50 for r in records for c in r.cells), "accepted-final-statistical-population")
    config = plan.StudyConfig.from_dict(bundle.metadata["configuration"])
    result = analysis.summarize(records)
    result["downstream"] = reporting.descriptive(first["reporting"])
    result["timings"] = first["reporting"]["timings"]
    for label, unit, domain in (("primary", "device", "device-bootstrap"),
                                ("group_sensitivity", "group", "group-bootstrap-sensitivity")):
        result[label] = analysis.bootstrap(records, seed=plan.study_seed(config, domain), unit=unit,
            resamples=10000, additional_estimands=lambda weights: reporting.secondary_estimands(first["reporting"], weights))
        result[label].update(status="complete-cohort-intervals",seed_domain=domain,
            seed_derivation="planning-v1 study_seed; SHA256 canonical experiment/domain/root/config")
    require(prod.observe(bundle, terminal=True) == first["observation"], "evidence-changed-during-final-analysis")
    result.update(version=contract.VERSION+":analysis", status="complete-cohort-statistical-analysis-candidate",
                  config_sha256=config.digest, plan_sha256=bundle.custodian.index.plan_sha256,
                  interpretation=first["reporting"]["interpretation"], acceptance_population_sha256=first["population_sha256"])
    prod.publish(control, "analysis.json", result, bundle.io)
    artifacts = {name: sha256((control / name).read_bytes()).hexdigest() for name in ("pass-1.json", "pass-2.json", "analysis.json")}
    manifest = dict(version=contract.VERSION+":manifest", binding=release.binding, artifacts=artifacts,
                    observation=first["observation"], terminal_anchor=first["retained_anchor_head"])
    prod.publish(control, "final-manifest.json", manifest, bundle.io)
    # Supervisor publishes the completion marker only AFTER its final resource/
    # stable-inventory/controller checks. This worker's result remains incomplete.
    completed = dict(version=contract.VERSION+":complete", binding=release.binding,
        manifest_raw_sha256=sha256((control / "final-manifest.json").read_bytes()).hexdigest(),
        scientific_attempts=108000, read_only_passes=2, automatic_resume=False)
    prod.publish(control, "candidate-result.json", contract.envelope(completed, release.key_at("verification_key")), bundle.io)

"""Windows NONFINAL receipt exchange. Final evidence acceptance is unchanged.

Receipts are immutable authenticated observations by trusted verification code.
Separate PIDs are not separate accounts or researcher attestation. A separately
provisioned verifier MAC key is required; same-user demo keys prove plumbing only.
Nothing deserializes evaluator capability objects or issues final inference input.
"""
from dataclasses import asdict, fields
from hashlib import sha256
import hmac
import os
from pathlib import Path
import time
import uuid

from . import shared_noise_final_analysis_v1 as analysis
from . import shared_noise_final_evidence_v1 as ev
from . import shared_noise_final_persistence_v1 as custody
from . import shared_noise_final_plan_v1 as plan
from . import shared_noise_final_production_v1 as production

VERSION = "windows-nonfinal-reconciliation-receipt-v1"
POLICY = "windows-file-sync-v1"
require = custody.require


def _mac(key, body):
    require(type(key) is bytes and len(key) == 32, "verification-key-required")
    return hmac.new(key, VERSION.encode() + b"\0" + plan.canonical(body), sha256).hexdigest()


def population(result):
    rows = []
    for row in result.reconstruction.local_outcomes:
        value = {f.name: getattr(row, f.name) for f in fields(row) if f.name != "reconstruction"}
        r = row.reconstruction
        value["reconstruction"] = None if r is None else dict(category=r.category, identity_sha256=r.identity_sha256)
        rows.append(value)
    return rows


def issue_pass(bundle, *, pass_id, retention, verification_key, output):
    started, cpu = time.perf_counter(), time.process_time()
    require(bundle.io.mode == POLICY and pass_id in ("pass-1", "pass-2")
            and not bundle.custodian.writer, "windows-read-only-pass-required")
    result = production.reconcile(bundle, pass_id=pass_id)
    require(result.reconstruction.verified_scope_complete and not result.reconstruction.issues,
            "complete-verified-population-required")
    counts = production.complete_study_contract(bundle.custodian.index, result.reconstruction.local_outcomes, final=False)
    require(retention.run_binding == bundle.binding(), "anchor-run-conflict")
    anchor_head = retention.verify_chain(production.anchor_observations(bundle))
    rows = population(result)
    statistics_started = time.perf_counter()
    estimands = analysis.estimands(result.device_records)
    statistics_seconds = time.perf_counter() - statistics_started
    body = dict(version=VERSION, policy=POLICY, pass_id=pass_id, verifier_pid=os.getpid(),
        process_instance=uuid.uuid4().hex, fixture_only=True, final_analysis_eligible=False,
        observation=result.observation, retained_anchor_head=anchor_head, counts=counts,
        population=rows, population_sha256=plan.object_digest(rows),
        record_hashes=result.reconstruction.record_hashes,
        device_records=[asdict(r) for r in result.device_records],
        estimands=estimands,
        resources=dict(wall_seconds=time.perf_counter()-started, cpu_seconds=time.process_time()-cpu,
            process_peak_bytes=production.process_bytes(), synthetic_estimand_seconds=statistics_seconds),
        work=dict(protocol_attempts=result.protocol_attempts, source_readings=result.source_readings,
            replay_decodes=result.reconstruction.replay_decodes,
            enrollment_check_decodes=result.reconstruction.enrollment_check_decodes,
            reference_regenerations=result.reference_regenerations, helper_regenerations=result.helper_regenerations))
    require(production.observe(bundle, terminal=True) == result.observation, "evidence-changed-before-receipt")
    target = Path(output).absolute()
    require(not target.is_relative_to(bundle.root) and not target.is_relative_to(bundle.custodian.store_files.root),
            "receipts-outside-read-only-evidence-required")
    envelope = dict(body=body, content_sha256=plan.object_digest(body), mac=_mac(verification_key, body))
    ev._publish(target.parent, target.name, plan.canonical(envelope), bundle.io)
    return dict(pass_id=pass_id, verifier_pid=os.getpid(), receipt_sha256=plan.object_digest(envelope),
                population_sha256=body["population_sha256"], work=body["work"], final_analysis_eligible=False)


def load_pass(path, key):
    path = Path(path)
    require(not path.with_name(path.name + ".pending").exists(), "interrupted-receipt-publication")
    envelope = ev._json(ev._read(path, 16*1024*1024))
    require(set(envelope) == {"body", "content_sha256", "mac"}, "receipt-envelope-conflict")
    body = envelope["body"]
    require(envelope["content_sha256"] == plan.object_digest(body)
            and hmac.compare_digest(envelope["mac"], _mac(key, body)), "receipt-integrity-conflict")
    require(body["version"] == VERSION and body["policy"] == POLICY and body["fixture_only"] is True
            and body["final_analysis_eligible"] is False, "nonfinal-receipt-required")
    require(plan.object_digest(body["population"]) == body["population_sha256"], "receipt-population-conflict")
    return body


def accept_receipts(bundle, first_path, second_path, retention, verification_key):
    """Check two signed populations against current exact evidence and anchors.

    Trust comes from verifier key custody + frozen code, not a caller success
    flag or untrusted JSON. This is deliberately NOT the final acceptance API.
    """
    require(not bundle.custodian.writer and bundle.io.mode == POLICY, "windows-read-only-bundle-required")
    first, second = (load_pass(p, verification_key) for p in (first_path, second_path))
    require((first["pass_id"], second["pass_id"]) == ("pass-1", "pass-2")
        and first["verifier_pid"] != second["verifier_pid"]
        and first["process_instance"] != second["process_instance"], "two-separate-verification-processes-required")
    for field in ("observation", "population", "population_sha256", "record_hashes", "device_records", "estimands", "work", "counts",
                  "retained_anchor_head"):
        require(first[field] == second[field], "two-receipt-population-conflict")
    observed = production.observe(bundle, terminal=True)
    require(first["observation"] == observed and retention.run_binding == bundle.binding(), "receipt-evidence-binding-conflict")
    head = retention.verify_chain(production.anchor_observations(bundle))
    require(head == first["retained_anchor_head"], "receipt-anchor-conflict")
    expected = [p.identity for p in bundle.bindings]
    require([r["policy_attempt_id"] for r in first["population"]] == expected
        and all(r["execution_status"] == "completed" and r["fault_code"] is None for r in first["population"])
        and first["counts"]["attempts"] == len(expected)
        and first["work"]["protocol_attempts"] == len(expected), "receipt-study-coverage-conflict")
    require(first["work"]["source_readings"] == len(expected)*4//3
        and first["work"]["replay_decodes"] == len(expected)*2//3
        and first["work"]["enrollment_check_decodes"] == first["work"]["reference_regenerations"]
            == first["work"]["helper_regenerations"] == first["counts"]["devices"],
        "receipt-replay-work-coverage-conflict")
    return dict(version=VERSION + ":acceptance", accepted_nonfinal=True, policy=POLICY,
        observation=observed, population_sha256=first["population_sha256"], counts=first["counts"],
        work=first["work"], read_only_processes=2, retained_anchor_head=head,
        administrative_independence_established=False, independently_authenticated_final_anchor=False,
        final_analysis_eligible=False, reserved_scientific_attempts=0, reserved_bootstrap_draws=0)

"""Researcher terminal interface for the gated final execution candidate.

Explicit v2 uses one trusted researcher, named/dated integrity records and two
manual single-use decisions. Historical v1 retains external RSA and distinct
tokens. Both use one supervisor-owned native Job and complete two-pass replay.
"""
import argparse
from dataclasses import asdict
from datetime import datetime, timedelta, timezone
from hashlib import sha256
import json
import os
from pathlib import Path
import sys
import time

import shared_noise_candidate_ops_v1 as ops

ROOT = Path(__file__).resolve().parents[1]
ACTIVE_CONTROL = None
sys.path.insert(0, str(ROOT / "src/python"))
# Standard-library module only; no scientific import on refusal/help/preflight.
from puf_snn.experiments import shared_noise_final_contracts_v1 as contracts


def arguments(argv):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("role", choices=("draft-permit", "draft-release", "record-researcher-decision", "describe-contract", "final-preflight", "check-authorization", "supervise-prepare",
        "prepare-final", "prepared-identities", "supervise-final", "execute-final", "retain-final", "reconcile-final", "accept-final", "stop-final"))
    parser.add_argument("--release", type=Path)
    parser.add_argument("--trust-key", type=Path)
    parser.add_argument("--trust-policy", choices=(contracts.VERSION, contracts.TRUSTED_VERSION), default=contracts.VERSION)
    parser.add_argument("--decision-body", type=Path)
    parser.add_argument("--record", type=Path)
    parser.add_argument("--workspace", type=Path)
    parser.add_argument("--run-id")
    parser.add_argument("--prepared-release", type=Path)
    parser.add_argument("--permit-hours", type=float)
    parser.add_argument("--permit", type=Path)
    parser.add_argument("--pass-id", choices=("pass-1", "pass-2"))
    return parser.parse_args(argv)


def emit(value):
    print(json.dumps(value, sort_keys=True, allow_nan=False), flush=True)


def trust(args, *, verify_gate_records=True):
    if args.trust_policy == contracts.TRUSTED_VERSION:
        contracts.require(args.release is not None and args.trust_key is None, "explicit-trusted-operator-release-required")
        ops.path_safe(args.release)
        return None, (contracts.verified_release(args.release, None) if verify_gate_records else
                      contracts.verify_authority(contracts.read(args.release, contracts.CONTROL_LIMIT), None))
    contracts.require(args.release is not None and args.trust_key is not None, "external-release-and-trust-delivery-required")
    path = ops.path_safe(args.trust_key)
    contracts.require(24 <= path.stat().st_size <= 4096 and path.stat().st_nlink == 1, "independently-delivered-public-trust-key-required")
    key = path.read_bytes()
    return key, (contracts.verified_release(args.release, key) if verify_gate_records else
                 contracts.verify_authority(contracts.read(args.release,contracts.CONTROL_LIMIT),key))


def supervisor_live(control, *, require_permit=True):
    row = contracts.read(control / "supervisor-live.json", contracts.CONTROL_LIMIT)
    live = ops.ops.process_identity(row["pid"])
    contracts.require(live["creation_ticks"] == row["creation_ticks"], "live-owned-supervisor-required")
    contracts.require(not (control / "stop-request.json").exists(), "researcher-stop")
    contracts.require(not require_permit or time.time() < row["permit_expires"], "live-permit-expired")
    return row


def wait_for(path, control, seconds):
    deadline = time.monotonic()+seconds
    while not path.exists():
        supervisor_live(control)
        contracts.require(time.monotonic() < deadline, "phase-wait-timeout")
        time.sleep(1)


def draft_release(args):
    """Assemble unsigned identities AFTER real decisions; never plan or sample."""
    import re
    import secrets
    contracts.require(args.trust_policy == contracts.TRUSTED_VERSION and args.decision_body is not None
            and args.record is not None and args.workspace is not None, "explicit-release-draft-inputs-required")
    records = contracts.read(ops.path_safe(args.decision_body), contracts.CONTROL_LIMIT)
    contracts.require(set(records) == set(contracts.GATES), "exact-gate-record-map-required")
    gates = {}
    for name, path in records.items():
        path = ops.path_safe(path)
        decision = contracts.read(path, contracts.CONTROL_LIMIT)
        contracts.require(decision.get("status") == "accepted" and name in decision.get("accepted_gates", []), "accepted-decisions-before-draft-required")
        gates[name] = dict(record=name, sha256=sha256(path.read_bytes()).hexdigest())
        records[name] = str(path)
    from puf_snn.experiments import shared_noise_final_candidate_v1 as final
    from puf_snn.experiments import shared_noise_final_production_v1 as prod
    from puf_snn.experiments import shared_noise_final_plan_v1 as plan
    snapshot = prod.current_snapshot()
    freeze = contracts.read(records["source-runtime-freeze"], contracts.CONTROL_LIMIT)
    contracts.require(freeze["snapshot"] == snapshot, "accepted-exact-source-runtime-before-draft-required")
    workspace = ops.path_safe(args.workspace)
    contracts.require(workspace.is_relative_to(ROOT/"tmp") and not workspace.exists(), "fresh-repository-release-workspace-required")
    if args.prepared_release:
        old = contracts.verified_release(args.prepared_release, None)
        paths = dict(old["paths"])
        prepared = contracts.read(Path(paths["run"])/"prepared.json", contracts.CONTROL_LIMIT)
        contracts.require(prepared["source_id"] == contracts.digest(snapshot) and freeze["prepared_artifacts"] == prepared["prepared_artifacts"], "accepted-prepared-identities-required")
        binding = dict(old["binding"], plan_id=prepared["plan_id"], custody_id=prepared["custody_id"], anchor_identity=prepared["anchor_identity"])
    else:
        contracts.require(type(args.run_id) is str and re.fullmatch(re.escape(plan.VERSION)+r"-[a-z0-9][a-z0-9-]{0,63}",args.run_id), "fresh-final-run-id-required")
        run = ROOT/"results/week-9/will/shared-noise-final-v1"/args.run_id
        contracts.require(not run.exists(), "exclusive-new-final-output-required")
        paths = {name:str(workspace/name) for name in ("protected", "anchors", "ledger")}
        paths.update(run=str(run), bundle=str(run/"bundle"), source=str(ROOT))
        config = plan.StudyConfig.load()
        binding = dict(source_id=contracts.digest(snapshot),runtime_id=contracts.digest(snapshot["environment"]),
            configuration_id=config.digest,plan_id=None,run_id=args.run_id,output=str(run),
            host=dict(computer=os.environ.get("COMPUTERNAME"),platform=os.name),limits=asdict(ops.FinalLimits()),
            checkpoint_policy="incremental-segments-terminal-full-v1-proposed",durability=ops.ops.POLICY,
            custody_id=None,anchor_identity=None)
    workspace.mkdir(exist_ok=False)
    if not args.prepared_release:
        Path(paths["run"]).parent.mkdir(parents=True, exist_ok=True)
        for name in ("protected", "anchors", "ledger"):
            Path(paths[name]).mkdir(exist_ok=False)
        (workspace/"keys").mkdir()
        for name in ("custody_key", "anchor_key", "verification_key"):
            path=workspace/"keys"/name
            with path.open("xb") as stream:
                stream.write(secrets.token_bytes(32)); stream.flush(); os.fsync(stream.fileno())
            paths[name]=str(path)
    control=workspace/"control"; control.mkdir()
    for name in ("proposals", "acks", "progress"):
        (control/name).mkdir()
    paths.update(control=str(control),job_name="Local\\PUF-SNN-"+secrets.token_hex(16),job_sddl="D:P(A;;GA;;;"+ops.sid()+")")
    roles={name:ops.sid() for name in ("supervisor","setup","writer","retainer","pass-1","pass-2","acceptance")}
    access=dict(trust_policy=contracts.TRUSTED_VERSION,operator_sid=ops.sid())
    body=dict(version=contracts.TRUSTED_VERSION,binding=binding,gates=gates,roles=roles,paths=paths,access=access,records=records)
    binding["release_context_sha256"]=contracts.digest({k:body[k] for k in ("gates","roles","paths","access","records")})
    contracts.write_new(ops.path_safe(args.record),body)
    emit(dict(status="UNSIGNED_RELEASE_DRAFT_NOT_AUTHORIZATION",path=str(args.record),binding=binding))


def main(argv=None):
    global ACTIVE_CONTROL
    supervised_started = time.monotonic()
    args = arguments(argv)
    if args.role == "draft-permit":
        import secrets
        contracts.require(args.trust_policy == contracts.TRUSTED_VERSION and args.record is not None,
                          "explicit-unsigned-permit-draft-required")
        _, release = trust(args)
        preparation = release["binding"]["plan_id"] is None
        contracts.require(args.permit_hours is not None and 0 < args.permit_hours <= (2 if preparation else 48), "reviewed-permit-window-required")
        now = datetime.now(timezone.utc)
        body = dict(version=contracts.TRUSTED_VERSION,authorization_id=secrets.token_hex(32),
            action="supervise-prepare" if preparation else "execute-complete-study",binding=release["binding"],
            not_before=now.isoformat(),expires=(now+timedelta(hours=args.permit_hours)).isoformat())
        contracts.write_new(ops.path_safe(args.record),body)
        emit(dict(status="UNSIGNED_PERMIT_DRAFT_NOT_AUTHORIZATION",path=str(args.record)))
        return 0
    if args.role == "draft-release":
        draft_release(args)
        return 0
    if args.role == "record-researcher-decision":
        contracts.require(args.trust_policy == contracts.TRUSTED_VERSION and args.decision_body is not None
                          and args.record is not None and sys.stdin.isatty(), "manual-terminal-decision-required")
        body = contracts.read(ops.path_safe(args.decision_body), contracts.CONTROL_LIMIT)
        print(json.dumps(body, indent=2, sort_keys=True), flush=True)
        name = input("Your actual researcher name: ").strip()
        confirmation = input("After reviewing every identity and prerequisite, type RECORD THIS DECISION: ")
        contracts.require(confirmation == "RECORD THIS DECISION", "explicit-researcher-decision-required")
        record = contracts.researcher_record(body, name, datetime.now(timezone.utc).isoformat())
        contracts.write_new(ops.path_safe(args.record), record)
        emit(dict(record=str(args.record), content_sha256=record["content_sha256"], scientific_work_performed=False))
        return 0
    if args.role == "describe-contract":
        emit(dict(version=args.trust_policy, gates=contracts.GATES, final_limits=asdict(ops.FinalLimits()),
                  run_metadata_limit=contracts.RUN_LIMIT, receipt_limit=contracts.RECEIPT_LIMIT,
                  authority=("named dated researcher records; integrity only, not administrative independence"
                             if args.trust_policy == contracts.TRUSTED_VERSION else "external RSA release and single-use permits")))
        return 0
    key, value = trust(args, verify_gate_records=args.role != "stop-final")
    control = ops.path_safe(value["paths"]["control"])
    if args.role == "prepared-identities":
        contracts.require(ops.sid() in (value["roles"]["setup"],value["roles"]["supervisor"]), "reviewed-preparation-reader-required")
        emit(contracts.read(Path(value["paths"]["run"])/"prepared.json",contracts.CONTROL_LIMIT))
        return 0
    if args.role == "stop-final":
        supervisor_live(control,require_permit=False)
        contracts.write_new(control / "stop-request.json", dict(researcher_stop=True))
        emit(dict(stop_requested=True, termination_confirmed=False))
        return 0
    if args.role in ("final-preflight", "check-authorization"):
        from inspect_shared_noise_execution_host_v1 import memory
        contracts.require(os.name == "nt", "native-windows-required")
        limits = ops.FinalLimits()
        ops.reviewed_supervisor(value, ROOT)
        host = memory()
        import shutil
        contracts.require(host["available_physical_bytes"] >= limits.admission_physical
                and host["available_pagefile_bytes"] >= limits.admission_commit
                and shutil.disk_usage(control).free >= limits.admission_disk, "final-admission-headroom-required")
        contracts.require(value["binding"]["limits"] == asdict(limits), "reviewed-limits-required")
        if args.role == "check-authorization":
            contracts.require(args.permit is not None, "externally-issued-permit-required")
            permit = contracts.verify_authority(contracts.read(args.permit, contracts.CONTROL_LIMIT), key)
            contracts.require(permit["binding"] == value["binding"] and datetime.fromisoformat(permit["expires"])
                    > datetime.now(timezone.utc), "live-bound-permit-required")
        emit(dict(status="NON_SAMPLING_REVIEW_RECORDS_AND_HEADROOM_CHECKED", final_execution_authorized=False,
                  source_runtime_and_access_policy=("trusted operator identity; no independent ACL custody claim"
                      if key is None else "historical qualified DACL policy")))
        return 0
    if args.role.startswith("supervise-"):
        roots = ops.reviewed_supervisor(value, ROOT)
        contracts.require(args.permit is not None and not (control / "supervisor-live.json").exists(), "fresh-supervisor-and-permit-required")
        permit = contracts.consume(args.permit, key, binding=value["binding"],
            action="supervise-prepare" if args.role == "supervise-prepare" else "execute-complete-study", ledger=value["paths"]["ledger"])
        report = ops.monitor(control, roots, limits=ops.FinalLimits(), job_name=value["paths"]["job_name"],
            job_sddl=value["paths"]["job_sddl"], preparation=args.role == "supervise-prepare",
            permit_expires=datetime.fromisoformat(permit["expires"]).timestamp(), binding_sha256=contracts.digest(value["binding"]),
            started_at=supervised_started, observe_exits=key is None)
        contracts.write_new(control / "supervision.json", report)
        if args.role == "supervise-final":
            verification_path=ops.path_safe(value["paths"]["verification_key"])
            contracts.require(verification_path.stat().st_size==32 and verification_path.stat().st_nlink==1
                and (key is None or ops.security_identity(verification_path)
                == value["access"]["verification_key"]["root_security_sha256"]),"controller-verification-key-custody")
            candidate = contracts.authenticate(contracts.read(control / "candidate-result.json", contracts.CONTROL_LIMIT),verification_path.read_bytes())
            contracts.require(candidate["binding"] == value["binding"]
                    and candidate["manifest_raw_sha256"] == sha256((control / "final-manifest.json").read_bytes()).hexdigest(),
                    "controller-final-artifact-conflict")
            contracts.write_new(control / "FINAL_COMPLETE.json", dict(candidate,
                supervision_raw_sha256=sha256((control / "supervision.json").read_bytes()).hexdigest()))
        emit(dict(status=report["status"]))
        return 0
    # Bind the actual token and join the existing kernel job BEFORE numerical
    # imports, full plan parsing, manufacturing or enrollment can begin.
    role = {"prepare-final": "setup", "execute-final": "writer", "retain-final": "retainer",
            "accept-final": "acceptance"}.get(args.role, args.pass_id)
    contracts.require(role is not None and ops.sid() == value["roles"][role], "real-reviewed-worker-token-required")
    ACTIVE_CONTROL = control
    live = supervisor_live(control)
    contracts.require(live["job_name"] == value["paths"]["job_name"] and live["limits"] == asdict(ops.FinalLimits())
            and live["binding_sha256"] == contracts.digest(value["binding"]), "reviewed-live-job-required")
    job = ops.SharedJob(live["job_name"])
    from puf_snn.experiments import shared_noise_final_candidate_v1 as final
    from puf_snn.experiments import shared_noise_final_evidence_v1 as ev
    from puf_snn.experiments import shared_noise_final_production_v1 as prod
    from puf_snn.experiments.shared_noise_checkpoint_candidate_v1 import VerifiedPrefix, LiveRetention
    release = final.Release(args.release, key, role=role)
    limits = ops.FinalLimits()
    # Joining the job precedes plan parsing/enrollment/source work. Exclusive role
    # claim prevents relaunch after loss; file is never removed on completion.
    io = ev.Durability("windows-file-sync-v1")
    account = ops.PublicationAccount(control / (role+".usage.json"), role)
    with account.install(ev):
        prod.publish(control, role+".claim.json", dict(role=role, pid=os.getpid(), run=release.binding), io)
        if key is None:
            wait_for(control / (role+".observed.json"), control, limits.setup_seconds)
        if args.role == "prepare-final":
            contracts.require(args.permit is not None, "separate-preparation-permit-required")
            final.prepare(release, args.permit)
        else:
            if role in ("pass-1", "pass-2", "acceptance"):
                previous = {"pass-1": "writer", "pass-2": "pass-1", "acceptance": "pass-2"}[role]
                contracts.require((control / (previous+(".exited.json" if key is None else ".done.json"))).exists(), "sequential-final-phase-required")
            if role == "retainer":
                wait_for(control / "writer.ready.json", control, limits.setup_seconds)
            bundle = final.open_final(release, writer=role == "writer")
            if role == "writer":
                bundle.begin()
                prod.publish(control, "setup.done.json", dict(setup_complete=True), io)
                prod.publish(control, "writer.ready.json", ops.ops.process_identity(), io)
                wait_for(control / "retainer.ready.json", control, limits.setup_seconds)
                owner = contracts.read(control / "retainer.ready.json", contracts.CONTROL_LIMIT)
                def liveness():
                    supervisor_live(control)
                    actual = ops.ops.process_identity(owner["pid"])
                    contracts.require(actual["creation_ticks"] == owner["creation_ticks"], "retention-owner-context-lost")
                def retain(proposal):
                    name = f'{proposal["checkpoint"]:06d}.json'
                    prod.publish(control / "proposals", name, proposal, io)
                    ack = control / "acks" / name
                    deadline = time.monotonic()+limits.writer_seconds
                    while not ack.exists():
                        liveness()
                        contracts.require(time.monotonic() < deadline, "retention-wait-stop")
                        time.sleep(1)
                    release.check_access("control", ack)
                    accepted = contracts.read(ack, contracts.CONTROL_LIMIT)
                    contracts.require(accepted["proposal_sha256"] == contracts.digest(proposal)
                            and accepted["owner"] == owner, "retention-ack-binding-conflict")
                prefix = VerifiedPrefix(bundle)
                bundle.run(retain_checkpoint=retain, limits=limits, checkpoint_observer=lambda terminal: prefix.observe(terminal=terminal),
                    checkpoint_progress=True, progress=lambda row: prod.publish(control / "progress", f'{row["completed"]:06d}.json', row, io),
                    terminal_progress=emit, liveness=liveness)
            elif role == "retainer":
                owner = ops.ops.process_identity()
                retention = LiveRetention(bundle, final.retention(release, bundle, writer=True))
                prod.publish(control, "retainer.ready.json", owner, io)
                for sequence in range(212):
                    name = f"{sequence:06d}.json"
                    wait_for(control / "proposals" / name, control, limits.writer_seconds)
                    proposal = contracts.read(control / "proposals" / name, contracts.CONTROL_LIMIT)
                    anchor = retention.retain(proposal)
                    prod.publish(control / "acks", name, dict(proposal_sha256=contracts.digest(proposal),
                        anchor_sha256=contracts.digest(anchor), owner=owner), io)
                    if proposal["terminal"]:
                        break
                contracts.require(retention.prefix.closed, "complete-terminal-retention-required")
            elif role in ("pass-1", "pass-2"):
                contracts.require((control / ("retainer.exited.json" if key is None else "retainer.done.json")).exists(), "terminal-retainer-exit-required-before-replay")
                final.issue_pass(release, bundle, role)
            else:
                final.accept_and_analyze(release, bundle)
        prod.publish(control, role+".done.json", dict(role=role, completed=True, automatic_reuse=False), io)
    job.close()
    emit(dict(status="role-complete", role=role))
    return 0


def entrypoint(argv=None):
    global ACTIVE_CONTROL
    ACTIVE_CONTROL = None
    try:
        return main(argv)
    except (Exception, KeyboardInterrupt):
        if ACTIVE_CONTROL is not None:
            try:
                contracts.write_new(ACTIVE_CONTROL / "stop-request.json",dict(worker_first_fault=True,automatic_resume=False))
            except (OSError,ValueError):
                pass
        # No protected exception/argument disclosure, automatic repair or retry.
        emit(dict(status="FINAL_CANDIDATE_REFUSED_OR_STOPPED", preserve_all_evidence=True, automatic_resume=False))
        return 3


if __name__ == "__main__":
    raise SystemExit(entrypoint())

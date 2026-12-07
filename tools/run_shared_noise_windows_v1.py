"""Researcher terminal entry for windows-file-sync-v1 NONFINAL qualification.

Every final command is permanently fail-closed in this candidate. No bypass flag,
approval issuer, final sampling, resume, retry or final bootstrap exists here.
Inventory/status/stop use only the standard library. Scientific roles install the
durable nonreserved guard before loading the reusable production implementation.
"""
import argparse
from contextlib import ExitStack
from hashlib import sha256
import json
import os
from pathlib import Path
import secrets
import shutil
import subprocess
import sys
import time

import shared_noise_windows_ops_v1 as ops

FINAL_ROLES = ("final-preflight", "authorize", "execute-final", "accept-final", "analyze-final")

# Only these source-defined contracts may be disclosed; never echo exception text.
STARTUP_CONTRACTS = frozenset((
    "explicit-root-required", "unsafe-nonfinal-root", "repository-tmp-root-required",
    "linked-or-aliased-root", "owned-launch-gate-required", "owned-launch-gate-timeout",
    "owned-launch-gate-conflict", "owned-runtime-conflict", "unsafe-diagnostic-file",
    "duplicate-json-key", "nonfinite-json", "native-windows-required",
    "supported-existing-runtime-required", "local-fixed-ntfs-required",
    "volume-path-unavailable", "volume-info-unavailable", "demo-provisions-same-user-keys-only",
    "new-root-existing-parent-required", "existing-base-interpreter-required",
    "accepted-18-required-before-180", "current-source-accepted-18-required",
    "owned-candidate-control-required",
    "source-boundary-changed", "independent-retention-context-lost",
    "qualification-host-memory-floor", "owner-pid-conflict", "resource-owner-lost",
    "individual-memory-stop", "owned-job-create-failed", "bounded-job-memory-required",
    "owned-job-policy-failed", "owned-job-assignment-failed", "process-identity-unavailable",
    "process-times-unavailable", "process-memory-handle-unavailable", "process-memory-unavailable",
    "wall-limit", "memory-limit", "disk-limit", "file-limit", "free-space-floor",
))
startup = {}


def fixed_contract(error):
    """Disclose only literal operational codes, including profiler RuntimeError."""
    code = error.args[0] if isinstance(error, (ValueError, RuntimeError)) and len(error.args) == 1 else None
    return code if type(code) is str and code in STARTUP_CONTRACTS else None


def runtime_identity():
    return dict(executable=sys.executable, base_executable=sys._base_executable,
                prefix=sys.prefix, base_prefix=sys.base_prefix, version=list(sys.version_info[:3]))


def supervised_invocation(args, root, control):
    # Windows venv python.exe is a redirector: Popen.pid is NOT the executing
    # interpreter PID. Perform its same handoff directly, preserving the venv
    # through CPython's launcher variable. This also removes the pre-job fork.
    base = Path(sys._base_executable)
    ops.require(base.is_absolute() and base.is_file(), "existing-base-interpreter-required")
    environment = dict(os.environ, __PYVENV_LAUNCHER__=sys.executable)
    command = [str(base), "-B", __file__, "demo", "--root", str(root), "--trials", str(args.trials),
               "--segment-attempts", str(args.segment_attempts), "--launch-gate", str(control / "launch.json")]
    if args.qualified_18:
        command += ["--qualified-18", str(ops.nonfinal_root(args.qualified_18))]
    if args.checkpoint_policy == "incremental-candidate":
        command += ["--checkpoint-policy", args.checkpoint_policy]
    return command, environment


def parser():
    result = argparse.ArgumentParser(description=__doc__)
    result.add_argument("role", choices=("inventory", "preflight", "demo", "supervise", "status", "monitor", "resources", "stop",
        "inspect", "retain", "retain-live", "reconcile", "accept", "_publication-child", *FINAL_ROLES))
    result.add_argument("--checkpoint-policy", choices=("historical-full-prefix", "incremental-candidate"),
                        default="historical-full-prefix")
    result.add_argument("--root", type=Path, help="new/existing nonfinal directory under repository tmp")
    result.add_argument("--report", type=Path)
    result.add_argument("--trials", type=int, choices=(1, 10), default=1)
    result.add_argument("--segment-attempts", type=int, default=512)
    result.add_argument("--qualified-18", type=Path, help="existing accepted 18-attempt root required before 180")
    result.add_argument("--custody-key", type=Path)
    result.add_argument("--anchors", type=Path)
    result.add_argument("--anchor-key", type=Path)
    result.add_argument("--verification-key", type=Path)
    result.add_argument("--proposal", type=Path)
    result.add_argument("--pass-id", choices=("pass-1", "pass-2"))
    result.add_argument("--receipt", type=Path)
    result.add_argument("--first-receipt", type=Path)
    result.add_argument("--second-receipt", type=Path)
    result.add_argument("--boundary", choices=("synced-pending", "linked-before-cleanup"))
    result.add_argument("--samples", type=int, default=1)
    result.add_argument("--interval", type=float, default=1.)
    result.add_argument("--launch-gate", type=Path, help=argparse.SUPPRESS)
    return result


def emit(value):
    print(json.dumps(value, sort_keys=True, allow_nan=False), flush=True)


def key_at(path):
    raw = ev._read(Path(path), 32)
    ops.require(len(raw) == 32, "32-byte-role-key-required")
    return raw


def paths(args):
    root = ops.nonfinal_root(args.root)
    return dict(root=root, bundle=root / "bundle", protected=root / "protected",
        custody_key=args.custody_key or root / "keys/custody.key",
        anchors=args.anchors or root / "anchors", anchor_key=args.anchor_key or root / "keys/anchor.key",
        verification_key=args.verification_key or root / "keys/verification.key")


def open_roles(args):
    p = paths(args)
    for location in (p["bundle"], p["protected"]):
        info = ops.volume(location)
        ops.require(info["filesystem"] == "NTFS" and info["drive_type"] == 3, "local-fixed-ntfs-required")
    bundle = prod.open_bundle(p["bundle"], p["protected"], key_at(p["custody_key"]))
    ops.require(bundle.io.mode == ops.POLICY, "windows-policy-bundle-required")
    return p, bundle


def retention(p, bundle, *, writer=False):
    info = ops.volume(p["anchors"])
    ops.require(info["filesystem"] == "NTFS" and info["drive_type"] == 3, "local-fixed-ntfs-required")
    store = custody.ProtectedStore(p["anchors"], key_at(p["anchor_key"]), fixture_only=True,
        read_only=not writer, durability=ops.POLICY)
    return custody.AnchorRetention(store, bundle.binding())


def child(role, root, *arguments, timeout=120, candidate=False):
    started = time.perf_counter()
    extra = ["--checkpoint-policy", "incremental-candidate"] if candidate else []
    result = subprocess.run([sys.executable, "-B", __file__, role, "--root", str(root), *map(str, arguments), *extra],
        capture_output=True, text=True, timeout=timeout, creationflags=subprocess.CREATE_NO_WINDOW)
    # A reserved boundary in ANY role ends the entire qualification immediately.
    if result.returncode == 130:
        raise KeyboardInterrupt("reserved-operation-boundary")
    ops.require(result.returncode == 0, "separate-role-refused-preserve-residue")
    summary = json.loads(result.stdout)
    summary["transport_wall_seconds"] = time.perf_counter()-started
    return summary


def preflight(args):
    """No schedule generation, manufacturing/enrollment, measurement or RNG."""
    root = ops.nonfinal_root(args.root)
    root.mkdir(exist_ok=False)
    started, cpu = time.perf_counter(), time.process_time()
    from inspect_shared_noise_execution_host_v1 import inventory
    report = inventory(ops.ROOT, root)
    report["policy"] = ops.POLICY
    report["preflight_checks"] = {}
    # Missing scientific packages must not be worked around with another env.
    if any(v.get("status") == "missing" for v in report["dependencies"].values()):
        report["preflight_checks"]["runtime"] = "missing-dependencies-no-experimental-imports"
        ops.exclusive_json(root / "preflight.json", report)
        emit(dict(status="BLOCKED_NOT_QUALIFIED", report=str(root / "preflight.json")))
        return 3
    load_scientific()
    try:
        with guard.nonreserved_guard():
            load_engine()
            ops.require(os.name == "nt", "native-windows-required")
            volume = ops.volume(root)
            ops.require(volume["filesystem"] == "NTFS" and volume["drive_type"] == 3, "local-fixed-ntfs-required")
            report["preflight_checks"]["volume"] = volume
            io = ev.Durability(ops.POLICY)
            probe = root / "publication"
            probe.mkdir()
            raw = b"\r\n\n\x00\x1a\xff"
            ev._publish(probe, "bytes.bin", raw, io)
            ops.require((probe / "bytes.bin").read_bytes() == raw, "binary-sync-publication-conflict")
            try:
                ev._publish(probe, "bytes.bin", b"replacement", io)
            except FileExistsError:
                pass
            else:
                raise ValueError("no-replace-publication-failed")
            ops.require((probe / "bytes.bin").read_bytes() == raw and (probe / "bytes.bin.pending").exists(),
                        "failed-publication-residue-not-retained")
            report["preflight_checks"]["binary_file_sync_no_replace"] = True
            # Real process death at both publication boundaries, no scientific input.
            for boundary in ("synced-pending", "linked-before-cleanup"):
                test = root / boundary
                test.mkdir()
                result = subprocess.run([sys.executable, "-B", __file__, "_publication-child", "--root", str(test),
                    "--boundary", boundary], capture_output=True, timeout=60,
                    creationflags=subprocess.CREATE_NO_WINDOW)
                ops.require(result.returncode == 17 and (test / "record.json.pending").exists(), "publication-crash-probe-refused")
                ops.require((test / "record.json").exists() == (boundary == "linked-before-cleanup"), "crash-residue-conflict")
                report["preflight_checks"][boundary] = "process-death-residue-detected-ineligible"
            from puf_snn.experiments.shared_noise_final_incremental_guard_v1 import _NamespaceWatch
            watch = _NamespaceWatch(probe)
            try:
                watch.quiet()
                ev._publish(probe, "notification.bin", b"notification", io)
                watch.accept_publication()
            finally:
                watch.close()
            report["preflight_checks"]["namespace_notifications"] = True
            report["preflight_checks"]["source_runtime_snapshot"] = prod.current_snapshot()
            report["preflight_checks"]["acl_inventory"] = []
            for location in (root, ops.ROOT, ops.ROOT / ".venv"):
                result = subprocess.run(["icacls", str(location)], capture_output=True, text=True, timeout=15)
                report["preflight_checks"]["acl_inventory"].append(dict(path=str(location),
                    returncode=result.returncode, stdout=result.stdout, stderr=result.stderr))
            report["preflight_checks"]["acl_separation"] = "not-tested-inventory-is-not-access-qualification"
    except Exception as error:
        report["preflight_failure"] = type(error).__name__
        ops.exclusive_json(root / "preflight.json", report)
        emit(dict(status="PREFLIGHT_REFUSED", report=str(root / "preflight.json")))
        return 1
    report["preflight_wall_seconds"], report["preflight_cpu_seconds"] = time.perf_counter()-started, time.process_time()-cpu
    report["status"] = "NON_SAMPLING_CHECKS_PASSED_FINAL_BLOCKED"
    ops.exclusive_json(root / "preflight.json", report)
    emit(dict(status=report["status"], report=str(root / "preflight.json")))
    return 0


def load_scientific():
    global guard
    import run_shared_noise_guarded_regressions_v1 as guard


def load_engine():
    global prod, custody, ev, windows
    from puf_snn.experiments import shared_noise_final_production_v1 as prod
    from puf_snn.experiments import shared_noise_final_persistence_v1 as custody
    from puf_snn.experiments import shared_noise_final_evidence_v1 as ev
    from puf_snn.experiments import shared_noise_windows_execution_v1 as windows


def qualify_smaller(args):
    if args.trials == 1:
        return
    ops.require(args.qualified_18 is not None, "accepted-18-required-before-180")
    prior = argparse.Namespace(**vars(args))
    prior.root = ops.nonfinal_root(args.qualified_18)
    p, bundle = open_roles(prior)
    accepted = windows.accept_receipts(bundle, p["root"] / "pass-1.json", p["root"] / "pass-2.json",
        retention(p, bundle), key_at(p["verification_key"]))
    ops.require(accepted["counts"]["attempts"] == 18
        and bundle.metadata["snapshot"] == prod.current_snapshot(), "current-source-accepted-18-required")


def demo(args):
    startup["stage"] = "nonfinal-preparation-validation"
    qualify_smaller(args)  # Must succeed before creating a new source or schedule.
    p = paths(args)
    root = p["root"]
    volume = ops.volume(root.parent)
    ops.require(volume["filesystem"] == "NTFS" and volume["drive_type"] == 3, "local-fixed-ntfs-required")
    ops.require(all(getattr(args, k) is None for k in ("custody_key", "anchor_key", "anchors", "verification_key")),
                "demo-provisions-same-user-keys-only")
    io = ev.Durability(ops.POLICY)
    startup["stage"] = "output-provisioning"
    custody.private_directory(root, io)
    for name in ("keys", "anchors", "proposals", "progress"):
        custody.private_directory(root / name, io)
    for name in ("custody", "anchor", "verification"):
        ev._publish(root / "keys", name + ".key", secrets.token_bytes(32), io)
    started, cpu = time.perf_counter(), time.process_time()
    import profile_desktop_final_readiness_v1 as profiler
    from puf_snn.reconstruction import BCHCodec
    meter = profiler.Meter()
    with ExitStack() as stack:
        for obj, name, label in ((BCHCodec, "decode", "bch_decode"), (ev.Durability, "sync_file", "file_sync"),
            (ev.Durability, "publish", "hardlink_publish"), (ev.FixtureJournal, "append", "journal_append"),
            (custody.PersistentCustodian, "inputs_for", "source_and_stored_retrieval"),
            (prod.SegmentEngine, "execute", "integrated_attempt"), (prod.SegmentEngine, "seal_segment", "seal"),
            (prod, "observe", "prefix_inspection"),
            (custody.SourceBoundary, "full", "source_integrity")):
            stack.enter_context(meter.wrap(obj, name, label))
        startup.update(stage="execution-preparation", execution_preparation_reached=True,
                       attempt_specific_work_may_have_begun=True)
        bundle = prod.prepare_nonfinal(p["bundle"], p["protected"], key_at(p["custody_key"]),
            trials=args.trials, segment_attempts=args.segment_attempts, durability=ops.POLICY)
        startup["stage"] = "segment-initialization"
        bundle.begin()
        retentions = []
        candidate = args.checkpoint_policy == "incremental-candidate"
        transport = None
        if candidate:
            from run_shared_noise_incremental_candidate_v1 import LiveRetainerTransport
            from puf_snn.experiments.shared_noise_checkpoint_candidate_v1 import VerifiedPrefix
            transport, prefix = LiveRetainerTransport(root), VerifiedPrefix(bundle)
            stack.enter_context(meter.wrap(VerifiedPrefix, "observe", "incremental_checkpoint"))
        def retain(proposal):
            path = root / "proposals" / (str(proposal["checkpoint"]) + ".json")
            prod.publish(path.parent, path.name, proposal, io)
            retentions.append(transport.retain(proposal) if candidate else child("retain", root, "--proposal", path))
        def progress(row):
            prod.publish(root / "progress", f'{row["completed"]:06d}.json', row, io)
            print(json.dumps(row, sort_keys=True), flush=True)
        startup["stage"] = "nonfinal-execution"
        try:
            bundle.run(retain_checkpoint=retain, limits=prod.ResourceLimits(), progress=progress,
                checkpoint_observer=(lambda terminal: prefix.observe(terminal=terminal)) if candidate else None,
                checkpoint_progress=candidate, terminal_progress=(lambda row: print(json.dumps(row), flush=True)) if candidate else None,
                liveness=transport.ensure_live if candidate else None)
            if transport is not None:
                transport.finish()
        finally:
            if transport is not None:
                transport.close()
    startup["stage"] = "separate-reconciliation-and-acceptance"
    passes = [child("reconcile", root, "--pass-id", name, "--receipt", root / (name + ".json"), candidate=candidate)
              for name in ("pass-1", "pass-2")]
    accepted = child("accept", root, "--report", root / "nonfinal-acceptance.json", candidate=candidate)
    protocol_stages = {}
    for planned in bundle.bindings:
        for span in bundle.custodian.protocol(planned)["timing"]:
            row = protocol_stages.setdefault(span["stage"], dict(calls=0, seconds=0.))
            row["calls"] += 1
            row["seconds"] += span["duration_ns"] / 1_000_000_000
    summary = dict(policy=ops.POLICY, fixture_only=True, final_analysis_eligible=False,
        checkpoint_policy=args.checkpoint_policy,
        wall_seconds=time.perf_counter()-started, writer_cpu_seconds=time.process_time()-cpu,
        writer_process=ops.process_identity(), storage=ops.storage(root), writer_peaks=bundle.peaks,
        inclusive_phases=meter.snapshot(), protocol_stages=protocol_stages,
        retention_processes=retentions, verification_processes=passes,
        acceptance=accepted, physical_power_loss_durability_established=False)
    prod.publish(root, "windows-summary.json", summary, io)
    emit(summary)


def supervise(args):
    """Reuse native peak counters/limits; own one complete nonfinal process tree."""
    import profile_desktop_final_readiness_v1 as profiler
    root = ops.nonfinal_root(args.root)
    ops.require(not root.exists() and root.parent.is_dir(), "new-root-existing-parent-required")
    control = ops.control_root(root)
    control.mkdir(exist_ok=False)
    startup["stage"] = "supervisor-child-construction"
    command, environment = supervised_invocation(args, root, control)
    started, samples, failure = time.monotonic(), [], None
    fault_detail, observation = None, {}
    with (control / "stdout.jsonl").open("x", encoding="utf-8") as out, (control / "stderr.txt").open("x", encoding="utf-8") as err:
        process = subprocess.Popen(command, env=environment, stdout=out, stderr=err,
                                   creationflags=subprocess.CREATE_NO_WINDOW)
        tree = None
        try:
            startup["stage"] = "native-job-assignment"
            candidate = args.checkpoint_policy == "incremental-candidate"
            tree = ops.OwnedProcessTree(process, **(dict(process_memory=4*1024**3, job_memory=8*1024**3) if candidate else {}))
            startup["stage"] = "supervisor-owner-publication"
            ops.exclusive_json(control / "owner.json", dict(root=str(root), supervisor=ops.process_identity(),
                child=ops.process_identity(process.pid), command=command))
            startup["stage"] = "launch-gate-release"
            ops.exclusive_json(control / "launch.json", dict(root=str(root), child_pid=process.pid,
                                                           runtime=runtime_identity()))
            while process.poll() is None:
                observation = {}
                startup["stage"] = "supervisor-stop-request"
                if (control / "stop-request.json").exists():
                    raise InterruptedError("operator-stop")
                startup["stage"] = "supervisor-writer-memory"
                try:
                    memory = profiler.memory(process.pid)
                except RuntimeError:
                    if process.poll() is not None:
                        break
                    raise
                observation["memory"] = memory
                startup["stage"] = "supervisor-resource-accounting"
                if candidate:
                    from run_shared_noise_incremental_candidate_v1 import sampled_usage
                    usage = sampled_usage(control, observation=observation)
                else:
                    usage = profiler.inventory(root) if root.exists() else dict(files=0, logical_bytes=0)
                startup["stage"] = "supervisor-resource-enforcement"
                profiler.enforce(time.monotonic()-started, memory, usage, shutil.disk_usage(root.parent).free)
                samples.append(dict(seconds=time.monotonic()-started, **observation, storage=usage))
                if candidate:
                    samples[:] = samples[-120:]
                time.sleep(1. if candidate else .25)
            startup["stage"] = "supervisor-worker-wait"
            process.wait(timeout=5)
        except BaseException as error:
            failure = type(error).__name__
            fault_detail = dict(stage=startup["stage"], failed_contract=fixed_contract(error),
                                seconds=time.monotonic()-started, observation=observation)
            if tree is not None:
                tree.terminate()
            elif process.poll() is None:
                process.kill()
                process.wait(timeout=15)
        finally:
            if tree is not None:
                tree.close()
            out.flush(); err.flush()
            os.fsync(out.fileno()); os.fsync(err.fileno())
    report = dict(policy=ops.POLICY, root=str(root), returncode=process.returncode, first_fault=failure,
        first_fault_detail=fault_detail,
        wall_seconds=time.monotonic()-started, samples=samples, limits=profiler.LIMITS,
        memory_scope=("native job commit caps 4 GiB individual / 8 GiB aggregate; all known evidence-owner processes sampled; 120 recent samples"
                      if candidate else "writer OS peaks; per-role OS peaks in receipts; concurrent aggregate memory unqualified"),
        final_analysis_eligible=False, owned_parent_terminated=process.poll() is not None)
    ops.exclusive_json(control / "supervision.json", report)
    emit({k: v for k, v in report.items() if k != "samples"})
    return 0 if failure is None and process.returncode == 0 else (130 if process.returncode == 130 or failure == "KeyboardInterrupt" else 1)


def scientific_role(args):
    if args.checkpoint_policy == "incremental-candidate":
        # The supervisor creates the owned control directory; only evidence
        # workers require it to exist before installing publication accounting.
        if args.role == "supervise":
            return _scientific_role(args)
        startup["stage"] = "engine-import"
        load_engine()
        from shared_noise_candidate_ops_v1 import PublicationAccount
        control = ops.control_root(ops.nonfinal_root(args.root))
        startup["stage"] = "candidate-control-validation"
        ops.require(control.is_dir(), "owned-candidate-control-required")
        role = "writer" if args.role == "demo" else args.pass_id if args.role == "reconcile" else args.role
        account = PublicationAccount(control / (role+".usage.json"), role)
        with account.install(ev):
            result = _scientific_role(args)
        ops.exclusive_json(control / (role+".done.json"), dict(completed=True))
        return result
    return _scientific_role(args)


def _scientific_role(args):
    startup["stage"] = "engine-import"
    load_engine()
    startup["stage"] = "runtime-validation"
    ops.require(os.name == "nt", "native-windows-required")
    ops.require((3, 12) <= sys.version_info[:2] < (3, 14), "supported-existing-runtime-required")
    if args.role == "_publication-child":
        root = ops.nonfinal_root(args.root)
        io = ev.Durability(ops.POLICY)
        if args.boundary == "synced-pending":
            io.publish = lambda *_: os._exit(17)
        elif args.boundary == "linked-before-cleanup":
            io.sync_directory = lambda *_: os._exit(17)
        else:
            raise ValueError("publication-boundary-required")
        ev._publish(root, "record.json", b"nonfinal-artificial-publication", io)
        raise ValueError("crash-boundary-not-reached")
    if args.role == "demo":
        demo(args)
        return 0
    if args.role == "supervise":
        return supervise(args)
    if args.role == "retain-live":
        # Close the retainer's project import set before open_bundle captures
        # SourceBoundary origins. A later import must still fail closed.
        from puf_snn.experiments.shared_noise_checkpoint_candidate_v1 import LiveRetention
        startup["stage"] = "live-retention-initialization"
    p, bundle = open_roles(args)
    started, cpu = time.perf_counter(), time.process_time()
    if args.role == "retain-live":
        ops.require(args.checkpoint_policy == "incremental-candidate", "explicit-incremental-candidate-required")
        owner = LiveRetention(bundle, retention(p, bundle, writer=True))
        emit(dict(ready=True, pid=os.getpid()))
        while True:
            command = sys.stdin.readline(4096)
            ops.require(bool(command), "retention-transport-lost")
            request = json.loads(command)
            ops.require(set(request) == {"checkpoint"} and type(request["checkpoint"]) is int, "retention-command-conflict")
            proposal = prod.read(p["root"] / "proposals" / (str(request["checkpoint"])+".json"))
            startup["stage"] = "live-retention-checkpoint"
            anchor = owner.retain(proposal)
            emit(dict(checkpoint=proposal["checkpoint"], proposal_sha256=prod.plan.object_digest(proposal),
                      anchor_sha256=prod.plan.object_digest(anchor), pid=os.getpid(), administrative_independence_established=False))
            if proposal["terminal"]:
                return 0
    if args.role == "retain":
        ops.require(args.proposal is not None, "proposal-required")
        proposal = prod.read(args.proposal)
        result = retention(p, bundle, writer=True).retain(proposal,
            lambda: prod.observe(bundle, terminal=proposal["terminal"]))
        summary = dict(checkpoint=proposal["checkpoint"], anchor_sha256=prod.plan.object_digest(result),
                       pid=os.getpid(), administrative_independence_established=False)
    elif args.role == "reconcile":
        ops.require(args.pass_id is not None and args.receipt is not None, "pass-id-and-new-receipt-required")
        output = ops.nonfinal_root(args.receipt)
        summary = windows.issue_pass(bundle, pass_id=args.pass_id, retention=retention(p, bundle),
            verification_key=key_at(p["verification_key"]), output=output)
    elif args.role == "accept":
        ops.require(args.report is not None, "new-acceptance-report-required")
        first = ops.nonfinal_root(args.first_receipt or p["root"] / "pass-1.json")
        second = ops.nonfinal_root(args.second_receipt or p["root"] / "pass-2.json")
        summary = windows.accept_receipts(bundle, first, second,
            retention(p, bundle), key_at(p["verification_key"]))
        output = ops.nonfinal_root(args.report)
        ops.require(not output.is_relative_to(p["bundle"]) and not output.is_relative_to(p["protected"]),
                    "acceptance-outside-evidence-required")
        prod.publish(output.parent, output.name, summary, bundle.io)
    else:
        raise ValueError("unknown-scientific-role")
    summary.update(wall_seconds=time.perf_counter()-started, cpu_seconds=time.process_time()-cpu,
                   process_peak_bytes=prod.process_bytes())
    emit(summary)
    return 0


def main(argv=None):
    startup.clear()
    startup.update(stage="argument-validation", execution_preparation_reached=False,
                   attempt_specific_work_may_have_begun=False)
    args = parser().parse_args(argv)
    if args.role in FINAL_ROLES:
        emit(dict(status="FINAL_RELEASE_DISABLED", requested_operation=args.role,
            missing_gates=["scientific-decisions", "windows-policy-disposition", "host-and-access-qualification",
                "technical-review", "source-runtime-freeze", "reviewed-single-use-authorization"],
            final_execution_enabled=False, statistical_handoff_enabled=False))
        return 3
    startup["stage"] = "path-validation"
    ops.require(args.root is not None, "explicit-root-required")
    root = ops.nonfinal_root(args.root)
    if args.launch_gate is not None:
        startup["stage"] = "launch-gate-validation"
        ops.require(args.role == "demo" and args.launch_gate.absolute() == ops.control_root(root) / "launch.json",
                    "owned-launch-gate-required")
        deadline = time.monotonic() + 15
        while not args.launch_gate.exists():
            ops.require(time.monotonic() < deadline, "owned-launch-gate-timeout")
            time.sleep(.025)
        released = ops.read(args.launch_gate)
        ops.require(set(released) == {"root", "child_pid", "runtime"}
                    and released["root"] == str(root) and released["child_pid"] == os.getpid(),
                    "owned-launch-gate-conflict")
        ops.require(released["runtime"] == runtime_identity(), "owned-runtime-conflict")
    if args.role == "inventory":
        from inspect_shared_noise_execution_host_v1 import inventory
        report = inventory(ops.ROOT, root)
        ops.require(args.report is not None, "new-inventory-report-required")
        ops.exclusive_json(ops.nonfinal_root(args.report), report)
        emit(dict(status=report["status"], report=str(args.report)))
        return 3
    if args.role == "status":
        emit(ops.status(root))
        return 0
    if args.role == "resources":
        report = ops.projections(root)
        if args.report:
            ops.exclusive_json(ops.nonfinal_root(args.report), report)
        emit(report)
        return 0
    if args.role == "monitor":
        ops.require(1 <= args.samples <= 3600 and .25 <= args.interval <= 60, "bounded-monitor-required")
        for i in range(args.samples):
            value = ops.status(root)
            value["storage"] = ops.storage(root)
            owner_path = ops.control_root(root) / "owner.json"
            if owner_path.exists():
                owner = ops.read(owner_path)
                try:
                    identity = ops.process_identity(owner["child"]["pid"])
                    if identity["creation_ticks"] == owner["child"]["creation_ticks"]:
                        import profile_desktop_final_readiness_v1 as profiler
                        value["writer_memory"] = profiler.memory(identity["pid"])
                        value["writer_cpu_seconds"] = identity["cpu_seconds"]
                except ValueError:
                    value["writer_state"] = "not-live-or-not-accessible"
            emit(value)
            if i+1 < args.samples:
                time.sleep(args.interval)
        return 0
    if args.role == "stop":
        emit(ops.request_stop(root))
        return 0
    if args.role == "preflight":
        return preflight(args)
    startup["stage"] = "guard-import"
    load_scientific()
    startup["stage"] = "guarded-context-initialization"
    with guard.nonreserved_guard():
        if args.role == "inspect":
            load_engine()
            result = ops.status(root)
            inspections = []
            for segment in sorted((root / "bundle/segments").iterdir()):
                found = ev.inspect_journal(segment, segment / "fixture-evidence-journal")
                inspections.append(dict(segment=segment.name, issues=found.issues,
                    unresolved_started=len(found.unresolved_started), faults=len(found.faulted),
                    planned_unstarted=len(found.planned_unstarted), unknown_work_possible=found.unknown_work_possible))
            result["journal_inspections"] = inspections
            result["inspection_scope"] = "read-only journal integrity; protected-source replay only via reconcile"
            emit(result)
            return 0
        return scientific_role(args)


def entrypoint(argv=None):
    try:
        return main(argv)
    except KeyboardInterrupt:
        print("operator-or-reserved-boundary-stop-preserve-all-evidence", file=sys.stderr)
        return 130
    except Exception as error:
        # No protected exception payloads, command arguments or credentials.
        contract = fixed_contract(error)
        print(json.dumps(dict(status="windows-nonfinal-stopped", **startup,
            error_code="startup-contract-refused" if contract else "execution-stage-refused",
            failed_contract=contract), sort_keys=True), file=sys.stderr, flush=True)
        return 1


if __name__ == "__main__":
    raise SystemExit(entrypoint())

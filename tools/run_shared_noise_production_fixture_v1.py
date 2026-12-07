"""Explicit Windows fixture-process-only roles; never a reserved study CLI.

demo: provision isolated input, writer + separate retention processes + separate
read-only verification process. retain/verify must be deployed under independent
ACL-controlled roles for eventual production use; this same-user fixture does
not provide or claim that administrative independence. No dependencies installed.
"""

import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import secrets
import subprocess
import sys
import time
import shutil

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src/python"))
from puf_snn.experiments import shared_noise_final_production_v1 as production
from puf_snn.experiments import shared_noise_final_persistence_v1 as custody
from puf_snn.experiments import shared_noise_final_evidence_v1 as evidence


def key_at(path):
    raw = evidence._read(Path(path), 32)
    custody.require(len(raw) == 32, "fixture-key-required")
    return raw


def retention(args, bundle, *, writer=False):
    store = custody.ProtectedStore(args.anchors, key_at(args.anchor_key), fixture_only=True, read_only=not writer)
    return custody.AnchorRetention(store, bundle.binding())


def supervise(args):
    """Reuse the measured Windows supervisor; no full-study qualification claim."""
    import profile_desktop_final_readiness_v1 as profiler
    custody.require(os.name == "nt" and args.root is not None, "windows-fixture-supervision-required")
    root = custody.safe_root(args.root, fixture_only=True)
    custody.require(not root.exists() and root.parent.is_dir(), "new-supervised-root-required")
    command = [sys.executable, "-B", __file__, "demo", "--root", str(root), "--trials", str(args.trials),
               "--segment-attempts", str(args.segment_attempts)]
    output, error = root.parent / (root.name + "-stdout.jsonl"), root.parent / (root.name + "-stderr.txt")
    observed, started = [], time.monotonic()
    with output.open("x", encoding="utf-8") as out, error.open("x", encoding="utf-8") as err:
        process = subprocess.Popen(command, stdout=out, stderr=err, creationflags=subprocess.CREATE_NO_WINDOW)
        try:
            while process.poll() is None:
                pid_file, done_file = root / "writer-pid.json", root / "writer-done.json"
                pid = production.read(pid_file)["pid"] if pid_file.exists() else process.pid
                custody.require(type(pid) is int and pid > 0, "invalid-fixture-worker-pid")
                try:
                    memory = profiler.memory(pid)
                except RuntimeError:
                    if done_file.exists() or process.poll() is not None:
                        break
                    raise
                observed.append(memory)
                usage = profiler.inventory(root) if root.exists() else dict(files=0, logical_bytes=0)
                profiler.enforce(time.monotonic()-started, memory, usage, shutil.disk_usage(root.parent).free)
                time.sleep(.25)
        except BaseException:
            subprocess.run(["taskkill", "/PID", str(process.pid), "/T", "/F"],
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=False,
                           creationflags=subprocess.CREATE_NO_WINDOW)
            if process.poll() is None:
                process.kill()
            process.wait()
            raise
        process.wait(timeout=5)
    custody.require(process.returncode == 0, "supervised-fixture-refused-retain-residue")
    summary = production.read(root / "fixture-summary.json")
    report = dict(fixture_only=True, limits=profiler.LIMITS, wall_seconds=time.monotonic()-started,
        polling_seconds=.25, observed_peak={k: max(m[k] for m in observed) for k in observed[0]},
        final_storage=profiler.inventory(root), result=summary,
        monitor_scope="writer OS peak counters; whole fixture tree; separate roles have 60-second timeouts")
    production.publish(root.parent, root.name + "-supervision.json", report, evidence.Durability("fixture-process-only"))
    print(json.dumps(report, sort_keys=True))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("role", choices=("demo", "retain", "verify", "supervise"))
    parser.add_argument("--root", type=Path)
    parser.add_argument("--bundle", type=Path)
    parser.add_argument("--protected", type=Path)
    parser.add_argument("--custody-key", type=Path)
    parser.add_argument("--anchors", type=Path)
    parser.add_argument("--anchor-key", type=Path)
    parser.add_argument("--proposal", type=Path)
    parser.add_argument("--trials", type=int, default=1)
    parser.add_argument("--segment-attempts", type=int, default=512)
    args = parser.parse_args()
    if args.role == "supervise":
        supervise(args)
        return
    if args.role == "demo":
        custody.require(args.root is not None, "new-demo-root-required")
        root = custody.safe_root(args.root, fixture_only=True)
        io = evidence.Durability("fixture-process-only")
        custody.private_directory(root, io)
        production.publish(root, "writer-pid.json", dict(pid=os.getpid()), io)
        for name in ("keys", "anchors", "proposals"):
            custody.private_directory(root / name, io)
        for name in ("custody", "anchor"):
            evidence._publish(root / "keys", name + ".key", secrets.token_bytes(32), io)
        args.bundle, args.protected, args.anchors = root / "bundle", root / "protected", root / "anchors"
        args.custody_key, args.anchor_key = root / "keys/custody.key", root / "keys/anchor.key"
        bundle = production.prepare_nonfinal(args.bundle, args.protected, key_at(args.custody_key),
            trials=args.trials, segment_attempts=args.segment_attempts)
        bundle.begin()
        common = ["--bundle", str(args.bundle), "--protected", str(args.protected),
            "--custody-key", str(args.custody_key), "--anchors", str(args.anchors), "--anchor-key", str(args.anchor_key)]
        outputs = []
        def retain(proposal):
            path = root / "proposals" / (str(proposal["checkpoint"]) + ".json")
            production.publish(path.parent, path.name, proposal, io)
            result = subprocess.run([sys.executable, "-B", __file__, "retain", *common, "--proposal", str(path)],
                capture_output=True, text=True, timeout=60)
            custody.require(result.returncode == 0, "separate-retention-process-refused")
            outputs.append(json.loads(result.stdout))
        bundle.run(retain_checkpoint=retain, limits=production.ResourceLimits())
        result = subprocess.run([sys.executable, "-B", __file__, "verify", *common],
            capture_output=True, text=True, timeout=60)
        custody.require(result.returncode == 0, "separate-verification-process-refused")
        summary = json.loads(result.stdout)
        summary.update(writer_pid=os.getpid(), retention_processes=outputs, resource_peaks=bundle.peaks,
            source_full_checks=bundle.custodian.boundary.full_checks, source_file_count=len(bundle.metadata["snapshot"]["files"]))
        production.publish(root, "fixture-summary.json", summary, io)
        production.publish(root, "writer-done.json", dict(pid=os.getpid()), io)
        print(json.dumps(summary, sort_keys=True))
        return
    custody.require(all(x is not None for x in (args.bundle, args.protected, args.custody_key, args.anchors, args.anchor_key)),
                    "explicit-role-inputs-required")
    bundle = production.open_bundle(args.bundle, args.protected, key_at(args.custody_key))
    if args.role == "retain":
        custody.require(args.proposal is not None, "writer-proposal-required")
        proposed = production.read(args.proposal)
        anchor = retention(args, bundle, writer=True).retain(proposed,
            lambda: production.observe(bundle, terminal=proposed["terminal"]))
        print(json.dumps(dict(fixture_only=True, pid=os.getpid(), checkpoint=proposed["checkpoint"],
                             anchor_id=production.plan.object_digest(anchor))))
    else:
        first = production.reconcile(bundle, pass_id="read-only-process-pass-1")
        second = production.reconcile(bundle, pass_id="read-only-process-pass-2")
        accepted = production.accept_nonfinal(bundle, first, second, retention(args, bundle))
        # Exercise a guarded handoff with verified inputs, without final bootstrap.
        production.nonfinal_statistical_handoff(accepted)
        print(json.dumps(dict(accepted.summary, verifier_pid=os.getpid(), source_readings_per_pass=first.source_readings,
            replay_decodes_per_pass=first.reconstruction.replay_decodes,
            enrollment_check_decodes_per_pass=first.reconstruction.enrollment_check_decodes,
            enrollment_reference_regenerations_per_pass=first.reference_regenerations,
            enrollment_helper_regenerations_per_pass=first.helper_regenerations,
            retained_protocol_attempts=first.protocol_attempts), sort_keys=True))


if __name__ == "__main__":
    try:
        main()
    except Exception:
        # No backend exception payloads, credential material or paths in logs.
        print("nonfinal-production-fixture-stopped", file=sys.stderr)
        sys.exit(1)

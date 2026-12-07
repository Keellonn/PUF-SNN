"""Explicit NONFINAL incremental candidate qualification, with historical caps.

Use the same inventory/preflight/supervise/status/stop interfaces as the historical
Windows tool. This wrapper opts into live retention, segment progress and bounded
one-second supervision. It never admits reserved final inputs or final bootstrap.
"""
import json
import os
from pathlib import Path
import queue
import subprocess
import sys
import threading
import time

import shared_noise_windows_ops_v1 as ops


class LiveRetainerTransport:
    def __init__(self, root):
        self.messages = queue.Queue(maxsize=2)
        self.error = None
        self.process = subprocess.Popen([sys._base_executable, "-B", str(Path(__file__).with_name("run_shared_noise_windows_v1.py")),
            "retain-live", "--root", str(root), "--checkpoint-policy", "incremental-candidate"],
            # Preserve the role's fixed secret-safe refusal in the supervisor's
            # existing stderr evidence instead of discarding it.
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=None, text=True,
            env=dict(os.environ, __PYVENV_LAUNCHER__=sys.executable),
            creationflags=subprocess.CREATE_NO_WINDOW)
        def receive():
            try:
                while True:
                    line = self.process.stdout.readline(65537)
                    if not line:
                        return
                    ops.require(len(line) <= 65536 and line.endswith("\n"), "bounded-retention-response-required")
                    self.messages.put_nowait(json.loads(line))
            except BaseException as error:
                self.error = type(error).__name__
        self.reader = threading.Thread(target=receive, daemon=True)
        self.reader.start()
        try:
            ready = self.response()
            ops.require(ready == dict(ready=True, pid=self.process.pid), "retention-owner-ready-conflict")
        except BaseException:
            self.close()
            raise

    def ensure_live(self):
        ops.require(self.process.poll() is None and self.error is None, "independent-retention-context-lost")

    def response(self):
        deadline = time.monotonic()+120
        while True:
            ops.require(self.error is None, "retention-response-refused")
            try:
                return self.messages.get(timeout=.25)
            except queue.Empty:
                self.ensure_live()
                ops.require(time.monotonic() < deadline, "retention-response-timeout")

    def retain(self, proposal):
        self.ensure_live()
        tick = time.perf_counter()
        self.process.stdin.write(json.dumps(dict(checkpoint=proposal["checkpoint"]))+"\n")
        self.process.stdin.flush()
        result = self.response()
        from puf_snn.experiments.shared_noise_final_plan_v1 import object_digest
        ops.require(result["checkpoint"] == proposal["checkpoint"] and result["pid"] == self.process.pid
                    and result["proposal_sha256"] == object_digest(proposal), "retention-response-binding-conflict")
        result["transport_wall_seconds"] = time.perf_counter()-tick
        return result

    def finish(self):
        ops.require(self.process.wait(timeout=5) == 0 and self.error is None and self.messages.empty(),
                    "terminal-retention-process-refused")

    def close(self):
        if self.process.poll() is None:
            self.process.kill()
            self.process.wait(timeout=15)
        for stream in (self.process.stdin, self.process.stdout):
            stream.close()


def sampled_usage(control, *, observation=None):
    """Fixed owner/log filenames, no recursive inventory inside stop poll."""
    from inspect_shared_noise_execution_host_v1 import memory as host_memory
    from profile_desktop_final_readiness_v1 import memory
    result = dict(files=0, logical_bytes=0, allocated_4k_estimate=0)
    host = host_memory()
    if observation is not None:
        observation["host_memory"] = host
    # Qualification retains its historical memory/disk caps; these headroom
    # observations are a bounded nonreserved mechanism test, not final admission.
    ops.require(host["available_physical_bytes"] >= 2*1024**3
                and host["available_pagefile_bytes"] >= 1024**3, "qualification-host-memory-floor")
    for role in ("writer", "retain-live", "pass-1", "pass-2", "accept"):
        path = control / (role+".usage.json")
        if path.exists():
            row = ops.read(path)
            for key in result:
                result[key] += row[key]
            try:
                live = ops.process_identity(row["pid"])
                ops.require(live["creation_ticks"] == row["creation_ticks"], "owner-pid-conflict")
                mem = memory(row["pid"])
            except (RuntimeError, ValueError):
                ops.require((control / (role+".done.json")).exists(), "resource-owner-lost")
            else:
                ops.require(mem["private_commit"] <= 4*1024**3, "individual-memory-stop")
        for suffix in (".usage.json", ".usage.json.new", ".done.json"):
            try:
                size = (control / (role+suffix)).stat().st_size
            except FileNotFoundError:
                continue
            result["files"] += 1
            result["logical_bytes"] += size
            result["allocated_4k_estimate"] += (size+4095)//4096*4096
    for name in ("stdout.jsonl", "stderr.txt", "owner.json", "launch.json", "stop-request.json"):
        path = control / name
        if path.exists():
            size = path.stat().st_size
            result["files"] += 1
            result["logical_bytes"] += size
            result["allocated_4k_estimate"] += (size+4095)//4096*4096
    return result


if __name__ == "__main__":
    import run_shared_noise_windows_v1 as legacy
    raise SystemExit(legacy.entrypoint([*sys.argv[1:], "--checkpoint-policy", "incremental-candidate"]))

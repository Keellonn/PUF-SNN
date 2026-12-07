"""Bounded candidate supervision using existing Windows Job/counter mechanisms.

Diagnostic publication accounting is separate from scientific verification.
Counters include every producer's pending reservation and immutable publication.
Stable complete inventories remain mandatory at quiescent audit boundaries.
"""
from collections import deque
from contextlib import contextmanager
import ctypes
from ctypes import wintypes
from dataclasses import asdict, dataclass
from hashlib import sha256
import json
import os
from pathlib import Path
import shutil
import threading
import time

import shared_noise_windows_ops_v1 as ops

GiB = 1024**3


@dataclass(frozen=True)
class FinalLimits:
    total_seconds: int = 48*3600
    setup_seconds: int = 2*3600
    writer_seconds: int = 16*3600
    replay_seconds: int = 12*3600
    acceptance_seconds: int = 2*3600
    process_commit: int = 6*GiB
    tree_commit: int = 13*GiB
    admission_physical: int = 16*GiB
    admission_commit: int = 16*GiB
    physical_floor: int = 8*GiB
    commit_floor: int = 3*GiB
    logical_bytes: int = 12*GiB
    allocation_estimate: int = 16*GiB
    files: int = 900000
    admission_disk: int = 56*GiB
    disk_floor: int = 16*GiB

    def check(self, *, elapsed, phase_elapsed, phase, memory, host, usage, free, admission=False):
        duration = {"setup": self.setup_seconds, "writer": self.writer_seconds,
                    "pass-1": self.replay_seconds, "pass-2": self.replay_seconds,
                    "acceptance": self.acceptance_seconds}[phase]
        ops.require(elapsed <= self.total_seconds and phase_elapsed <= duration, "phase-or-total-wall-stop")
        ops.require(memory.get("private_commit", 0) <= self.process_commit, "individual-process-commit-stop")
        ops.require(host["available_physical_bytes"] >= (self.admission_physical if admission else self.physical_floor)
                    and host["available_pagefile_bytes"] >= (self.admission_commit if admission else self.commit_floor),
                    "host-memory-headroom-stop")
        ops.require(free >= (self.admission_disk if admission else self.disk_floor), "disk-headroom-stop")
        ops.require(usage["logical_bytes"] <= self.logical_bytes and usage["files"] <= self.files
                    and usage["allocated_4k_estimate"] <= self.allocation_estimate, "evidence-accounting-stop")


def path_safe(path):
    raw = os.fspath(path)
    ops.require(not raw.startswith(("\\\\", "//")) and ".." not in Path(raw).parts, "unsafe-candidate-path")
    result = Path(path).absolute()
    for parent in (result, *result.parents):
        ops.require(not parent.is_symlink() and not parent.is_junction()
                    and parent.name.rstrip(" .") == parent.name and ":" not in parent.name,
                    "linked-candidate-path")
    return result


def sid():
    """Actual Windows token user; no account names or attestations invented."""
    import csv
    import subprocess
    result = subprocess.run(["whoami", "/user", "/fo", "csv", "/nh"], capture_output=True, text=True, timeout=10)
    ops.require(result.returncode == 0, "token-user-unavailable")
    rows = list(csv.reader(result.stdout.splitlines()))
    ops.require(len(rows) == 1 and len(rows[0]) == 2 and rows[0][1].startswith("S-1-"), "token-user-conflict")
    return rows[0][1]


def security_identity(path):
    """Exact owner/group/DACL descriptor bytes, separate from access test evidence."""
    api = ctypes.WinDLL("advapi32", use_last_error=True)
    api.GetFileSecurityW.argtypes = [wintypes.LPCWSTR, wintypes.DWORD, ctypes.c_void_p,
                                    wintypes.DWORD, ctypes.POINTER(wintypes.DWORD)]
    needed = wintypes.DWORD()
    api.GetFileSecurityW(str(path), 7, None, 0, ctypes.byref(needed))
    ops.require(0 < needed.value <= 65536, "bounded-security-descriptor-required")
    value = ctypes.create_string_buffer(needed.value)
    ops.require(api.GetFileSecurityW(str(path), 7, value, len(value), ctypes.byref(needed)), "dacl-read-refused")
    return sha256(value.raw[:needed.value]).hexdigest()


class PublicationAccount:
    """One telemetry file per owner; bounded, replaceable and explicitly untrusted.

    Raw pending+target names are temporarily charged twice. Owners must start
    before any publication. Existing data is inventoried once by the supervisor.
    This accounting never supplies an acceptance or custody identity.
    """
    def __init__(self, path, role):
        self.path, self.role = Path(path), role
        self.bytes = self.files = self.rounded = self.pending_bytes = self.pending_files = 0
        self.last, self.lock = 0., threading.Lock()
        self.creation_ticks = ops.process_identity()["creation_ticks"]

    def sample(self, force=False):
        if not force and time.monotonic()-self.last < 1:
            return
        value = dict(role=self.role, pid=os.getpid(), creation_ticks=self.creation_ticks, files=self.files+self.pending_files,
                     logical_bytes=self.bytes+self.pending_bytes,
                     allocated_4k_estimate=self.rounded+((self.pending_bytes+4095)//4096)*4096,
                     timestamp=time.time(), diagnostic_only=True)
        pending = self.path.with_name(self.path.name+".new")
        with pending.open("w", encoding="utf-8") as handle:
            json.dump(value, handle)
        os.replace(pending, self.path)
        self.last = time.monotonic()

    @contextmanager
    def install(self, evidence):
        original = evidence._publish
        def publication(directory, name, raw, io):
            with self.lock:
                self.pending_bytes += 2*len(raw)
                self.pending_files += 2
                self.sample()
            # On failure leave the conservative pending reservation charged.
            result = original(directory, name, raw, io)
            with self.lock:
                self.pending_bytes -= 2*len(raw)
                self.pending_files -= 2
                self.bytes += len(raw)
                self.rounded += ((len(raw)+4095)//4096)*4096
                self.files += 1
                self.sample()
            return result
        evidence._publish = publication
        try:
            self.sample(True)
            yield self
        finally:
            evidence._publish = original
            self.sample(True)


def complete_inventory(roots):
    """Quiescent-boundary audit, not called by the one-second stop poll."""
    result = dict(files=0, logical_bytes=0, allocated_4k_estimate=0)
    seen = set()
    for root in roots:
        root = path_safe(root)
        for path in root.rglob("*"):
            path_safe(path)
            if path.is_file():
                ops.require(path not in seen, "overlapping-accounting-roots")
                seen.add(path)
                size = path.stat().st_size
                result["files"] += 1
                result["logical_bytes"] += size
                result["allocated_4k_estimate"] += (size+4095)//4096*4096
    return result


class SharedJob:
    """One named kernel Job across real, externally launched Windows role tokens.

    SDDL is supplied by the administrator's reviewed release, not generated from
    guessed accounts. Worker joins current process; no PID-file termination.
    Supervisor owns kill-on-close handle. An existing named job is refused.
    """
    def __init__(self, name, *, limits=None, sddl=None):
        ops.require(os.name == "nt" and name.startswith("Local\\PUF-SNN-"), "reviewed-job-name-required")
        self.api = ctypes.WinDLL("kernel32", use_last_error=True)
        self.api.CloseHandle.argtypes = [wintypes.HANDLE]
        self.api.AssignProcessToJobObject.argtypes = [wintypes.HANDLE, wintypes.HANDLE]
        self.api.GetCurrentProcess.restype = wintypes.HANDLE
        self.api.TerminateJobObject.argtypes = [wintypes.HANDLE, wintypes.UINT]
        self.api.SetInformationJobObject.argtypes = [wintypes.HANDLE, ctypes.c_int, ctypes.c_void_p, wintypes.DWORD]
        self.handle = None
        if limits is None:
            self.api.OpenJobObjectW.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.LPCWSTR]
            self.api.OpenJobObjectW.restype = wintypes.HANDLE
            self.handle = self.api.OpenJobObjectW(1, False, name)
            ops.require(bool(self.handle), "live-supervisor-job-required")
            try:
                joined = self.api.AssignProcessToJobObject(self.handle, self.api.GetCurrentProcess())
                ops.require(joined, "worker-job-join-refused-"+str(ctypes.get_last_error()))
            finally:
                # Membership persists without a worker handle. Supervisor must
                # own the LAST handle so its death activates KILL_ON_JOB_CLOSE.
                self.api.CloseHandle(self.handle)
                self.handle=None
            return
        adv = ctypes.WinDLL("advapi32", use_last_error=True)
        adv.ConvertStringSecurityDescriptorToSecurityDescriptorW.argtypes = [
            wintypes.LPCWSTR, wintypes.DWORD, ctypes.POINTER(ctypes.c_void_p), ctypes.c_void_p]
        descriptor = ctypes.c_void_p()
        ops.require(type(sddl) is str and adv.ConvertStringSecurityDescriptorToSecurityDescriptorW(
            sddl, 1, ctypes.byref(descriptor), None), "reviewed-job-dacl-required")
        class Security(ctypes.Structure):
            _fields_ = [("length", wintypes.DWORD), ("descriptor", ctypes.c_void_p), ("inherit", wintypes.BOOL)]
        class Basic(ctypes.Structure):
            _fields_ = [("process_time", ctypes.c_int64), ("job_time", ctypes.c_int64), ("flags", wintypes.DWORD),
                        ("min_ws", ctypes.c_size_t), ("max_ws", ctypes.c_size_t), ("processes", wintypes.DWORD),
                        ("affinity", ctypes.c_size_t), ("priority", wintypes.DWORD), ("scheduling", wintypes.DWORD)]
        class Extended(ctypes.Structure):
            _fields_ = [("basic", Basic), ("io", ctypes.c_uint64*6), ("process_memory", ctypes.c_size_t),
                        ("job_memory", ctypes.c_size_t), ("peak_process", ctypes.c_size_t), ("peak_job", ctypes.c_size_t)]
        self.extended_type = Extended
        try:
            attrs = Security(ctypes.sizeof(Security), descriptor, False)
            self.api.CreateJobObjectW.argtypes = [ctypes.POINTER(Security), wintypes.LPCWSTR]
            self.api.CreateJobObjectW.restype = wintypes.HANDLE
            ctypes.set_last_error(0)
            self.handle = self.api.CreateJobObjectW(ctypes.byref(attrs), name)
            ops.require(self.handle and ctypes.get_last_error() != 183, "new-supervisor-job-required")
            bounds = Extended()
            bounds.basic.flags = 0x2000 | 0x100 | 0x200
            bounds.process_memory, bounds.job_memory = limits.process_commit, limits.tree_commit
            ops.require(self.api.SetInformationJobObject(self.handle, 9, ctypes.byref(bounds), ctypes.sizeof(bounds)),
                        "kernel-memory-limits-refused")
        except BaseException:
            self.close()
            raise
        finally:
            self.api.LocalFree.argtypes = [ctypes.c_void_p]
            self.api.LocalFree(descriptor)

    def terminate(self):
        ops.require(self.handle and self.api.TerminateJobObject(self.handle, 130), "job-termination-unconfirmed")

    def memory(self):
        value = self.extended_type()
        self.api.QueryInformationJobObject.argtypes = [wintypes.HANDLE, ctypes.c_int, ctypes.c_void_p,
                                                       wintypes.DWORD, ctypes.c_void_p]
        ops.require(self.api.QueryInformationJobObject(self.handle, 9, ctypes.byref(value), ctypes.sizeof(value), None),
                    "kernel-job-accounting-unavailable")
        return dict(peak_process_commit=value.peak_process, peak_job_commit=value.peak_job,
                    process_commit_limit=value.process_memory, job_commit_limit=value.job_memory)

    def close(self):
        if self.handle:
            self.api.CloseHandle(self.handle)
            self.handle = None


def reviewed_supervisor(value, source_root):
    """Read-only standard-library supervisor admission; no numerical imports."""
    from puf_snn.experiments import shared_noise_final_contracts_v1 as contract
    binding, paths = value["binding"], value["paths"]
    trusted = value["version"] == contract.TRUSTED_VERSION
    if trusted:
        contract.validate_operator(value)
    ops.require(sid() == value["roles"]["supervisor"] and binding["host"] == dict(
        computer=os.environ.get("COMPUTERNAME"), platform=os.name), "reviewed-supervisor-token-and-host-required")
    ops.require(binding["limits"] == asdict(FinalLimits()), "reviewed-limits-required")
    ops.require(binding["checkpoint_policy"] == "incremental-segments-terminal-full-v1-proposed"
                and binding["durability"] == ops.POLICY, "reviewed-execution-policies-required")
    for name in ("control", "ledger", "source"):
        location = path_safe(paths[name])
        ops.require(location.is_dir() and (trusted or security_identity(location) == value["access"][name]["root_security_sha256"]), "supervisor-access-conflict")
    ops.require(Path(paths["source"]).resolve() == source_root.resolve(), "protected-supervisor-source-required")
    freeze = contract.read(value["records"][value["gates"]["source-runtime-freeze"]["record"]], contract.CONTROL_LIMIT)
    snapshot = freeze["snapshot"]
    ops.require(contract.digest(snapshot) == binding["source_id"] and contract.digest(snapshot["environment"])
                == binding["runtime_id"], "supervisor-frozen-source-runtime-binding")
    for name, expected in snapshot["files"].items():
        path = path_safe(source_root / name)
        ops.require(path.is_relative_to(source_root) and sha256(path.read_bytes()).hexdigest() == expected,
                    "supervisor-source-bytes-conflict")
    for name, expected in snapshot["environment"]["artifacts"].items():
        ops.require(sha256(path_safe(name).read_bytes()).hexdigest() == expected, "supervisor-runtime-artifact-conflict")
    if binding["plan_id"] is not None:
        for name in ("run.json", "plan.json"):
            path = path_safe(Path(paths["bundle"])/name)
            ops.require(sha256(path.read_bytes()).hexdigest() == freeze["prepared_artifacts"][name], "prepared-freeze-conflict")
    roots = [path_safe(paths[k]) for k in ("run", "protected", "anchors", "control", "ledger")]
    ops.require(all(a != b and not a.is_relative_to(b) and not b.is_relative_to(a)
                for i,a in enumerate(roots) for b in roots[i+1:]), "disjoint-supervised-roots-required")
    volumes = []
    for root in roots:
        info = ops.volume(root if root.exists() else root.parent)
        ops.require(info["filesystem"] == "NTFS" and info["drive_type"] == 3, "local-fixed-ntfs-required")
        volumes.append((info["root"],info["serial"]))
    ops.require(len(set(volumes))==1,"one-reviewed-evidence-volume-required")
    return roots


class ObservedProcess:
    """Retain a real handle before work so even a short failing exit is checked."""
    def __init__(self, identity):
        self.api = ctypes.WinDLL("kernel32", use_last_error=True)
        self.api.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
        self.api.OpenProcess.restype = wintypes.HANDLE
        self.api.GetExitCodeProcess.argtypes = [wintypes.HANDLE, ctypes.POINTER(wintypes.DWORD)]
        self.api.WaitForSingleObject.argtypes = [wintypes.HANDLE, wintypes.DWORD]
        self.api.CloseHandle.argtypes = [wintypes.HANDLE]
        self.handle = self.api.OpenProcess(0x101000, False, identity["pid"])
        ops.require(bool(self.handle), "owner-process-handle-required")
        try:
            ops.require(ops.process_identity(identity["pid"])["creation_ticks"] == identity["creation_ticks"], "owner-process-identity-conflict")
        except BaseException:
            self.close()
            raise

    def code(self):
        if self.api.WaitForSingleObject(self.handle, 0) == 258:
            return None
        value = wintypes.DWORD()
        ops.require(self.api.GetExitCodeProcess(self.handle, ctypes.byref(value)), "owner-exit-code-required")
        return value.value

    def close(self):
        if self.handle:
            self.api.CloseHandle(self.handle)
            self.handle = None


def monitor(control, roots, *, limits, job_name, job_sddl, preparation=False, permit_expires=None, binding_sha256=None, started_at=None, observe_exits=False):
    """No recurring recursive walk; bounded six-owner telemetry + host/process checks."""
    from inspect_shared_noise_execution_host_v1 import memory as host_memory
    from profile_desktop_final_readiness_v1 import memory
    control = Path(control)
    roles = ("setup", "retainer", "writer", "pass-1", "pass-2", "acceptance")
    baseline = complete_inventory(roots)
    disk_root = roots[0] if roots[0].exists() else roots[0].parent
    initial_free = shutil.disk_usage(disk_root).free
    limits.check(elapsed=0, phase_elapsed=0, phase="setup", memory={}, host=host_memory(), usage=baseline,
                 free=initial_free, admission=True)
    started = phase_started = started_at if started_at is not None else time.monotonic()
    phase, samples, failure = "setup", deque(maxlen=120), None
    peaks = dict(files=0, logical_bytes=0, allocated_4k_estimate=0, peak_job_commit=0, peak_process_commit=0)
    job = SharedJob(job_name, limits=limits, sddl=job_sddl)
    owners, exits = {}, {}
    def check_owners():
        for role in roles:
            path = control / (role+".usage.json")
            if role not in owners and path.exists():
                owners[role] = ObservedProcess(ops.read(path))
                ops.exclusive_json(control/(role+".observed.json"), dict(observed=True))
            if role in owners and role not in exits:
                code = owners[role].code()
                if code is not None:
                    ops.require(code == 0 and (control/(role+".done.json")).exists(), "evidence-owner-unsuccessful-exit")
                    exits[role] = code
                    ops.exclusive_json(control/(role+".exited.json"), dict(exit_code=code))
    try:
        ops.exclusive_json(control / "supervisor-live.json", dict(job_name=job_name, **ops.process_identity(),
                           limits=asdict(limits), binding_sha256=binding_sha256, permit_expires=permit_expires, automatic_resume=False))
        while not (control / ("setup.done.json" if preparation else "acceptance.done.json")).exists():
            if observe_exits:
                check_owners()
            ops.require(not (control / "stop-request.json").exists(), "researcher-stop")
            ops.require(permit_expires is None or time.time() < permit_expires, "live-permit-expired")
            next_phase = phase
            for current, following in (("setup", "writer"), ("writer", "pass-1"), ("pass-1", "pass-2"),
                                       ("pass-2", "acceptance")):
                if phase == current and (control / (current+".done.json")).exists():
                    next_phase = following
            if next_phase != phase:
                phase, phase_started = next_phase, time.monotonic()
            usage = dict(baseline)
            # Conservative reserve for native journal leases, authorization
            # claims and controller/report publication outside the core hook.
            usage["files"] += 64
            usage["logical_bytes"] += 4*1024**2
            usage["allocated_4k_estimate"] += 4*1024**2
            # Fixed known names only: bounded diagnostics/control publications.
            # Core evidence, proposals, acks and receipts use owner accounting.
            for name in ("supervisor-live.json", "stop-request.json", *(r+suffix for r in roles
                         for suffix in (".usage.json", ".usage.json.new", ".stdout.txt", ".stderr.txt"))):
                path = control / name
                try:
                    size = path.stat().st_size
                except FileNotFoundError:
                    continue
                usage["files"] += 1
                usage["logical_bytes"] += size
                usage["allocated_4k_estimate"] += (size+4095)//4096*4096
            process_samples = {}
            for role in roles:
                path = control / (role+".usage.json")
                if path.exists():
                    row = ops.read(path)
                    for k in usage:
                        usage[k] += row[k]
                    try:
                        live = ops.process_identity(row["pid"])
                        ops.require(live["creation_ticks"] == row["creation_ticks"], "evidence-owner-pid-reused")
                        mem = memory(row["pid"])
                    except (RuntimeError, ValueError):
                        ops.require((control / (role+".done.json")).exists(), "evidence-owner-process-lost")
                    else:
                        ops.require(mem["private_commit"] <= limits.process_commit, "individual-process-commit-stop")
                        process_samples[role] = mem
            # Control/log/receipt producers also publish through their owner hook.
            free = shutil.disk_usage(disk_root).free
            limits.check(elapsed=time.monotonic()-started, phase_elapsed=time.monotonic()-phase_started,
                         phase=phase, memory={}, host=host_memory(), usage=usage, free=free)
            job_memory = job.memory()
            ops.require(job_memory["peak_job_commit"] <= limits.tree_commit
                        and job_memory["peak_process_commit"] <= limits.process_commit, "observed-job-memory-overshoot-stop")
            for name in usage:
                peaks[name] = max(peaks[name], usage[name])
            for name in ("peak_job_commit", "peak_process_commit"):
                peaks[name] = max(peaks[name], job_memory[name])
            samples.append(dict(seconds=time.monotonic()-started, phase=phase, usage=usage,
                                processes=process_samples, job_memory=job_memory, volume_free_bytes=free))
            time.sleep(1)
        # Owner done files are diagnostic scheduling signals. Wait for actual
        # process exit before taking a stable inventory; no new work is launched.
        exit_deadline=time.monotonic()+60
        if observe_exits:
            expected = {"setup"} if preparation else {"writer", "retainer", "pass-1", "pass-2", "acceptance"}
            while set(exits) != expected:
                check_owners()
                ops.require(time.monotonic() < exit_deadline and not (control/"stop-request.json").exists(), "owner-exit-confirmation-required")
                time.sleep(.1)
        for role in (() if observe_exits else roles):
            path=control/(role+".usage.json")
            if not path.exists():
                continue
            row=ops.read(path)
            while True:
                try:
                    live=ops.process_identity(row["pid"])
                except ValueError:
                    break
                if live["creation_ticks"] != row["creation_ticks"]:
                    break
                ops.require(time.monotonic()<exit_deadline,"evidence-owner-exit-unconfirmed")
                ops.require(not (control/"stop-request.json").exists(),"researcher-stop")
                time.sleep(1)
        stable = complete_inventory(roots)
        limits.check(elapsed=time.monotonic()-started, phase_elapsed=time.monotonic()-phase_started,
                     phase=phase, memory={}, host=host_memory(), usage=stable, free=shutil.disk_usage(disk_root).free)
        return dict(status="supervised-complete", owner_exit_codes=exits, samples=list(samples), peaks=peaks, initial_inventory=baseline,
                    final_inventory=stable, volume_growth_bytes=initial_free-shutil.disk_usage(disk_root).free,
                    volume_growth_scope="whole volume change, includes unrelated writers; not file allocation")
    except BaseException as error:
        job.terminate()
        ops.exclusive_json(control / "supervisor-stop.json", dict(status="INCOMPLETE", phase=phase,
            elapsed_seconds=time.monotonic()-started, phase_seconds=time.monotonic()-phase_started,
            error_type=type(error).__name__, peaks=peaks, recent_samples=list(samples), automatic_resume=False,
            unknown_unrecorded_work_possible=True))
        raise
    finally:
        for owner in owners.values():
            owner.close()
        job.close()

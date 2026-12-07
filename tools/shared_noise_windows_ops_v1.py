"""Standard-library, non-sampling Windows inventory and diagnostic operations.

These counters are provisional diagnostics, never replay or acceptance. No
process is selected for termination from an on-disk PID. Only the live owning
supervisor terminates its own Popen child after an exclusive stop request.
"""
from datetime import datetime, timezone
from hashlib import sha256
import ctypes
from ctypes import wintypes
import json
import os
from pathlib import Path
import subprocess
import sys

POLICY = "windows-file-sync-v1"
ROOT = Path(__file__).resolve().parents[1]


def require(value, code):
    if not value:
        raise ValueError(code)


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True, allow_nan=False).encode()


def read(path):
    path = Path(path)
    require(not path.is_symlink() and not path.is_junction() and path.stat().st_size <= 128*1024*1024,
            "unsafe-diagnostic-file")
    def unique(items):
        result = {}
        for k, v in items:
            require(k not in result, "duplicate-json-key")
            result[k] = v
        return result
    return json.loads(path.read_bytes(), object_pairs_hook=unique,
                      parse_constant=lambda _: require(False, "nonfinite-json"))


def exclusive_json(path, value):
    """Control/diagnostic files only; core evidence uses evidence._publish."""
    raw = canonical(value)
    with Path(path).open("xb") as handle:
        handle.write(raw)
        handle.flush()
        os.fsync(handle.fileno())


def nonfinal_root(path):
    raw = os.fspath(path)
    require(not raw.startswith(("\\\\", "//")) and ".." not in Path(raw).parts, "unsafe-nonfinal-root")
    path = Path(path).absolute()
    allowed = (ROOT / "tmp").resolve()
    require(path.is_relative_to(allowed) and path != allowed, "repository-tmp-root-required")
    for parent in (path, *path.parents):
        require(not parent.is_symlink() and not parent.is_junction()
                and parent.name.rstrip(" .") == parent.name and ":" not in parent.name,
                "linked-or-aliased-root")
    return path


def control_root(root):
    return root.with_name(root.name + "-control")


def volume(path):
    if os.name != "nt":
        return dict(filesystem=None, status="native-windows-required")
    api = ctypes.WinDLL("kernel32", use_last_error=True)
    location = ctypes.create_unicode_buffer(32768)
    api.GetVolumePathNameW.argtypes = [wintypes.LPCWSTR, wintypes.LPWSTR, wintypes.DWORD]
    require(api.GetVolumePathNameW(str(Path(path).resolve()), location, len(location)), "volume-path-unavailable")
    name, filesystem = ctypes.create_unicode_buffer(261), ctypes.create_unicode_buffer(261)
    serial, component, flags = wintypes.DWORD(), wintypes.DWORD(), wintypes.DWORD()
    api.GetVolumeInformationW.argtypes = [wintypes.LPCWSTR, wintypes.LPWSTR, wintypes.DWORD,
        ctypes.POINTER(wintypes.DWORD), ctypes.POINTER(wintypes.DWORD), ctypes.POINTER(wintypes.DWORD),
        wintypes.LPWSTR, wintypes.DWORD]
    require(api.GetVolumeInformationW(location.value, name, len(name), ctypes.byref(serial),
        ctypes.byref(component), ctypes.byref(flags), filesystem, len(filesystem)), "volume-info-unavailable")
    api.GetDriveTypeW.argtypes = [wintypes.LPCWSTR]
    return dict(root=location.value, filesystem=filesystem.value, serial=serial.value,
                flags=flags.value, drive_type=api.GetDriveTypeW(location.value))


def process_identity(pid=None):
    require(os.name == "nt", "native-windows-required")
    api = ctypes.WinDLL("kernel32", use_last_error=True)
    api.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
    api.OpenProcess.restype = wintypes.HANDLE
    api.CloseHandle.argtypes = [wintypes.HANDLE]
    api.GetProcessTimes.argtypes = [wintypes.HANDLE] + [ctypes.POINTER(wintypes.FILETIME)]*4
    process_id = os.getpid() if pid is None else pid
    handle = api.OpenProcess(0x1000, False, process_id)
    require(bool(handle), "process-identity-unavailable")
    try:
        created, exited, kernel, user = (wintypes.FILETIME() for _ in range(4))
        require(api.GetProcessTimes(handle, ctypes.byref(created), ctypes.byref(exited),
            ctypes.byref(kernel), ctypes.byref(user)), "process-times-unavailable")
        def ticks(t):
            return (t.dwHighDateTime << 32) | t.dwLowDateTime
        return dict(pid=process_id, creation_ticks=ticks(created),
                    cpu_seconds=(ticks(kernel)+ticks(user))/10_000_000)
    finally:
        api.CloseHandle(handle)


def storage(root):
    files, logical, allocated, rounded = 0, 0, 0, 0
    api = ctypes.WinDLL("kernel32", use_last_error=True) if os.name == "nt" else None
    if api:
        api.GetCompressedFileSizeW.argtypes = [wintypes.LPCWSTR, ctypes.POINTER(wintypes.DWORD)]
        api.GetCompressedFileSizeW.restype = wintypes.DWORD
    for path in root.rglob("*"):
        require(not path.is_symlink() and not path.is_junction(), "linked-diagnostic-tree")
        try:
            if not path.is_file():
                continue
            size = path.stat().st_size
            high = wintypes.DWORD()
            if api:
                ctypes.set_last_error(0)
                low = api.GetCompressedFileSizeW(str(path), ctypes.byref(high))
                require(low != 0xffffffff or ctypes.get_last_error() == 0, "allocation-query-failed")
                allocation = (high.value << 32) | low
            else:
                allocation = size
        except FileNotFoundError:
            continue  # Live diagnostic walk can race pending/lease removal.
        files, logical, allocated = files+1, logical+size, allocated+allocation
        rounded += (size+4095)//4096*4096
    return dict(files=files, logical_bytes=logical, compressed_file_size_api_bytes=allocated,
                allocated_4k_estimate=rounded,
                allocation_scope="4 KiB rounding is a file-data planning estimate; API sum is not ordinary NTFS physical allocation; excludes MFT/directories/security/journal/snapshots")


def status(root):
    """Read-only public counters. Changing/partial files cause refusal, no repair."""
    root = nonfinal_root(root)
    bundle = root / "bundle"
    pending = sum(1 for _ in root.rglob("*.pending")) if root.exists() else 0
    segments, started, completed, faults, sealed = 0, 0, 0, 0, 0
    planned = None
    if (bundle / "run.json").exists():
        meta = read(bundle / "run.json")
        require(meta.get("fixture_only") is True and meta.get("durability") == POLICY, "windows-nonfinal-bundle-required")
        planned = len(meta["schedule"])
    if (bundle / "segments").exists():
        for segment in (bundle / "segments").iterdir():
            require(not segment.is_symlink() and not segment.is_junction(), "linked-segment")
            segments += 1
            sealed += int((segment / "receipt.json").exists())
            for path in (segment / "fixture-evidence-journal").glob("*.event.json"):
                event = read(path).get("event_type")
                started += int(event == "started")
                completed += int(event == "completed")
                faults += int(event == "fault")
    return dict(version="windows-execution-diagnostics-v1", timestamp=datetime.now(timezone.utc).isoformat(),
        planned=planned, started=started, completed=completed, faults=faults,
        unresolved_started=max(0, started-completed-faults), pending_files=pending,
        segments=segments, sealed_segments=sealed, disposition_present=(bundle / "disposition.json").exists(),
        acceptance_receipt_present=(root / "nonfinal-acceptance.json").exists(),
        counters_verified=False, final_analysis_eligible=False, automatic_resume_permitted=False,
        status="PROVISIONAL_READ_ONLY_DIAGNOSTICS")


def request_stop(root):
    root = nonfinal_root(root)
    control = control_root(root)
    owner = read(control / "owner.json")
    live = process_identity(owner["supervisor"]["pid"])
    require(live["creation_ticks"] == owner["supervisor"]["creation_ticks"]
            and owner["root"] == str(root), "stale-supervisor-refused")
    exclusive_json(control / "stop-request.json", dict(version="owned-supervisor-stop-v1", root=str(root)))
    return dict(stop_requested=True, termination_confirmed=False)


def projections(root):
    """Conservative costing SCENARIOS, not proven upper bounds or release caps."""
    summary = read(nonfinal_root(root) / "windows-summary.json")
    require(summary["policy"] == POLICY and summary["fixture_only"] is True
            and summary["acceptance"]["counts"]["attempts"] == 180, "accepted-180-resource-summary-required")
    # At cap 512, every-prefix inspections revisit 11,451,360 attempts.
    # With 180 at cap 60 the equivalent sum is 360: factor 31,809.34.
    # Use the actual fixture cap from the exact metadata, not that example.
    meta = read(Path(root) / "bundle/run.json")
    cap = meta["segment_attempts"]
    if summary.get("checkpoint_policy") == "incremental-candidate":
        # Both complete reconciliation transports are already in W. Remove
        # measured checkpoints before linear scaling, then cost them by actual
        # NEW-segment + whole-terminal coverage, not historical prefix length.
        covered = 180 + ((180-1)//cap)*cap
        checkpoint_seconds = summary["inclusive_phases"]["incremental_checkpoint"]["seconds"]
        checkpoint_seconds += sum(r["transport_wall_seconds"] for r in summary["retention_processes"])
        remaining = max(0., summary["wall_seconds"]-checkpoint_seconds)
        base_seconds = 600*remaining + 215520/covered*checkpoint_seconds
        return dict(version="windows-incremental-final-cost-scenario-v1", qualified_upper_bound=False,
            final_execution_authorized=False, final_limits_approved=False,
            workload=dict(attempts=108000, segments=211, core_evidence_files=648000,
                old_prefix_attempt_visits_per_observer=11451360, new_segment_plus_terminal_attempt_coverage_per_observer=215520,
                verification_passes=2, runtime_readings=144000, runtime_bch=72000),
            scenario=dict(unpadded_seconds=base_seconds, doubled_seconds=2*base_seconds,
                planning_hours=36, total_wall_stop_hours_proposed=48,
                logical_planning_range_bytes=[4*1024**3,6*1024**3],
                rounded_file_data_planning_range_bytes=[6*1024**3,8*1024**3],
                filesystem_metadata_allowance_bytes=2*1024**3, approximate_files=650000),
            assumptions=["Both complete replay transports retained in linear remaining work",
                "Coverage normalizes measured candidate checkpoint costs; inner validation rereads are included in that coefficient",
                "One live retention process; its startup is residual work, conservatively linearly scaled",
                "No hardware throughput guarantee; add enrollment/analysis/large-envelope/host uncertainty within 36h planning allowance",
                "Logical sizes, rounded file-data estimates, whole-volume growth and metadata allowances are separate quantities"])
    prefixes = sum(min(offset+cap, 180) for offset in range(0, 180, cap))
    prefix_factor = 11_451_360 / prefixes
    prefix_seconds = summary["inclusive_phases"].get("prefix_inspection", {}).get("seconds", 0.)
    prefix_seconds += sum(r["transport_wall_seconds"] for r in summary["retention_processes"])
    # Double count prefix work in the linear term deliberately; include both
    # complete replay processes already in observed complete-path wall time.
    seconds = 2 * (600 * summary["wall_seconds"] + prefix_factor * prefix_seconds)
    return dict(version="windows-full-study-cost-scenario-v1", qualified_upper_bound=False,
        final_execution_authorized=False, final_limits_approved=False,
        workload=dict(attempts=108000, runtime_readings=144000, runtime_bch=72000, majority_votes=36000,
            stored_retrievals=36000, segments=211, core_evidence_files=648000, verification_passes=2,
            prefix_attempt_visits=11451360),
        scenario=dict(seconds_excluding_unmeasured_overhead=seconds,
            logical_bytes=4 * 600 * summary["storage"]["logical_bytes"],
            rounded_file_data_planning_bytes=4 * 600 * summary["storage"].get("allocated_4k_estimate", summary["storage"].get("file_allocation_bytes", 0)),
            total_files=600 * summary["storage"]["files"],
            per_process_memory_upper_bound=None),
        assumptions=["2x wall headroom plus explicit quadratic prefix term; not a hardware/time guarantee",
            "4x storage headroom; observed whole fixture scaled, including its nonfinal progress files",
            "no memory extrapolation from one-device fixture to the O(N) full schedule",
            "add 120-device enrollment, bootstrap/finalization, filesystem metadata and backups separately",
            "do not adopt as final caps; source/runtime changes invalidate the measurements"])


class OwnedProcessTree:
    """Native Job Object for ONE live Popen, no PID-file termination.

    The child must wait at a launch gate before creating descendants or doing
    experimental work. Assign first, release gate second. Closing the supervisor
    handle kills its job; TerminateJobObject explicitly stops all assigned work.
    No account privileges or system configuration are changed.
    """
    def __init__(self, process, *, process_memory=None, job_memory=None):
        require(os.name == "nt", "native-windows-required")
        self.process, self.handle = process, None
        self.api = ctypes.WinDLL("kernel32", use_last_error=True)
        self.api.CreateJobObjectW.argtypes = [ctypes.c_void_p, wintypes.LPCWSTR]
        self.api.CreateJobObjectW.restype = wintypes.HANDLE
        self.api.SetInformationJobObject.argtypes = [wintypes.HANDLE, ctypes.c_int, ctypes.c_void_p, wintypes.DWORD]
        self.api.AssignProcessToJobObject.argtypes = [wintypes.HANDLE, wintypes.HANDLE]
        self.api.TerminateJobObject.argtypes = [wintypes.HANDLE, wintypes.UINT]
        self.api.CloseHandle.argtypes = [wintypes.HANDLE]
        class Basic(ctypes.Structure):
            _fields_ = [("per_process", ctypes.c_int64), ("per_job", ctypes.c_int64),
                ("flags", wintypes.DWORD), ("min_ws", ctypes.c_size_t), ("max_ws", ctypes.c_size_t),
                ("processes", wintypes.DWORD), ("affinity", ctypes.c_size_t),
                ("priority", wintypes.DWORD), ("scheduling", wintypes.DWORD)]
        class Extended(ctypes.Structure):
            _fields_ = [("basic", Basic), ("io", ctypes.c_uint64*6), ("process_memory", ctypes.c_size_t),
                ("job_memory", ctypes.c_size_t), ("peak_process", ctypes.c_size_t), ("peak_job", ctypes.c_size_t)]
        handle = self.api.CreateJobObjectW(None, None)
        require(bool(handle), "owned-job-create-failed")
        try:
            limits = Extended()
            limits.basic.flags = 0x2000  # JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE
            if process_memory is not None or job_memory is not None:
                require(type(process_memory) is int and type(job_memory) is int
                        and 0 < process_memory <= job_memory, "bounded-job-memory-required")
                limits.basic.flags |= 0x100 | 0x200
                limits.process_memory, limits.job_memory = process_memory, job_memory
            require(self.api.SetInformationJobObject(handle, 9, ctypes.byref(limits), ctypes.sizeof(limits)), "owned-job-policy-failed")
            # Popen owns this live process handle; never resolve an on-disk PID.
            require(self.api.AssignProcessToJobObject(handle, wintypes.HANDLE(int(process._handle))), "owned-job-assignment-failed")
        except BaseException:
            self.api.CloseHandle(handle)
            if process.poll() is None:
                process.kill()
                process.wait(timeout=15)
            raise
        self.handle = handle

    def terminate(self):
        require(self.handle is not None and self.api.TerminateJobObject(self.handle, 130), "owned-tree-stop-unconfirmed")
        self.process.wait(timeout=15)

    def close(self):
        if self.handle is not None:
            handle, self.handle = self.handle, None
            require(self.api.CloseHandle(handle), "owned-job-close-failed")

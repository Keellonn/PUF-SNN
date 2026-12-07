"""Read-only host inventory, never qualification, authorization or study execution.

Uses only the standard library and never imports puf_snn or numerical packages.
The report is created exclusively at an explicit researcher-selected destination.
Exit 3 means inventory retained but final execution remains blocked; 1 means an
inventory/output error; 2 means invalid command syntax. No exit authorizes work.
"""

import argparse
from datetime import datetime, timezone
from hashlib import sha256
import importlib.metadata
from importlib.machinery import PathFinder
import json
import os
from pathlib import Path
import platform
import re
import shutil
import stat
import subprocess
import sys


PACKAGES = ("numpy", "galois", "numba", "llvmlite", "jsonschema", "scikit-learn", "matplotlib")


def command(argv):
    try:
        result = subprocess.run(argv, capture_output=True, timeout=15, check=False)
        def decode(raw):
            return raw.decode("utf-16" if b"\0" in raw else "utf-8", errors="replace").strip()
        return dict(argv=argv, returncode=result.returncode,
                    stdout=decode(result.stdout), stderr=decode(result.stderr))
    except (OSError, subprocess.TimeoutExpired) as error:
        return dict(argv=argv, error=type(error).__name__)


def mount_at(path):
    if os.name == "nt":
        from shared_noise_windows_ops_v1 import volume
        return volume(path)
    if sys.platform != "linux":
        return dict(status="not-linux-mountinfo", filesystem=None)
    def unescape(value):
        return re.sub(r"\\([0-7]{3})", lambda m: chr(int(m[1], 8)), value)
    matches = []
    for line in Path("/proc/self/mountinfo").read_text().splitlines():
        left, right = line.split(" - ", 1)
        fields, backing = left.split(), right.split()
        location = Path(unescape(fields[4]))
        if path.is_relative_to(location):
            matches.append(dict(mount=str(location), filesystem=backing[0],
                                device=unescape(backing[1]), options=fields[5],
                                super_options=backing[2]))
    return max(matches, key=lambda item: len(item["mount"])) if matches else dict(filesystem=None)


def path_identity(path):
    info = path.stat()
    return dict(path=str(path), uid=getattr(info, "st_uid", None),
                gid=getattr(info, "st_gid", None), mode=stat.filemode(info.st_mode),
                writable_by_current_process=os.access(path, os.W_OK), mount=mount_at(path),
                access_caveat="Inventory only; no role separation or ACL allowed/denied tests performed.")


def memory():
    if sys.platform == "linux":
        values = {}
        for line in Path("/proc/meminfo").read_text().splitlines():
            name, value = line.split(":", 1)
            if name in ("MemTotal", "MemAvailable", "SwapTotal", "SwapFree"):
                values[name + "_bytes"] = int(value.split()[0]) * 1024
        return values
    if os.name == "nt":
        import ctypes
        class Status(ctypes.Structure):
            _fields_ = [("length", ctypes.c_uint32), ("load", ctypes.c_uint32)] + [
                (name, ctypes.c_uint64) for name in (
                    "total_physical", "available_physical", "total_pagefile",
                    "available_pagefile", "total_virtual", "available_virtual", "extended")]
        value = Status()
        value.length = ctypes.sizeof(value)
        if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(value)):
            return {name + "_bytes": getattr(value, name) for name in (
                "total_physical", "available_physical", "total_pagefile", "available_pagefile")}
    return dict(status="unavailable")


def inventory(source, evidence):
    packages = {}
    for name in PACKAGES:
        try:
            distribution = importlib.metadata.distribution(name)
            module = "sklearn" if name == "scikit-learn" else name
            spec = PathFinder.find_spec(module, sys.path)
            packages[name] = dict(version=distribution.version,
                distribution_root=str(distribution.locate_file("").resolve()),
                discoverable_origin=spec.origin if spec else None,
                origin_status="discovery only; package was not imported")
        except importlib.metadata.PackageNotFoundError:
            packages[name] = dict(status="missing")
    files = []
    for relative, pattern in (("src/python/puf_snn", "*.py"), ("tools", "*.py"),
                              ("configs", "*.json"), ("schemas", "*.json")):
        files.extend((source / relative).rglob(pattern))
    files.extend(source / name for name in ("pyproject.toml", "requirements.txt"))
    hashes = {p.relative_to(source).as_posix(): sha256(p.read_bytes()).hexdigest()
              for p in sorted(files) if p.is_file()}
    executable = Path(sys.executable).resolve()
    usage = shutil.disk_usage(evidence)
    blockers = ["windows-policy-review-pending-final-cli-disabled",
        "windows-file-sync-and-interruption-qualification-pending",
        "source-custody-verifier-and-independent-anchor-access-tests-pending",
        "complete-path-18-then-180-windows-host-qualification-pending",
        "full-scale-memory-checkpoint-reconciliation-analysis-and-resource-limits-pending",
        "review-freeze-and-single-use-researcher-authorization-pending"]
    if os.name != "nt":
        blockers.insert(0, "intended-native-windows-host-unavailable-in-this-interpreter")
    for name, path in (("source", source), ("evidence", evidence)):
        mount = mount_at(path)
        if mount["filesystem"] != "NTFS" or mount.get("drive_type") != 3:
            blockers.append(name + "-local-fixed-ntfs-not-established")
    if not (3, 12) <= sys.version_info[:2] < (3, 14):
        blockers.append("unsupported-python-version")
    if any(item.get("status") == "missing" for item in packages.values()):
        blockers.append("required-dependencies-missing")
    return dict(schema_version="shared-noise-execution-host-inventory-v1",
        timestamp_utc=datetime.now(timezone.utc).isoformat(),
        status="BLOCKED_NOT_QUALIFIED", final_execution_enabled=False,
        scientific_modules_imported=False, experimental_operations=0,
        command=[sys.executable, *sys.argv], os=dict(name=os.name, platform=sys.platform,
            description=platform.platform(), machine=platform.machine(), logical_cpus=os.cpu_count()),
        memory=memory(), evidence_disk=dict(zip(("total_bytes", "used_bytes", "free_bytes"), usage)),
        python=dict(executable=str(executable), version=sys.version, prefix=sys.prefix,
            base_prefix=sys.base_prefix, executable_sha256=sha256(executable.read_bytes()).hexdigest()),
        dependencies=packages, source=path_identity(source), evidence=path_identity(evidence),
        source_hashes=hashes, source_hash_scope="project Python/tools/configs/schemas and dependency declarations; not a frozen environment",
        git=command(["git", "-c", "safe.directory=" + source.as_posix(), "-C", str(source), "status", "--porcelain=v1"]),
        intended_execution_policy="windows-file-sync-v1-proposed-not-approved",
        not_exercised=["file/directory synchronization", "exclusive publication", "namespace monitoring",
            "process termination", "access-control separation", "experimental software", "power-loss testing"],
        blockers=blockers,
        historical_disclosure="Task 14 regenerated reserved scheduling/common-offset metadata; its exact partial draw count is unknown. This inventory does not erase that violation.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-root", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--evidence-root", type=Path, required=True, help="existing intended evidence directory")
    parser.add_argument("--report", type=Path, required=True, help="new JSON file; parent must already exist")
    args = parser.parse_args()
    source, evidence = args.source_root.resolve(strict=True), args.evidence_root.resolve(strict=True)
    if not source.is_dir() or not evidence.is_dir() or not (source / "pyproject.toml").is_file():
        parser.error("existing project and evidence directories required")
    report = inventory(source, evidence)
    if any(name == "puf_snn" or name.startswith("puf_snn.") for name in sys.modules):
        raise RuntimeError("experimental-import-boundary-reached")
    with args.report.open("x", encoding="utf-8") as output:
        json.dump(report, output, indent=2, allow_nan=False)
        output.write("\n")
    print(json.dumps(dict(status=report["status"], report=str(args.report.resolve()),
                          blockers=report["blockers"], final_execution_enabled=False)), flush=True)
    return 3


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (OSError, ValueError, RuntimeError) as error:
        print("host-inventory-failed:" + type(error).__name__, file=sys.stderr)
        raise SystemExit(1)

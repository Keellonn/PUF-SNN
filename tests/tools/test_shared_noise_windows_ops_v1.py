"""Explicit standard-library checks; zero scientific imports or stream draws.

The source-isolated publisher checks execute the exact AST of the existing
Durability/_publish implementation without importing the numerical package.
They qualify only these primitives under the interpreter running this file.
They do NOT qualify the researcher's venv or complete experimental pathway.
"""
import ast
from contextlib import redirect_stdout
from hashlib import sha256
import io
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
import shared_noise_windows_ops_v1 as ops
import run_shared_noise_windows_v1 as cli


def isolated_publisher():
    source = ROOT / "src/python/puf_snn/experiments/shared_noise_final_evidence_v1.py"
    tree = ast.parse(source.read_bytes())
    nodes = [n for n in tree.body if isinstance(n, (ast.ClassDef, ast.FunctionDef))
             and n.name in ("Durability", "_publish")]
    def check(ok, message):
        if not ok:
            raise ValueError(message)
    scope = dict(os=os, check=check, MODES=("directory-fsync", "fixture-process-only", ops.POLICY))
    exec(compile(ast.Module(body=nodes, type_ignores=[]), str(source), "exec"), scope)
    return scope["Durability"], scope["_publish"]


class OperationalTests(unittest.TestCase):
    @unittest.skipUnless(os.name == "nt", "native Windows supervision only")
    def test_supervisor_retains_host_floor_contract_and_stage(self):
        import inspect_shared_noise_execution_host_v1 as host
        import profile_desktop_final_readiness_v1 as profiler
        from run_shared_noise_incremental_candidate_v1 import sampled_usage
        # Real native ownership and polling, no fixture preparation or streams.
        # Test each floor independently; retain the actual refused observation.
        for physical, commit in ((2*1024**3-1, 1024**3), (2*1024**3, 1024**3-1)):
            with self.subTest(physical=physical, commit=commit), \
                 tempfile.TemporaryDirectory(dir=ROOT / "tmp", prefix="host-floor-diagnostic-") as directory:
                root = Path(directory) / "unused"
                args = cli.parser().parse_args(["supervise", "--root", str(root),
                                               "--checkpoint-policy", "incremental-candidate"])
                values = dict(available_physical_bytes=physical, available_pagefile_bytes=commit)
                command = [sys._base_executable, "-B", "-c", "import time; time.sleep(30)"]
                with patch.object(cli, "supervised_invocation", return_value=(command, dict(os.environ))), \
                     patch.object(host, "memory", return_value=values), redirect_stdout(io.StringIO()):
                    self.assertEqual(cli.supervise(args), 130)
                result = ops.read(ops.control_root(root) / "supervision.json")
                self.assertEqual(result["first_fault"], "ValueError")
                detail = result["first_fault_detail"]
                self.assertEqual(detail["stage"], "supervisor-resource-accounting")
                self.assertEqual(detail["failed_contract"], "qualification-host-memory-floor")
                self.assertEqual(detail["observation"]["host_memory"], values)
                self.assertTrue(result["owned_parent_terminated"])
                self.assertFalse(root.exists())
        # Equality is admitted; the ceiling is not weakened by the diagnostic.
        with tempfile.TemporaryDirectory(dir=ROOT / "tmp", prefix="host-floor-equality-") as directory, \
             patch.object(host, "memory", return_value=dict(available_physical_bytes=2*1024**3,
                                                            available_pagefile_bytes=1024**3)):
            self.assertEqual(sampled_usage(Path(directory))["files"], 0)
        self.assertIsNone(cli.fixed_contract(ValueError("protected-payload")))
        self.assertIsNone(cli.fixed_contract(RuntimeError("protected-payload")))
        self.assertEqual(cli.fixed_contract(RuntimeError("memory-limit")), "memory-limit")

    @unittest.skipUnless(os.name == "nt", "Windows launcher and Job Object only")
    def test_standalone_supervisor_venv_startup_boundary(self):
        # No scientific imports: replace only the work AFTER real child path,
        # PID, runtime and launch-gate validation. Popen and Job APIs are real.
        with tempfile.TemporaryDirectory(dir=ROOT / "tmp", prefix="windows-startup-") as directory:
            base = Path(directory)
            executable = Path(sys.executable)
            if sys.prefix == sys.base_prefix:
                # A launcher-only fixture reproduces the researcher's redirector
                # with this accessible stdlib runtime. No dependencies installed.
                venv = base / "launcher-only"
                (venv / "Scripts").mkdir(parents=True)
                executable = venv / "Scripts/python.exe"
                shutil.copyfile(ROOT / ".venv/Scripts/python.exe", executable)
                (venv / "pyvenv.cfg").write_text(
                    "home = " + str(Path(sys._base_executable).parent) +
                    "\ninclude-system-site-packages = false\n", encoding="utf-8")
            probe = base / "readiness.py"
            probe.write_text("import os,sys\n" + "sys.path.insert(0, " + repr(str(ROOT / "tools")) + ")\n" + """import run_shared_noise_windows_v1 as cli
def ready():
    assert not any(n == 'puf_snn' or n.startswith('puf_snn.') for n in sys.modules)
    cli.emit(dict(readiness='before-guard-import', pid=os.getpid(), runtime=cli.runtime_identity()))
    raise SystemExit(0)
cli.load_scientific = ready
raise SystemExit(cli.entrypoint())
""", encoding="utf-8")
            driver = """import sys
sys.path.insert(0, sys.argv[1])
import run_shared_noise_windows_v1 as cli
cli.__file__ = sys.argv[2]
args = cli.parser().parse_args(['supervise', '--root', sys.argv[3], '--segment-attempts', '9'])
raise SystemExit(cli.supervise(args))
"""
            root = base / "demo18"
            # Relative input, absolute supervised child/gate paths; no PYTHONPATH.
            result = subprocess.run([str(executable), "-B", "-c", driver, str(ROOT / "tools"), str(probe),
                str(root.relative_to(ROOT))], cwd=ROOT, capture_output=True, text=True, timeout=30,
                creationflags=subprocess.CREATE_NO_WINDOW)
            self.assertEqual(result.returncode, 0, result.stderr)
            control = ops.control_root(root)
            owner, gate = (ops.read(control / name) for name in ("owner.json", "launch.json"))
            ready = json.loads((control / "stdout.jsonl").read_text())
            self.assertEqual(ready["pid"], owner["child"]["pid"])
            self.assertEqual(ready["pid"], gate["child_pid"])
            self.assertEqual(ready["runtime"], gate["runtime"])
            self.assertEqual(Path(ready["runtime"]["executable"]), executable)
            self.assertEqual(Path(ready["runtime"]["prefix"]), executable.parent.parent)
            self.assertEqual(Path(owner["command"][0]), Path(ready["runtime"]["base_executable"]))
            self.assertEqual(ready["readiness"], "before-guard-import")
            self.assertEqual((control / "stderr.txt").read_text(), "")
            self.assertFalse(root.exists())

    def test_startup_refusal_diagnostic_is_fixed_and_secret_safe(self):
        with tempfile.TemporaryDirectory(dir=ROOT / "tmp", prefix="windows-startup-refusal-") as directory:
            root = Path(directory) / "demo18"
            control = ops.control_root(root)
            control.mkdir()
            # Wrong PID must still refuse, even with the correct runtime.
            ops.exclusive_json(control / "launch.json", dict(root=str(root), child_pid=-1,
                                                           runtime=cli.runtime_identity()))
            command = [sys.executable, "-B", str(ROOT / "tools/run_shared_noise_windows_v1.py"), "demo",
                       "--root", str(root), "--launch-gate", str(control / "launch.json")]
            result = subprocess.run(command, capture_output=True, text=True, timeout=20)
            self.assertEqual(result.returncode, 1)
            self.assertEqual(result.stdout, "")
            diagnostic = json.loads(result.stderr)
            self.assertEqual(diagnostic["stage"], "launch-gate-validation")
            self.assertEqual(diagnostic["error_code"], "startup-contract-refused")
            self.assertEqual(diagnostic["failed_contract"], "owned-launch-gate-conflict")
            self.assertFalse(diagnostic["execution_preparation_reached"])
            self.assertFalse(diagnostic["attempt_specific_work_may_have_begun"])
            self.assertFalse(root.exists())
            # Arbitrary exception payloads are never promoted to public codes.
            secret = "protected-payload-must-never-be-printed"
            with patch.object(cli, "main", side_effect=ValueError(secret)), \
                 patch("sys.stderr", new_callable=io.StringIO) as output:
                self.assertEqual(cli.entrypoint([]), 1)
            self.assertNotIn(secret, output.getvalue())
            self.assertIsNone(json.loads(output.getvalue())["failed_contract"])
            class FixedContractError(ValueError):
                pass
            for payload, expected in (("source-boundary-changed", "source-boundary-changed"), (secret, None)):
                with patch.object(cli, "main", side_effect=FixedContractError(payload)), \
                     patch("sys.stderr", new_callable=io.StringIO) as output:
                    self.assertEqual(cli.entrypoint([]), 1)
                self.assertEqual(json.loads(output.getvalue())["failed_contract"], expected)
                self.assertNotIn(secret, output.getvalue())

    def test_all_final_cli_roles_refuse_before_any_project_import(self):
        for role in cli.FINAL_ROLES:
            with redirect_stdout(io.StringIO()) as output:
                self.assertEqual(cli.main([role]), 3)
            result = json.loads(output.getvalue())
            self.assertFalse(result["final_execution_enabled"])
            self.assertFalse(result["statistical_handoff_enabled"])
        # Run this file directly for this stronger no-import assertion. The
        # guarded numerical runner legitimately already has project imports.
        if __name__ == "__main__":
            self.assertFalse(any(n == "puf_snn" or n.startswith("puf_snn.") for n in sys.modules))

    def test_incremental_worker_control_refusal_is_fixed_and_secret_safe(self):
        with tempfile.TemporaryDirectory(dir=ROOT / "tmp", prefix="incremental-control-refusal-") as directory:
            root = Path(directory) / "readiness"
            args = cli.parser().parse_args(["demo", "--root", str(root),
                                           "--checkpoint-policy", "incremental-candidate"])
            # Keep this operational test stdlib-only. The guarded standalone
            # test separately exercises the actual imports and startup command.
            with patch.object(cli, "load_engine"), \
                 patch.object(cli, "main", side_effect=lambda _: cli.scientific_role(args)), \
                 patch("sys.stderr", new_callable=io.StringIO) as output:
                self.assertEqual(cli.entrypoint([]), 1)
            diagnostic = json.loads(output.getvalue())
            self.assertEqual(diagnostic["stage"], "candidate-control-validation")
            self.assertEqual(diagnostic["error_code"], "startup-contract-refused")
            self.assertEqual(diagnostic["failed_contract"], "owned-candidate-control-required")
            self.assertFalse(root.exists())
            self.assertFalse(ops.control_root(root).exists())

    def test_nonfinal_root_refuses_history_and_aliases(self):
        for value in (ROOT / "results/new", ROOT / "tmp", ROOT / "tmp/../results/new",
                      ROOT / "tmp/trailing.", ROOT / "tmp/name:stream"):
            with self.subTest(value=value), self.assertRaises(ValueError):
                ops.nonfinal_root(value)

    def test_duplicate_keys_and_output_overwrite_refused(self):
        with tempfile.TemporaryDirectory(dir=ROOT / "tmp", prefix="windows-ops-") as directory:
            path = Path(directory) / "receipt.json"
            ops.exclusive_json(path, dict(a=1))
            with self.assertRaises(FileExistsError):
                ops.exclusive_json(path, dict(a=2))
            self.assertEqual(ops.read(path), dict(a=1))
            path.write_bytes(b'{"a":1,"a":2}')
            with self.assertRaises(ValueError):
                ops.read(path)

    def test_read_only_incomplete_status_does_not_create_or_repair(self):
        with tempfile.TemporaryDirectory(dir=ROOT / "tmp", prefix="windows-status-") as directory:
            root = Path(directory)
            (root / "unfinished.pending").write_bytes(b"partial")
            before = {str(p): sha256(p.read_bytes()).hexdigest() for p in root.rglob("*") if p.is_file()}
            result = ops.status(root)
            self.assertEqual(result["pending_files"], 1)
            self.assertFalse(result["final_analysis_eligible"])
            self.assertFalse(result["automatic_resume_permitted"])
            self.assertEqual(before, {str(p): sha256(p.read_bytes()).hexdigest() for p in root.rglob("*") if p.is_file()})

    def test_stale_stop_never_selects_pid_for_killing(self):
        with tempfile.TemporaryDirectory(dir=ROOT / "tmp", prefix="windows-stop-") as directory:
            root = Path(directory) / "run"
            control = ops.control_root(root)
            control.mkdir()
            ops.exclusive_json(control / "owner.json", dict(root=str(root), supervisor=dict(pid=123, creation_ticks=1)))
            with patch.object(ops, "process_identity", return_value=dict(pid=123, creation_ticks=2)), \
                 patch.object(subprocess, "run") as runner:
                with self.assertRaisesRegex(ValueError, "stale-supervisor"):
                    ops.request_stop(root)
                runner.assert_not_called()
            self.assertFalse((control / "stop-request.json").exists())

    @unittest.skipUnless(os.name == "nt", "Windows policy only")
    def test_exact_publication_binary_sync_and_no_replace(self):
        durability, publish = isolated_publisher()
        with tempfile.TemporaryDirectory(dir=ROOT / "tmp", prefix="windows-io-") as directory:
            root, calls = Path(directory), []
            barrier = durability(ops.POLICY)
            sync = barrier.sync_file
            def synced(fd):
                calls.append("file-sync")
                return sync(fd)
            barrier.sync_file = synced
            raw = b"\r\n\n\x00\x1a\xff"
            publish(root, "raw.bin", raw, barrier)
            self.assertEqual(calls, ["file-sync"])
            self.assertEqual((root / "raw.bin").read_bytes(), raw)
            self.assertEqual((root / "raw.bin").stat().st_nlink, 1)
            with self.assertRaises(FileExistsError):
                publish(root, "raw.bin", b"replacement", barrier)
            self.assertEqual((root / "raw.bin").read_bytes(), raw)
            self.assertTrue((root / "raw.bin.pending").exists())

    @unittest.skipUnless(os.name == "nt", "Windows policy only")
    def test_sync_failure_prevents_publication(self):
        durability, publish = isolated_publisher()
        with tempfile.TemporaryDirectory(dir=ROOT / "tmp", prefix="windows-sync-fail-") as directory:
            root = Path(directory)
            barrier = durability(ops.POLICY)
            with patch.object(barrier, "sync_file", side_effect=OSError("isolated-failure")):
                with self.assertRaises(OSError):
                    publish(root, "record.bin", b"data", barrier)
            self.assertFalse((root / "record.bin").exists())
            self.assertTrue((root / "record.bin.pending").exists())

    @unittest.skipUnless(os.name == "nt", "Windows process tree only")
    def test_owned_process_tree_termination(self):
        with tempfile.TemporaryDirectory(dir=ROOT / "tmp", prefix="windows-process-tree-") as directory:
            pid_file = Path(directory) / "child.json"
            script = """import json,pathlib,subprocess,sys,time
while not pathlib.Path(sys.argv[1]+'.gate').exists(): time.sleep(.025)
p=subprocess.Popen([sys.executable,'-B','-c','import time; time.sleep(45)'])
pathlib.Path(sys.argv[1]).write_text(json.dumps({'pid':p.pid}))
time.sleep(45)
"""
            parent = subprocess.Popen([sys.executable, "-B", "-c", script, str(pid_file)],
                creationflags=subprocess.CREATE_NO_WINDOW)
            tree = ops.OwnedProcessTree(parent)
            try:
                ops.exclusive_json(str(pid_file) + ".gate", dict(released=True))
                for _ in range(100):
                    if pid_file.exists() and pid_file.stat().st_size:
                        break
                    time.sleep(.05)
                child_pid = ops.read(pid_file)["pid"]
                child_identity = ops.process_identity(child_pid)
                tree.terminate()
                self.assertIsNotNone(parent.poll())
                for _ in range(100):
                    try:
                        current = ops.process_identity(child_pid)
                    except ValueError:
                        break
                    if current["creation_ticks"] != child_identity["creation_ticks"]:
                        break
                    time.sleep(.05)
                else:
                    self.fail("owned child termination not confirmed")
            finally:
                tree.close()

    @unittest.skipUnless(os.name == "nt", "Windows policy only")
    def test_process_death_preserves_uncertain_publication(self):
        # This child executes only the two source-isolated publication primitives.
        for boundary in ("synced-pending", "linked-before-cleanup"):
            # Retain interruption residue and its exact path, even if a later
            # assertion fails. This is artificial data, never a study attempt.
            directory = tempfile.mkdtemp(dir=ROOT / "tmp", prefix="windows-publication-interruption-")
            with self.subTest(boundary=boundary):
                script = """import importlib.util,os,sys
from pathlib import Path
s=importlib.util.spec_from_file_location('isolated_checks',sys.argv[1]); m=importlib.util.module_from_spec(s); s.loader.exec_module(m)
D,publish=m.isolated_publisher(); io=D(m.ops.POLICY)
if sys.argv[3]=='synced-pending': io.publish=lambda *_: os._exit(17)
else: io.sync_directory=lambda *_: os._exit(17)
publish(Path(sys.argv[2]),'record.bin',b'nonfinal-artificial',io)
"""
                result = subprocess.run([sys.executable, "-B", "-c", script, str(Path(__file__).resolve()), directory, boundary],
                    capture_output=True, timeout=30)
                self.assertEqual(result.returncode, 17, result.stderr.decode(errors="replace"))
                root = Path(directory)
                self.assertTrue((root / "record.bin.pending").exists())
                self.assertEqual((root / "record.bin").exists(), boundary == "linked-before-cleanup")
                print("retained-publication-probe=" + str(root), file=sys.stderr)


if __name__ == "__main__":
    unittest.main(verbosity=2, failfast=True)

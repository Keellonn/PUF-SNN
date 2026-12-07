"""Receipt rejection boundaries; complete pathway is qualified by terminal demos."""
from pathlib import Path
import json
import os
import subprocess
import sys
from types import SimpleNamespace
import tempfile
import unittest
from unittest.mock import patch

from puf_snn.experiments import shared_noise_windows_execution_v1 as windows
from puf_snn.experiments import shared_noise_final_production_v1 as production
from puf_snn.experiments import shared_noise_final_persistence_v1 as custody
from puf_snn.experiments import shared_noise_final_plan_v1 as plan


class ReceiptTests(unittest.TestCase):
    @unittest.skipUnless(sys.platform == "win32", "native Windows role only")
    def test_live_retention_imports_are_closed_before_source_boundary(self):
        import shared_noise_windows_ops_v1 as ops
        with tempfile.TemporaryDirectory(dir=ops.ROOT / "tmp", prefix="retention-import-boundary-") as directory:
            snapshot = Path(directory) / "snapshot.json"
            snapshot.write_bytes(plan.canonical(production.current_snapshot()))
            # A fresh interpreter is essential: the guarded suite already imports
            # the candidate. Exercise real role dispatch and a real SourceBoundary
            # without preparing a fixture or opening historical evidence.
            probe = """import sys
sys.path.insert(0, sys.argv[1])
from run_shared_noise_guarded_regressions_v1 import nonreserved_guard
with nonreserved_guard():
    import run_shared_noise_windows_v1 as cli
    def boundary_only(args):
        boundary = cli.custody.SourceBoundary(cli.ops.ROOT, cli.prod.read(sys.argv[2]), fixture_only=True)
        from puf_snn.experiments.shared_noise_checkpoint_candidate_v1 import LiveRetention
        boundary.full()
        print('live-retention-source-boundary-stable')
        raise SystemExit(0)
    cli.open_roles = boundary_only
    args = cli.parser().parse_args(['retain-live', '--root', sys.argv[3],
                                  '--checkpoint-policy', 'incremental-candidate'])
    cli._scientific_role(args)
"""
            result = subprocess.run([sys.executable, "-B", "-c", probe, str(ops.ROOT / "tools"),
                str(snapshot), str(Path(directory) / "unused")], cwd=ops.ROOT,
                capture_output=True, text=True, timeout=20, creationflags=subprocess.CREATE_NO_WINDOW)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(result.stdout.strip(), "live-retention-source-boundary-stable")
            self.assertEqual(result.stderr, "")

    @unittest.skipUnless(sys.platform == "win32", "native Windows startup only")
    def test_incremental_standalone_supervisor_reaches_preparation_without_sampling(self):
        import run_shared_noise_windows_v1 as cli
        import shared_noise_windows_ops_v1 as ops
        with tempfile.TemporaryDirectory(dir=ops.ROOT / "tmp", prefix="incremental-guarded-startup-") as directory:
            base = Path(directory)
            root = base / "readiness"
            probe = base / "child.py"
            probe.write_text("import run_shared_noise_windows_v1 as cli\nraise SystemExit(cli.entrypoint())\n",
                             encoding="utf-8")
            # Test-only startup hook: the parent runs the actual incremental
            # script/argv. Its real supervised child runs entrypoint with only
            # prepare_nonfinal replaced AFTER guard/engine initialization. No
            # production flag or execution bypass is added.
            (base / "sitecustomize.py").write_text(
                "import os,sys\nimport run_shared_noise_windows_v1 as cli\ncli.__file__ = " + repr(str(probe)) + "\n" + """
original_load_engine = cli.load_engine
def load_engine():
    original_load_engine()
    def ready(*args, **kwargs):
        assert cli.parser().parse_args().checkpoint_policy == 'incremental-candidate'
        assert cli.prod.plan.compile_plan.side_effect is not None
        snapshot = cli.prod.current_snapshot()
        assert snapshot['environment']['interpreter'] == str(cli.Path(sys.executable).resolve())
        cli.emit(dict(readiness='incremental-execution-preparation-without-sampling',
                      source_files=len(snapshot['files']), runtime=cli.runtime_identity(), pid=os.getpid()))
        raise SystemExit(0)
    cli.prod.prepare_nonfinal = ready
cli.load_engine = load_engine
""", encoding="utf-8")
            environment = dict(os.environ, PYTHONPATH=os.pathsep.join((str(base), str(ops.ROOT / "tools"))))
            result = subprocess.run([sys.executable, "-B", str(ops.ROOT / "tools/run_shared_noise_incremental_candidate_v1.py"),
                "supervise", "--root", str(root.relative_to(ops.ROOT)), "--segment-attempts", "9"],
                cwd=ops.ROOT, env=environment, capture_output=True, text=True, timeout=30,
                creationflags=subprocess.CREATE_NO_WINDOW)
            self.assertEqual(result.returncode, 0, result.stderr + result.stdout)
            control = ops.control_root(root)
            ready = json.loads((control / "stdout.jsonl").read_text())
            gate = ops.read(control / "launch.json")
            owner = ops.read(control / "owner.json")
            report = ops.read(control / "supervision.json")
            self.assertEqual(ready["readiness"], "incremental-execution-preparation-without-sampling")
            self.assertGreater(ready["source_files"], 0)
            self.assertEqual(ready["runtime"], cli.runtime_identity())
            self.assertEqual(ready["runtime"], gate["runtime"])
            self.assertEqual(ready["pid"], gate["child_pid"])
            self.assertEqual(ready["pid"], owner["child"]["pid"])
            self.assertEqual(report["returncode"], 0)
            self.assertIsNone(report["first_fault"])
            self.assertTrue(report["owned_parent_terminated"])
            self.assertTrue((control / "writer.usage.json").is_file())
            self.assertFalse((control / "supervise.usage.json").exists())
            self.assertEqual((control / "stderr.txt").read_text(), "")
            self.assertFalse((root / "bundle").exists())
            self.assertFalse((root / "protected").exists())
            self.assertFalse((root / "windows-summary.json").exists())
            self.assertFalse((root / "nonfinal-acceptance.json").exists())

    @unittest.skipUnless(sys.platform == "win32", "native Windows startup only")
    def test_standalone_startup_reaches_preparation_without_sampling(self):
        import run_shared_noise_windows_v1 as cli
        import shared_noise_windows_ops_v1 as ops
        with tempfile.TemporaryDirectory(dir=ops.ROOT / "tmp", prefix="windows-guarded-startup-") as directory:
            root = Path(directory) / "demo18"
            probe = Path(directory) / "readiness.py"
            probe.write_text("import sys\nsys.path.insert(0, " + repr(str(ops.ROOT / "tools")) + ")\n" + """import run_shared_noise_windows_v1 as cli
original_load_engine = cli.load_engine
def load_engine():
    original_load_engine()
    def ready(*args, **kwargs):
        snapshot = cli.prod.current_snapshot()
        assert snapshot['environment']['interpreter'] == str(cli.Path(sys.executable).resolve())
        cli.emit(dict(readiness='execution-preparation-without-sampling',
                      source_files=len(snapshot['files']), runtime=cli.runtime_identity()))
        raise SystemExit(0)
    cli.prod.prepare_nonfinal = ready
cli.load_engine = load_engine
raise SystemExit(cli.entrypoint())
""", encoding="utf-8")
            # Only the scientific provisioning callback is replaced, AFTER real
            # standalone command, gate, guard, imports, policy/path validation,
            # output provisioning and source/runtime observation. No schedule,
            # manufacturing, enrollment, measurement or bootstrap is invoked.
            args = cli.parser().parse_args(["supervise", "--root", str(root), "--segment-attempts", "9"])
            with patch.object(cli, "__file__", str(probe)):
                self.assertEqual(cli.supervise(args), 0)
            control = ops.control_root(root)
            ready = json.loads((control / "stdout.jsonl").read_text())
            self.assertEqual(ready["readiness"], "execution-preparation-without-sampling")
            self.assertGreater(ready["source_files"], 0)
            self.assertEqual(ready["runtime"], cli.runtime_identity())
            self.assertEqual((control / "stderr.txt").read_text(), "")
            self.assertFalse((root / "bundle").exists())
            self.assertFalse((root / "protected").exists())

    def body(self):
        return dict(version=windows.VERSION, policy=windows.POLICY, fixture_only=True,
                    final_analysis_eligible=False, population=[], population_sha256=plan.object_digest([]))

    def test_modified_and_wrong_key_receipts_refused(self):
        with tempfile.TemporaryDirectory(prefix="fixture-receipt-") as directory:
            path, key = Path(directory) / "pass.json", b"v"*32
            body = self.body()
            envelope = dict(body=body, content_sha256=plan.object_digest(body), mac=windows._mac(key, body))
            path.write_bytes(plan.canonical(envelope))
            with self.assertRaisesRegex(custody.PersistenceError, "receipt-integrity"):
                windows.load_pass(path, b"x"*32)
            envelope["body"]["population_sha256"] = "0"*64
            path.write_bytes(plan.canonical(envelope))
            with self.assertRaisesRegex(custody.PersistenceError, "receipt-integrity"):
                windows.load_pass(path, key)

    def test_pending_receipt_never_accepted(self):
        with tempfile.TemporaryDirectory(prefix="fixture-receipt-pending-") as directory:
            path = Path(directory) / "pass.json"
            path.with_name(path.name + ".pending").write_bytes(b"uncertain")
            with self.assertRaisesRegex(custody.PersistenceError, "interrupted-receipt"):
                windows.load_pass(path, b"v"*32)

    def test_same_process_and_disagreeing_populations_refused(self):
        first = dict(pass_id="pass-1", verifier_pid=1, process_instance="a", observation={}, population=[])
        second = dict(first, pass_id="pass-2", process_instance="b")
        bundle = SimpleNamespace(io=SimpleNamespace(mode=windows.POLICY), custodian=SimpleNamespace(writer=False))
        with patch.object(windows, "load_pass", side_effect=[first, second]):
            with self.assertRaisesRegex(custody.PersistenceError, "two-separate"):
                windows.accept_receipts(bundle, "a", "b", None, b"v"*32)
        second = dict(second, verifier_pid=2, population=[dict(policy_attempt_id="different")])
        with patch.object(windows, "load_pass", side_effect=[first, second]):
            with self.assertRaisesRegex(custody.PersistenceError, "population-conflict"):
                windows.accept_receipts(bundle, "a", "b", None, b"v"*32)

    def test_fixture_policy_cannot_issue_windows_receipt(self):
        bundle = SimpleNamespace(io=SimpleNamespace(mode="fixture-process-only"), custodian=SimpleNamespace(writer=False))
        with self.assertRaisesRegex(custody.PersistenceError, "windows-read-only"):
            windows.issue_pass(bundle, pass_id="pass-1", retention=None, verification_key=b"v"*32, output="unused")

    def test_final_paths_remain_unconditional_refusals(self):
        for call in (production.reserved_execution, production.reserved_analysis_handoff):
            with self.assertRaisesRegex(custody.PersistenceError, "disabled"):
                call()


if __name__ == "__main__":
    unittest.main(verbosity=2, failfast=True)

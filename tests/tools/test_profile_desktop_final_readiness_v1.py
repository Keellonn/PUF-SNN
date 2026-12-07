"""Focused development-profiler guard and instrumentation checks; no PUF work."""
import importlib.util
from pathlib import Path
from types import SimpleNamespace
import tempfile
import unittest
from unittest.mock import patch

SPEC = importlib.util.spec_from_file_location('desktop_profiler',
    Path(__file__).resolve().parents[2]/'tools/profile_desktop_final_readiness_v1.py')
p = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(p)


class ProfileTests(unittest.TestCase):
    def test_every_resource_ceiling_fails_closed(self):
        usage = dict(logical_bytes=0, files=0)
        free = p.LIMITS['minimum_free_bytes']
        p.enforce(0, {'working_set':0}, usage, free)
        cases = ((p.LIMITS['worker_seconds']+1, {}, usage, free),
            (0, {'working_set':p.LIMITS['process_bytes']+1}, usage, free),
            (0, {}, dict(logical_bytes=p.LIMITS['tree_bytes']+1, files=0), free),
            (0, {}, dict(logical_bytes=0, files=p.LIMITS['tree_files']+1), free),
            (0, {}, usage, free-1))
        for args in cases:
            with self.subTest(args=args), self.assertRaises(RuntimeError):
                p.enforce(*args)
        with self.assertRaises(RuntimeError):
            p.enforce(p.LIMITS['session_seconds']+1, {}, usage, free, worker=False)

    def test_instrumentation_preserves_results_and_failures(self):
        obj = SimpleNamespace(read=lambda: b'123')
        meter = p.Meter()
        with meter.wrap(obj, 'read', byte_result=True):
            self.assertEqual(obj.read(), b'123')
        self.assertEqual(meter.snapshot()['read']['calls'], 1)
        self.assertEqual(meter.snapshot()['read']['bytes'], 3)
        def failure():
            raise ValueError('test')
        obj.read = failure
        with meter.wrap(obj, 'read'), self.assertRaises(ValueError):
            obj.read()
        self.assertEqual(meter.snapshot()['read']['calls'], 2)

    def test_storage_counts_include_allocation_rounding(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root/'a').write_bytes(b'a')
            (root/'b').write_bytes(b'b'*4097)
            self.assertEqual(p.inventory(root), dict(files=2, logical_bytes=4098,
                                                    allocated_4k_estimate=12288))

    def test_artificial_sizes_and_identities_have_no_seed_generation(self):
        class Attempt:
            def __init__(self, *args):
                self.args = args
        ev = SimpleNamespace(PlannedFixture=Attempt)
        plan = SimpleNamespace(POLICIES=('s','m','t'))
        for n in (18,90,180):
            rows = p.artificial_attempts(n, ev, plan)
            self.assertEqual(len(rows), n)
            self.assertEqual(len({r.args[0] for r in rows}), n)
            self.assertEqual([r.args[1] for r in rows], list(range(n)))
            self.assertTrue(all(r.args[4].startswith('fixture-') for r in rows))
        with self.assertRaises(RuntimeError):
            p.artificial_attempts(900, ev, plan)

    def test_live_inventory_tolerates_removed_pending_file(self):
        vanished = SimpleNamespace(is_file=lambda: True,
            stat=lambda: (_ for _ in ()).throw(FileNotFoundError()))
        with patch.object(Path, 'rglob', return_value=iter([vanished])):
            self.assertEqual(p.inventory(Path('.'))['files'], 0)


if __name__ == '__main__':
    unittest.main()

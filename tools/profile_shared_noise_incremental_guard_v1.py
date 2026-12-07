"""Bounded development comparison of unchanged Task 9 and opt-in guard.

Exactly six artificial workloads: original/incremental at 18/90/180. One worker,
300-s / 4-GiB / 1-GiB-tree / 10,000-file ceilings; 2-GiB free-space floor.
No scientific fixture, seed generation, final plan, PUF/BCH or authentication.
Imports existing development-profiler helpers without changing that file.
On any error stop and preserve the new temporary tree, with no automatic retry.
"""
from contextlib import ExitStack
from dataclasses import asdict
from hashlib import sha256
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time

import profile_desktop_final_readiness_v1 as base

ROOT = Path(__file__).resolve().parents[1]


def delta(after, before):
    return {k: {field: row[field] - before.get(k, {}).get(field, 0) for field in row}
            for k, row in after.items()}


def worker(root):
    mods = base.modules()
    task10, old, ev, recon, plan, analysis = mods
    from puf_snn.experiments import shared_noise_final_incremental_guard_v1 as inc
    h = lambda text: sha256(text.encode('ascii')).hexdigest()
    context = ev.JournalContext('fixture-profile', 'fixture-profile-v1', 'fixture-source-v1',
        h('source'), h('config'), h('plan'), 'fixture-profile-run')
    cases, fingerprints = [], {}
    for n in (18, 90, 180):
        for mode in ('original', 'incremental'):
            case = root/f'{mode}-{n}'
            case.mkdir()
            meter = base.Meter()
            with ExitStack() as stack:
                base.instrumentation(stack, meter, *mods, artificial=True)
                stack.enter_context(meter.wrap(inc.IncrementalGuard, 'validate_next', 'incremental_prevalidation'))
                planned = base.artificial_attempts(n, ev, plan)
                before_memory = base.memory()
                setup_start = time.perf_counter()
                journal = ev.FixtureJournal.create(case, case/'fixture-evidence-journal', context,
                    planned, durability='fixture-process-only')
                guard_start = time.perf_counter()
                guard = inc.IncrementalGuard(journal, context, planned) if mode == 'incremental' else None
                guard_setup = time.perf_counter()-guard_start
                setup = time.perf_counter()-setup_start
                initial = meter.snapshot()
                run_start = time.perf_counter()
                for attempt in planned:
                    if guard is None:
                        old.execute_fixture(journal, context, attempt, lambda: old.ArtificialResult(7))
                    else:
                        inc.execute_fixture(guard, context, attempt, lambda: old.ArtificialResult(7))
                run = time.perf_counter()-run_start
                execution = delta(meter.snapshot(), initial)
                end_memory = base.memory()
                finish_start = time.perf_counter()
                if guard is None:
                    journal.close()
                else:
                    guard.finish()
                finish = time.perf_counter()-finish_start
                times, found = [], None
                for _ in range(3):
                    inspect_start = time.perf_counter()
                    found = ev.inspect_journal(case, journal.directory)
                    times.append(time.perf_counter()-inspect_start)
                    base.require(not found.requires_stop and not found.planned_unstarted
                                 and len(found.events) == 2*n, 'incomplete-fixture-journal')
                if mode == 'original':
                    fingerprints[n] = found.file_hashes
                else:
                    base.require(found.file_hashes == fingerprints[n], 'original-incremental-byte-conflict')
                    base.require(execution['file_read']['calls'] == 8*n-2, 'nonlinear-incremental-reads')
                    base.require(execution['inspection']['calls'] == 0, 'incremental-history-rescan')
                cases.append(dict(mode=mode, attempts=n, scientific_operations=0,
                    setup_seconds=setup, guard_setup_seconds=guard_setup, run_seconds=run,
                    finish_seconds=finish, inspection_seconds=times,
                    setup_metrics=initial, execution_metrics=execution, all_metrics=meter.snapshot(),
                    memory_before=before_memory, memory_after_execution=end_memory, memory_after=base.memory(),
                    storage=base.inventory(case), journal_id=journal.header['journal_id'],
                    byte_identical_to_reference=(mode == 'incremental')))
            print(json.dumps(dict(progress='case-complete', mode=mode, attempts=n)), flush=True)
    return dict(cases=cases)


def main():
    base.require(os.name == 'nt', 'desktop-native-memory-monitor-required')
    if len(sys.argv) == 3 and sys.argv[1] == '--worker':
        root = Path(sys.argv[2]).resolve()
        base.require(root.is_dir() and root.is_relative_to((ROOT/'tmp').resolve()), 'worker-root')
        pending = root/'worker-pid.pending'
        pending.write_text(json.dumps(os.getpid()))
        pending.rename(root/'worker-pid.json')
        print(json.dumps(worker(root), allow_nan=False), flush=True)
        (root/'worker-done.json').write_text('{}')
        return
    base.require(sys.argv[1:] == ['--run'], 'explicit---run-required')
    root = Path(tempfile.mkdtemp(prefix='incremental-guard-profile-', dir=ROOT/'tmp'))
    print(f'Engineering comparison root: {root}', flush=True)
    cmd = [sys.executable, '-B', str(Path(__file__).resolve()), '--worker', str(root)]
    start, peaks = time.perf_counter(), {}
    with (root/'stdout.jsonl').open('x', encoding='utf-8') as out, (root/'stderr.txt').open('x', encoding='utf-8') as err:
        proc = subprocess.Popen(cmd, cwd=ROOT, stdout=out, stderr=err)
        try:
            while proc.poll() is None:
                pidfile = root/'worker-pid.json'
                pid = json.loads(pidfile.read_text()) if pidfile.exists() else proc.pid
                base.require(type(pid) is int and pid > 0, 'invalid-worker-pid')
                try:
                    mem = base.memory(pid)
                except RuntimeError:
                    if (root/'worker-done.json').exists() or proc.poll() is not None:
                        break
                    raise
                for key, value in mem.items():
                    peaks[key] = max(peaks.get(key, 0), value)
                base.enforce(time.perf_counter()-start, mem, base.inventory(root), shutil.disk_usage(root).free)
                time.sleep(.25)
        except BaseException:
            subprocess.run(['taskkill', '/PID', str(proc.pid), '/T', '/F'],
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=False)
            if proc.poll() is None:
                proc.kill()
            proc.wait()
            raise
    proc.wait()
    base.require(proc.returncode == 0, f'worker-failed-preserved-{root.name}')
    rows = [json.loads(line) for line in (root/'stdout.jsonl').read_text().splitlines()]
    paths = ('tools/profile_shared_noise_incremental_guard_v1.py',
        'src/python/puf_snn/experiments/shared_noise_final_incremental_guard_v1.py',
        'tools/profile_desktop_final_readiness_v1.py')
    report = dict(version='incremental-guard-profile-v1', command=cmd,
        timestamp_utc=time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()), limits=base.LIMITS,
        executable=sys.executable, python=sys.version, elapsed_seconds=time.perf_counter()-start,
        peak_memory=peaks, storage=base.inventory(root),
        source_sha256={p:sha256((ROOT/p).read_bytes()).hexdigest() for p in paths}, **rows[-1])
    output = root/'engineering-comparison.json'
    output.write_text(json.dumps(report, indent=2, allow_nan=False), encoding='utf-8')
    for n in (18, 90, 180):
        for mode in ('original', 'incremental'):
            child = (root/f'{mode}-{n}').resolve()
            base.require(child.parent == root.resolve() and root.resolve().parent == (ROOT/'tmp').resolve(), 'cleanup-scope')
            shutil.rmtree(child)
    print(f'Completed six artificial workloads: {output}', flush=True)


if __name__ == '__main__':
    main()

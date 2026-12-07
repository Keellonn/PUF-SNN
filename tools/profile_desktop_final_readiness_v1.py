"""Development-only, bounded Task 10 and artificial Task 9 profiling.

Never a final runner. Four FIXED 18-attempt fixtures, two per fresh process;
one artificial journal each at 18/90/180 attempts. No study configuration loads,
final planning, reserved streams, bootstrap or protocol operations. Instrumented
functions still execute their original implementation. Timings are inclusive.
All payloads stay in a NEW repository tmp/ directory; only aggregate JSON remains.
On failure the entire temporary tree is retained. No retries or cap increases.
"""
from collections import defaultdict
from contextlib import ExitStack
import ctypes
from ctypes import wintypes
from dataclasses import asdict
import functools
from hashlib import sha256
import importlib.metadata
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import tempfile
import time
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
LIMITS = dict(worker_seconds=300, session_seconds=900, process_bytes=4*1024**3,
              tree_bytes=1024**3, tree_files=10000, minimum_free_bytes=2*1024**3)


def require(ok, code):
    if not ok:
        raise RuntimeError(code)


def memory(pid=None):
    """Native Windows working set, peak working set and private commit, bytes."""
    class Counters(ctypes.Structure):
        _fields_ = [('cb', wintypes.DWORD), ('faults', wintypes.DWORD)] + [
            (n, ctypes.c_size_t) for n in ('peak_ws', 'ws', 'peak_pool_paged',
            'pool_paged', 'peak_pool_nonpaged', 'pool_nonpaged', 'pagefile',
            'peak_pagefile', 'private')]
    kernel = ctypes.WinDLL('kernel32', use_last_error=True)
    kernel.OpenProcess.restype = wintypes.HANDLE
    kernel.GetCurrentProcess.restype = wintypes.HANDLE
    kernel.CloseHandle.argtypes = [wintypes.HANDLE]
    handle = kernel.OpenProcess(0x410, False, pid) if pid else kernel.GetCurrentProcess()
    require(bool(handle), 'process-memory-handle-unavailable')
    try:
        counters = Counters()
        counters.cb = ctypes.sizeof(counters)
        api = ctypes.WinDLL('psapi', use_last_error=True).GetProcessMemoryInfo
        api.argtypes = [wintypes.HANDLE, ctypes.POINTER(Counters), wintypes.DWORD]
        require(api(handle, ctypes.byref(counters), counters.cb), 'process-memory-unavailable')
        return dict(working_set=counters.ws, peak_working_set=counters.peak_ws,
                    private_commit=counters.private, peak_pagefile=counters.peak_pagefile)
    finally:
        if pid:
            kernel.CloseHandle(handle)


def inventory(root):
    # Live watchdog snapshots may race normal pending/lease removal. Completed
    # case snapshots run after close and are stable. Never suppress I/O failures.
    sizes = []
    for path in root.rglob('*'):
        try:
            if path.is_file():
                sizes.append(path.stat().st_size)
        except FileNotFoundError:
            continue
    return dict(files=len(sizes), logical_bytes=sum(sizes),
                allocated_4k_estimate=sum((size+4095)//4096*4096 for size in sizes))


def enforce(elapsed, mem, usage, free, *, worker=True):
    require(elapsed <= LIMITS['worker_seconds' if worker else 'session_seconds'], 'wall-limit')
    require(max(mem.values(), default=0) <= LIMITS['process_bytes'], 'memory-limit')
    require(usage['logical_bytes'] <= LIMITS['tree_bytes'], 'disk-limit')
    require(usage['files'] <= LIMITS['tree_files'], 'file-limit')
    require(free >= LIMITS['minimum_free_bytes'], 'free-space-floor')


class Meter:
    def __init__(self):
        self.values = defaultdict(lambda: dict(calls=0, seconds=0., bytes=0))

    def wrap(self, obj, name, label=None, *, byte_result=False):
        original = getattr(obj, name)
        @functools.wraps(original)
        def measured(*args, **kwargs):
            key = label(*args, **kwargs) if callable(label) else label or name
            row = self.values[key]
            started = time.perf_counter()
            try:
                value = original(*args, **kwargs)
                if byte_result:
                    row['bytes'] += len(value)
                return value
            finally:
                row['calls'] += 1
                row['seconds'] += time.perf_counter()-started
        return patch.object(obj, name, measured)

    def snapshot(self):
        return {k: dict(v) for k, v in self.values.items()}


def modules():
    sys.path.insert(0, str(ROOT/'src/python'))
    from puf_snn.experiments import shared_noise_final_nonfinal_integration_v1 as task10
    from puf_snn.experiments import shared_noise_final_controller_v1 as task9
    from puf_snn.experiments import shared_noise_final_evidence_v1 as ev
    from puf_snn.experiments import shared_noise_final_reconciliation_v1 as recon
    from puf_snn.experiments import shared_noise_final_plan_v1 as plan
    from puf_snn.experiments import shared_noise_final_analysis_v1 as analysis
    return task10, task9, ev, recon, plan, analysis


def instrumentation(stack, meter, task10, task9, ev, recon, plan, analysis, *, artificial=False):
    def forbidden(*a, **kw):
        raise RuntimeError('forbidden-final-or-scientific-boundary')
    for obj, name in ((plan, 'compile_plan'), (plan, 'study_seed'), (plan.StudyConfig, 'load'),
                      (plan, '_identity'), (plan, '_enrollment'), (analysis, 'analyze_final'),
                      (analysis, 'bootstrap')):
        stack.enter_context(patch.object(obj, name, forbidden))
    if artificial:
        for obj, name in ((plan.noise, 'derive_seed'), (plan.noise, 'measure_indexed'),
                          (plan.noise, 'generate_shared_disturbance'), (task10, 'FixtureCustodian'),
                          (recon, 'reconstruct'), (task10, 'reconstruct')):
            stack.enter_context(patch.object(obj, name, forbidden))
    else:
        derive = plan.noise.derive_seed
        def fixture_only(identity, *args, **kw):
            require((identity.master_seed, identity.population_id, identity.device_id) ==
                    (task10.MASTER, task10.POPULATION, task10.DEVICE), 'foreign-seed-identity')
            require(identity.noise_domain_id.startswith(task10.VERSION+':'), 'foreign-seed-domain')
            return derive(identity, *args, **kw)
        stack.enter_context(patch.object(plan.noise, 'derive_seed', fixture_only))
        from puf_snn.reconstruction import BCHCodec
        for obj, name, label in ((plan.noise, 'measure_indexed', 'indexed_read'),
                (task10.acquisition, 'acquire_response', 'acquisition'),
                (task10, 'reconstruct', 'execution_reconstruct'),
                (recon, 'reconstruct', 'replay_reconstruct'),
                (BCHCodec, 'decode', 'bch_decode'), (task10, '_enrollment', 'enrollment'),
                (task10, '_device', 'manufacturing'),
                (task10.FixtureReplayProvider, 'inputs_for', 'replay_inputs')):
            stack.enter_context(meter.wrap(obj, name, label))
    for obj, name, label in ((task9, '_active_fixture', 'prevalidation'),
            (ev, 'inspect_journal', 'inspection'), (ev.FixtureJournal, 'append', 'append'),
            (ev.Durability, 'sync_file', 'file_fsync'),
            (ev.Durability, 'publish', 'hardlink'),
            (ev, '_publish', lambda directory, *a, **kw:
                'record_publication' if 'records' in directory.name else 'journal_publication')):
        stack.enter_context(meter.wrap(obj, name, label))
    stack.enter_context(meter.wrap(ev, '_read', 'file_read', byte_result=True))


def fixture_worker(root):
    import_start = time.perf_counter()
    mods = modules()
    imports = time.perf_counter()-import_start
    task10, task9, ev, recon, plan, analysis = mods
    results = []
    for repetition in range(2):
        case = root / ('cold' if repetition == 0 else 'warm')
        case.mkdir()
        meter = Meter()
        with ExitStack() as stack:
            instrumentation(stack, meter, *mods)
            start = time.perf_counter()
            custodian = task10.FixtureCustodian()
            setup = time.perf_counter()-start
            start_controller = time.perf_counter()
            runner = task10.NonfinalController(case, custodian, durability='fixture-process-only')
            controller_setup = time.perf_counter()-start_controller
            before_run = meter.snapshot()
            start_run = time.perf_counter()
            runner.run()
            runner.close()
            run = time.perf_counter()-start_run
            after_run = meter.snapshot()
            before_replay = inventory(case)
            replays = []
            assessments = []
            for _ in range(2):
                replay_start = time.perf_counter()
                provider = custodian.replay_provider()
                result = runner.reconcile(provider=provider)
                replays.append(time.perf_counter()-replay_start)
                require(result.verified_scope_complete and not result.issues, 'fixture-integrity-failure')
                require((provider.source_readings, result.replay_decodes, result.enrollment_check_decodes)
                        == (24, 12, 1), 'replay-operation-conflict')
                require(not result.final_plan_checked, 'unexpected-final-plan')
                assessments.append(result)
            require(recon.compare_passes(*assessments)['consistent'], 'replay-pass-conflict')
            require(before_replay == inventory(case), 'replay-mutated-storage')
            require(after_run['indexed_read']['calls'] == 24 and
                    after_run['execution_reconstruct']['calls'] == 12, 'execution-count-conflict')
            results.append(dict(label=case.name, fixture_attempts=18, setup_seconds=setup,
                controller_setup_seconds=controller_setup, run_close_seconds=run,
                replay_seconds=replays, total_seconds=time.perf_counter()-start,
                before_run=before_run, after_run=after_run, all_phases=meter.snapshot(),
                memory=memory(), storage=before_replay,
                journal=inventory(runner.journal.directory), records=inventory(runner.records)))
        print(json.dumps(dict(progress='fixture-complete', label=case.name)), flush=True)
    import numba
    return dict(import_seconds=imports, fixtures=results,
                numba_threads=numba.get_num_threads(), threading_layer=numba.threading_layer())


def artificial_attempts(n, ev, plan):
    require(n in (18, 90, 180), 'artificial-size-out-of-scope')
    h = lambda value: sha256(value.encode('ascii')).hexdigest()
    return tuple(ev.PlannedFixture(h(f'fixture-artificial-attempt-{i}'), i,
        h(f'fixture-artificial-binding-{i}'), h(f'fixture-artificial-trial-{i//3}'),
        'fixture-metadata-population', 'fixture-metadata-device', 'fixture-metadata-enrollment',
        plan.POLICIES[i%3]) for i in range(n))


def journal_worker(root):
    mods = modules()
    task10, task9, ev, recon, plan, analysis = mods
    h = lambda value: sha256(value.encode('ascii')).hexdigest()
    context = ev.JournalContext('fixture-profile', 'fixture-profile-v1', 'fixture-source-v1',
                               h('source'), h('config'), h('plan'), 'fixture-profile-run')
    results = []
    for n in (18, 90, 180):
        case = root / f'artificial-{n}'
        case.mkdir()
        meter = Meter()
        with ExitStack() as stack:
            instrumentation(stack, meter, *mods, artificial=True)
            attempts = artificial_attempts(n, ev, plan)
            start = time.perf_counter()
            journal = ev.FixtureJournal.create(case, case/'fixture-evidence-journal', context,
                                               attempts, durability='fixture-process-only')
            setup = time.perf_counter()-start
            before = meter.snapshot()
            run_start = time.perf_counter()
            for attempt in attempts:
                task9.execute_fixture(journal, context, attempt, lambda: task9.ArtificialResult(7))
            journal.close()
            run = time.perf_counter()-run_start
            after = meter.snapshot()
            inspection_times = []
            inspections = []
            for _ in range(3):
                inspect_start = time.perf_counter()
                found = ev.inspect_journal(case, journal.directory)
                inspection_times.append(time.perf_counter()-inspect_start)
                require(not found.requires_stop and not found.planned_unstarted and len(found.events) == 2*n,
                        'artificial-journal-integrity-failure')
                inspections.append(found)
            require(ev.compare_inspections(inspections[0], inspections[-1])['changed'] == (),
                    'inspection-instability')
            # Task 9 hashes this exact artificial body but does not store it.
            # Persist it separately here ONLY to measure metadata-file growth.
            records = case/'fixture-evidence-records'
            records.mkdir()
            record_start = time.perf_counter()
            for attempt in attempts:
                raw = ev.canonical(dict(schema_version=task9.VERSION+':artificial-record',
                    fixture_only=True, journal_id=journal.header['journal_id'], planned=asdict(attempt),
                    artificial_value=7, operation_accounting='fixture-declaration-only'))
                ev._publish(records, attempt.policy_attempt_id+'.json', raw, journal.io)
            record_seconds = time.perf_counter()-record_start
            results.append(dict(attempts=n, scientific_operations=0, setup_seconds=setup,
                run_close_seconds=run, inspections_seconds=inspection_times,
                record_publication_seconds=record_seconds, before_run=before, after_run=after,
                all_phases=meter.snapshot(), memory=memory(), journal=inventory(journal.directory),
                records=inventory(records), storage=inventory(case)))
        print(json.dumps(dict(progress='artificial-complete', attempts=n)), flush=True)
    return dict(cases=results)


def run_worker(mode, root, session_start):
    case = root/mode
    case.mkdir()
    output, error = case/'stdout.jsonl', case/'stderr.txt'
    command = [sys.executable, '-B', str(Path(__file__).resolve()), '--worker', mode, str(case)]
    start = time.perf_counter()
    with output.open('x', encoding='utf-8') as out, error.open('x', encoding='utf-8') as err:
        proc = subprocess.Popen(command, cwd=ROOT, stdout=out, stderr=err)
        observed = []
        try:
            while proc.poll() is None:
                # A Windows venv redirector can remain as Popen.pid while the
                # interpreter executes in its child. The worker declares its
                # own PID before importing any scientific dependencies.
                pid_file = case/'worker-pid.json'
                done_file = case/'worker-done.json'
                worker_pid = json.loads(pid_file.read_text()) if pid_file.exists() else proc.pid
                require(type(worker_pid) is int and worker_pid > 0, 'invalid-worker-pid')
                # OS peak counters preserve short-lived maxima between samples.
                try:
                    mem = memory(worker_pid)
                except RuntimeError:
                    if done_file.exists() or proc.poll() is not None:
                        break
                    raise
                observed.append(mem)
                usage = inventory(root)
                free = shutil.disk_usage(root).free
                enforce(time.perf_counter()-start, mem, usage, free)
                enforce(time.perf_counter()-session_start, mem, usage, free, worker=False)
                time.sleep(.25)
        except BaseException:
            # Killing only the venv redirector can leave the interpreter alive.
            # Stop the entire process tree owned by this Popen invocation.
            subprocess.run(['taskkill', '/PID', str(proc.pid), '/T', '/F'],
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=False)
            if proc.poll() is None:
                proc.kill()
            proc.wait()
            raise
    require(proc.returncode == 0, f'worker-failed-{mode}-inspect-{case.name}')
    rows = [json.loads(line) for line in output.read_text(encoding='utf-8').splitlines()]
    return dict(command=command, wall_seconds=time.perf_counter()-start,
                observed_peak={k:max((r[k] for r in observed), default=0) for k in memory()},
                result=rows[-1], stderr=error.read_text(encoding='utf-8'))


def main():
    require(os.name == 'nt', 'this-host-profiler-requires-native-windows-memory-counters')
    if len(sys.argv) == 4 and sys.argv[1] == '--worker':
        root = Path(sys.argv[3]).resolve()
        require(root.is_relative_to((ROOT/'tmp').resolve()) and root.is_dir(), 'worker-root')
        require(sys.argv[2] in ('fixture-a', 'fixture-b', 'journal'), 'worker-mode')
        # No partial JSON publication is visible to the supervising process.
        pending = root/'worker-pid.pending'
        pending.write_text(json.dumps(os.getpid()))
        pending.rename(root/'worker-pid.json')
        result = journal_worker(root) if sys.argv[2] == 'journal' else fixture_worker(root)
        print(json.dumps(result, allow_nan=False), flush=True)
        (root/'worker-done.json').write_text('{}')
        return
    require(sys.argv[1:] == ['--run'], 'explicit---run-required')
    start = time.perf_counter()
    parent = ROOT/'tmp'
    require(parent.is_dir(), 'existing-tmp-required')
    root = Path(tempfile.mkdtemp(prefix='desktop-qualification-', dir=parent))
    print(f'Engineering profile root: {root}', flush=True)
    report = dict(version='desktop-final-readiness-profile-v1', limits=LIMITS,
        timestamp_utc=time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()),
        executable=sys.executable, python=sys.version, platform=platform.platform(),
        logical_cores=os.cpu_count(), thread_environment={k:os.environ.get(k) for k in
        ('NUMBA_NUM_THREADS', 'OMP_NUM_THREADS', 'OPENBLAS_NUM_THREADS', 'MKL_NUM_THREADS')},
        dependencies={p:importlib.metadata.version(p) for p in
        ('numpy', 'galois', 'numba', 'llvmlite', 'jsonschema', 'scikit-learn', 'matplotlib')},
        workers={})
    # No cleanup on failure: preserve residue and stop the entire task.
    for mode in ('fixture-a', 'fixture-b', 'journal'):
        report['workers'][mode] = run_worker(mode, root, start)
        print(f'Completed {mode}: {report["workers"][mode]["wall_seconds"]:.3f}s', flush=True)
    report['session_seconds'] = time.perf_counter()-start
    report['storage_before_payload_removal'] = inventory(root)
    target = root/'engineering-profile.json'
    target.write_text(json.dumps(report, indent=2, allow_nan=False), encoding='utf-8')
    # Delete ONLY verified direct-child payload trees this invocation created.
    for mode in report['workers']:
        child = (root/mode).resolve()
        require(child.parent == root.resolve() and root.resolve().parent == parent.resolve(), 'cleanup-scope')
        shutil.rmtree(child)
    print(f'Aggregate measurements: {target}', flush=True)


if __name__ == '__main__':
    main()

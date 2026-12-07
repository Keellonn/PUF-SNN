"""Complete artificial envelopes; standard-library-only serialization experiment.

Reuse the existing artificial binding/outcome workload and exact pure functions
from source via a closed AST selection. No numerical-package import, planner,
derive_seed, RNG, manufacture, enrollment, measurement or bootstrap is available.
This characterizes formats and overlapping buffers, not scientific execution.
Only the small measurement report is retained. Use --supervise for hard bounds.
"""
import argparse
import ast
from dataclasses import asdict, dataclass, field
from hashlib import sha256
import gc
import json
import os
from pathlib import Path
import subprocess
import sys
import time
from types import ModuleType, SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src/python"))
from puf_snn.experiments import shared_noise_final_contracts_v1 as contracts
import characterize_shared_noise_resources_v1 as prior
import shared_noise_windows_ops_v1 as ops


def pure(path, names, scope):
    """Only named pure definitions execute; no package/relative imports execute."""
    source = ROOT / path
    nodes = [n for n in ast.parse(source.read_bytes()).body if isinstance(n, (ast.FunctionDef, ast.ClassDef)) and n.name in names]
    contracts.require({n.name for n in nodes} == set(names), "pure-source-selection-conflict")
    module = ModuleType("_artificial_"+source.stem)
    sys.modules[module.__name__] = module
    module.__dict__.update(scope)
    exec(compile(ast.Module(body=nodes, type_ignores=[]), str(source), "exec"), module.__dict__)
    return module


def artificial_components():
    import collections
    from fractions import Fraction
    def no_rng(*args, **kwargs):
        raise RuntimeError("scientific-or-rng-function-unavailable")
    noise = pure("src/python/puf_snn/experiments/correlated_noise_v1.py",
        ("AttemptIdentity", "_identifier", "_reading_index", "canonical_seed_bytes"),
        dict(dataclass=dataclass, asdict=asdict, json=json, MODEL_VERSION="puf-snn-correlated-noise-v1",
             MANUFACTURING="manufacturing", ENROLLMENT="enrollment-reference", CREDENTIAL="credential-generation",
             SESSION="session-correlated-oscillator", READING="independent-reading", COMMON_MODE="common-mode-offset",
             RNG_DOMAINS=("manufacturing", "enrollment-reference", "credential-generation", "session-correlated-oscillator",
                          "independent-reading", "common-mode-offset"), Random=no_rng, derive_seed=no_rng))
    tree = ast.parse((ROOT / "src/python/puf_snn/experiments/shared_noise_final_plan_v1.py").read_bytes())
    constants = {n.targets[0].id: ast.literal_eval(n.value) for n in tree.body if isinstance(n, ast.Assign)
                 and isinstance(n.targets[0], ast.Name) and n.targets[0].id in ("VERSION", "POLICIES", "CONDITIONS")}
    plan = pure("src/python/puf_snn/experiments/shared_noise_final_plan_v1.py", ("seed_digest", "trial_id", "attempt_id"),
        dict(**constants, canonical=contracts.canonical, object_digest=lambda v: sha256(contracts.canonical(v)).hexdigest(),
             read_json=lambda raw: contracts.parse(raw, contracts.RUN_LIMIT), require=contracts.require, noise=noise,
             sha256=sha256, TRIAL_EXCLUSIONS=frozenset(("trial_id", "policy_order", "block_index", "attempts")),
             Random=no_rng, compile_plan=no_rng, study_seed=no_rng))
    recon = pure("src/python/puf_snn/experiments/shared_noise_final_reconciliation_v1.py", ("PlannedAttempt", "block_bindings"),
                 dict(dataclass=dataclass, field=field, planning=plan))
    analysis = pure("src/python/puf_snn/experiments/shared_noise_final_analysis_v1.py",
        ("EvaluatedReconstruction", "evaluate_reconstruction", "AttemptOutcome", "DeviceCell", "DeviceRecord", "paired_records", "estimands"),
        dict(dataclass=dataclass, Counter=collections.Counter, defaultdict=collections.defaultdict, Fraction=Fraction,
             plan_contract=plan, require=contracts.require, VERSION="shared-noise-final-analysis-v1", _EVALUATOR=object(),
             CONDITIONS=tuple(c[0] for c in plan.CONDITIONS), OPERATING=tuple(c[0] for c in plan.CONDITIONS[:4]),
             S=plan.POLICIES[0], M=plan.POLICIES[1], T=plan.POLICIES[2], Random=no_rng))
    return plan, recon, noise, analysis


def build_receipt(bindings, analysis, *, devices, trials):
    outcomes = tuple(prior.fixture_outcomes(bindings, analysis))
    records = analysis.paired_records(outcomes)
    rows = list(prior.population(outcomes))
    hashes = {p.identity: prior.digest(p.identity+":artificial-source-record") for p in bindings}
    heads = [dict(segment=f"{i:06d}", initial=prior.digest(f"header-{i}"), head=prior.digest(f"head-{i}"),
                  events=2*min(512, len(bindings)-512*i)) for i in range((len(bindings)+511)//512)]
    binding = dict(run_id="fixture-full-envelope-artificial-only", source_id=prior.digest("artificial-source"),
        configuration_id=bindings[0].config_sha256, plan_id=bindings[0].plan_sha256,
        custody_id=prior.digest("artificial-custody"), metadata_sha256=prior.digest("artificial-metadata"),
        initial_journal_id=heads[0]["initial"])
    observation_binding = dict(binding)
    from shared_noise_candidate_ops_v1 import FinalLimits
    binding = dict(source_id=prior.digest("artificial-source"), runtime_id=prior.digest("artificial-runtime"),
        configuration_id=bindings[0].config_sha256, plan_id=bindings[0].plan_sha256,
        run_id="fixture-full-envelope-artificial-only", output="C:/artificial/"+"x"*200,
        host=dict(computer="ARTIFICIAL-NOT-A-QUALIFIED-HOST", platform="nt"), limits=asdict(FinalLimits()),
        checkpoint_policy="incremental-segments-terminal-full-v1-proposed", durability="windows-file-sync-v1",
        custody_id=prior.digest("artificial-custody"), anchor_identity=prior.digest("artificial-anchor"),
        release_context_sha256=prior.digest("artificial-dispositions-and-access"))
    # Every defined reporting field, including protected-source bindings and
    # authentication envelope, is included. Values are artificial metadata.
    cells = []
    for r in records:
        for cell in r.cells:
            for policy in analysis.plan_contract.POLICIES:
                cells.append(dict(device=r.device_id, group=r.population_id, condition=cell.condition, policy=policy,
                    n=trials, admission_success=trials, admission_calls=trials, verification_calls=trials,
                    verification_success=trials, session_success=trials, window_calls=trials, window_success=trials,
                    releases=trials, recording_callbacks=3*trials, trained_inference_calls=0, retrieval_failure=0,
                    raw_readings=trials*(3 if policy == analysis.M else 1) if policy != analysis.T else 0,
                    raw_bit_errors=0, raw_bits=63*trials*(3 if policy == analysis.M else 1) if policy != analysis.T else 0,
                    effective_errors=0, effective_bits=63*trials if policy != analysis.T else 0,
                    first_errors=0, first_bits=63*trials if policy != analysis.T else 0,
                    raw_error_histogram=[trials*(3 if policy == analysis.M else 1) if policy != analysis.T else 0]+[0]*63,
                    first_error_histogram=[trials if policy != analysis.T else 0]+[0]*63,
                    effective_error_histogram=[trials if policy != analysis.T else 0]+[0]*63, credential_mismatch=0, record_disabled=0,
                    verification_not_reached=0, wrong_candidates=0, wrong_candidate_refusals=0, handshake_refusals=0,
                    release_entries=trials, release_completions=trials, unauthorized_releases=0,
                    callback_preprocessing_invocations=trials, callback_preprocessing_completions=trials,
                    callback_motion_invocations=trials, callback_motion_completions=trials,
                    callback_anomaly_invocations=trials, callback_anomaly_completions=trials))
    return dict(version=contracts.VERSION+":receipt", pass_id="pass-1", verifier_pid=111, process_instance="artificial-pass-1",
        binding=binding, observation=dict(binding=observation_binding, heads=heads, checkpoint=len(heads), terminal=True,
            event_count=2*len(bindings), attempt_manifest_id=prior.digest("artificial-manifests")),
        retained_anchor_head=prior.digest("artificial-terminal-anchor"), counts=dict(devices=devices, blocks=len(bindings)//3,
            attempts=len(bindings), final_allocation_checked=True), population=rows, population_sha256=contracts.digest(rows),
        record_hashes=hashes, device_records=[asdict(r) for r in records], estimands=analysis.estimands(records),
        resources=dict(seconds=9999.999, process_peak_bytes=6*1024**3),
        work=dict(protocol_attempts=len(bindings), source_readings=4*len(bindings)//3, replay_decodes=2*len(bindings)//3,
            enrollment_check_decodes=devices, reference_regenerations=devices, helper_regenerations=devices),
        reporting=dict(version="shared-noise-final-reporting-v1", device_cells=cells, timings=[dict(
            condition=c, policy=p, stage=s, stratum=stratum, kind=kind, actual_calls=6000, total_ns=9999999999999999,
            mean_ns=123456789.123456, median_ns=123456789.123456, p95_ns=123456789.123456)
            for c in analysis.CONDITIONS for p in analysis.plan_contract.POLICIES
            for s in ("measurement", "reading", "acquisition", "voting", "bch_decode", "reconstruction", "verification",
                "authorization", "admission_request", "establishment", "first_window", "window_seal", "window_verify",
                "release", "preprocessing", "motion", "anomaly", "mutual_handshake", "receiver_challenge",
                "sender_confirmation", "receiver_confirmation", "sender_activation", "sender_hkdf", "receiver_hkdf")
            for stratum in ("all-attempts", "session-active", "session-refused") for kind in ("inclusive", "exclusive")],
            interpretation="simulated PUF; authenticated recording callbacks; zero trained SNN inference",
            interval_registry="proposed-Week11-secondary-default"))


def characterize(*, devices=120, trials=50):
    import profile_desktop_final_readiness_v1 as profiler
    report = dict(version="complete-artificial-envelopes-v1", artificial_only=True, scientific_imports=0,
        reserved_scientific_attempts=0, reserved_random_stream_draws=0, measurements=[], limits_provisional=True)
    report["source_sha256"] = {p: sha256((ROOT/p).read_bytes()).hexdigest() for p in (
        "tools/characterize_shared_noise_envelopes_v1.py", "tools/characterize_shared_noise_resources_v1.py",
        "src/python/puf_snn/experiments/shared_noise_final_contracts_v1.py",
        "src/python/puf_snn/experiments/shared_noise_final_analysis_v1.py",
        "src/python/puf_snn/experiments/shared_noise_final_reporting_v1.py")}
    def measure(name, call):
        gc.collect()
        before, tick = profiler.memory(), time.perf_counter()
        value = call()
        record = dict(stage=name, seconds=time.perf_counter()-tick, before=before, after=profiler.memory())
        report["measurements"].append(record)
        print(json.dumps(record), flush=True)
        return value
    plan, recon, noise, analysis = artificial_components()
    bindings = measure("artificial-bindings", lambda: tuple(prior.fixture_bindings(plan, recon, noise, devices=devices, trials=trials)))
    schedule = measure("schedule-graph", lambda: [p.to_dict() for p in bindings])
    snapshot = dict(files={f"artificial-source/{i:03d}.py": prior.digest(str(i)) for i in range(128)},
                    environment=dict(python=sys.version, interpreter=sys.executable, native_artifacts={str(i): prior.digest(str(i)) for i in range(128)}))
    metadata = dict(version=contracts.VERSION, fixture_only=False, durability="windows-file-sync-v1",
        checkpoint_policy="incremental-segments-terminal-full-v1-proposed", power_loss_safety_established=False,
        context=dict(experiment_id="fixture-artificial-only", experiment_version="fixture-artificial-only", source_version=contracts.VERSION,
            source_id=prior.digest("artificial-source"), config_sha256=bindings[0].config_sha256,
            plan_sha256=bindings[0].plan_sha256, run_id="fixture-full-envelope-artificial-only"), snapshot=snapshot,
        configuration=json.loads((ROOT / "configs/shared_noise_final_v1.json").read_bytes()),
        catalog={prior.digest(f"enrollment-{i}"): prior.digest(f"protected-binding-{i}") for i in range(devices)},
        custody_id=prior.digest("artificial-catalog"), segment_attempts=512, schedule=schedule)
    raw = measure("complete-run-canonical-buffer", lambda: contracts.canonical(metadata))
    report["complete_run_bytes"] = len(raw)
    loaded = measure("complete-run-parse-overlap", lambda: contracts.parse(raw, contracts.RUN_LIMIT))
    identity = measure("complete-run-stream-canonical-hash", lambda: contracts.digest(loaded))
    contracts.require(identity == sha256(raw).hexdigest() and loaded == metadata, "complete-run-roundtrip")
    del raw, loaded, metadata, schedule
    gc.collect()
    body = measure("complete-receipt-body", lambda: build_receipt(bindings, analysis, devices=devices, trials=trials))
    del bindings
    gc.collect()
    fixture_key = b"A"*32  # fixed artificial key, never final custody
    value = measure("complete-receipt-authentication", lambda: contracts.envelope(body, fixture_key))
    raw = measure("complete-receipt-canonical-buffer", lambda: contracts.canonical(value))
    report["complete_receipt_bytes"] = len(raw)
    first = measure("first-complete-receipt-parse-overlap", lambda: contracts.parse(raw, contracts.RECEIPT_LIMIT))
    second = measure("second-complete-receipt-parse-overlap", lambda: contracts.parse(raw, contracts.RECEIPT_LIMIT))
    measure("first-receipt-authentication-check", lambda: contracts.authenticate(first, fixture_key))
    measure("second-receipt-authentication-check", lambda: contracts.authenticate(second, fixture_key))
    second["body"].update(pass_id="pass-2", verifier_pid=222, process_instance="artificial-pass-2")
    if devices == 120 and trials == 50:
        measure("complete-two-receipt-population-comparison", lambda: contracts.compare_receipts(first["body"], second["body"]))
    else:
        contracts.require(first["body"]["population"] == second["body"]["population"], "artificial-small-population")
    failures = {}
    for name, call in {
        "oversized": lambda: contracts.parse(raw, len(raw)-1),
        "truncated": lambda: contracts.parse(raw[:-1], contracts.RECEIPT_LIMIT),
        "malformed": lambda: contracts.parse(b'{"a":1,"a":2}', contracts.RECEIPT_LIMIT),
        "bad-authentication": lambda: contracts.authenticate(first, b"X"*32),
        "nonfinite": lambda: contracts.parse(b'{"a":1e999}', contracts.RECEIPT_LIMIT),
        "inconsistent-population": lambda: contracts.compare_receipts(first["body"], dict(second["body"], population_sha256="0"*64)),
    }.items():
        try:
            call()
        except (ValueError, json.JSONDecodeError):
            failures[name] = "refused"
        else:
            raise RuntimeError("invalid-envelope-not-refused")
    report["refusals"] = failures
    report["proposed_limits"] = dict(run_bytes=contracts.RUN_LIMIT, receipt_bytes=contracts.RECEIPT_LIMIT)
    report["smallest_16MiB_rounded_measured_contracts"] = {k: ((size+16*1024**2-1)//(16*1024**2))*16*1024**2
        for k, size in (("run", report["complete_run_bytes"]), ("receipt", report["complete_receipt_bytes"]))}
    report["limitations"] = ["Artificial identity lengths/128-entry snapshot; reviewed actual encodings must fit before publication",
        "AST-selected exact pure source; intended scientific environment still needs researcher characterization",
        "Kernel caps bind the worker; one-second diagnostic samples can miss transient resident peaks",
        "No full-scale filesystem throughput, enrollment, replay, cross-device BCH caches or trained inference measured"]
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--report", type=Path, required=True)
    parser.add_argument("--supervise", action="store_true")
    parser.add_argument("--worker", action="store_true", help=argparse.SUPPRESS)
    parser.add_argument("--intended-runtime", action="store_true", help="also retain actual generic index and numerical import baseline behind reserved guard")
    args = parser.parse_args()
    output = ops.nonfinal_root(args.report)
    contracts.require(not output.exists() and output.parent.is_dir(), "fresh-artificial-report-required")
    if args.supervise:
        log, error = output.with_suffix(".stdout.txt"), output.with_suffix(".stderr.txt")
        with log.open("x") as out, error.open("x") as err:
            command = [sys._base_executable, "-B", __file__, "--worker", "--report", str(output)]
            if args.intended_runtime:
                command += ["--intended-runtime"]
            process = subprocess.Popen(command,
                env=dict(os.environ, __PYVENV_LAUNCHER__=sys.executable), stdout=out, stderr=err,
                creationflags=subprocess.CREATE_NO_WINDOW)
            job = ops.OwnedProcessTree(process, process_memory=6*1024**3, job_memory=13*1024**3)
            try:
                # Source-isolated worker waits until native Job assignment.
                contracts.write_new(output.with_suffix(".gate.json"), dict(pid=process.pid))
                started = time.monotonic()
                while process.poll() is None:
                    contracts.require(time.monotonic()-started < 900, "artificial-hard-wall-stop")
                    time.sleep(1)
                contracts.require(process.returncode == 0, "complete-envelope-characterization-refused")
            finally:
                job.close()
        return
    contracts.require(args.worker, "explicit-bounded-supervision-required")
    gate = output.with_suffix(".gate.json")
    deadline = time.monotonic()+15
    while not gate.exists():
        contracts.require(time.monotonic() < deadline, "artificial-launch-gate-timeout")
        time.sleep(.025)
    contracts.require(contracts.read(gate, 4096)["pid"] == os.getpid(), "artificial-owned-launch-gate")
    if args.intended_runtime:
        from run_shared_noise_guarded_regressions_v1 import nonreserved_guard
        with nonreserved_guard(regression=True):
            from puf_snn.experiments import shared_noise_final_reconciliation_v1 as runtime_recon
            from puf_snn.experiments import shared_noise_final_plan_v1 as runtime_plan
            from puf_snn.experiments import correlated_noise_v1 as runtime_noise
            from unittest.mock import patch
            def forbidden(*a, **kw):
                raise KeyboardInterrupt("no-characterization-rng-or-scientific-work")
            with patch.object(runtime_noise, "derive_seed", forbidden), patch.object(runtime_noise, "Random", forbidden):
                live_index = runtime_recon.ScheduleIndex(tuple(prior.fixture_bindings(runtime_plan, runtime_recon, runtime_noise)))
                report = characterize()
                report.update(scientific_imports="existing intended runtime behind nonreserved guard; no scientific operations",
                              concurrent_actual_index_attempts=len(live_index.attempts), executable=sys.executable, python=sys.version)
    else:
        report = characterize()
    contracts.write_new(output, report)


if __name__ == "__main__":
    main()

"""Fixed artificial resource characterization; never a scientific runner.

No final config/planner, seed derivation, device, enrollment, acquisition or
replay is invoked. Generic ScheduleIndex checks deterministic fixture metadata.
Statistical helpers use only seed 919 and artificial evaluated populations.
Only a small JSON report is written; no per-attempt evidence files are made.
"""
import argparse
from contextlib import ExitStack
from dataclasses import asdict, fields
import gc
from hashlib import sha256
import json
from pathlib import Path
import sys
import time
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
PREFIX = "fixture-resource-characterization-v1"


def digest(value):
    return sha256(value.encode("ascii")).hexdigest()


def checkpoint_counts(attempts, capacity):
    if type(attempts) is not int or attempts <= 0 or type(capacity) is not int or capacity <= 0:
        raise ValueError("positive-integer-counts-required")
    ends = list(range(capacity, attempts, capacity)) + [attempts]
    return dict(attempts=attempts, capacity=capacity, segments=len(ends),
                prefix_attempt_visits=sum(ends), incremental_attempt_visits=attempts,
                prefix_head_entries=sum(range(1, len(ends)+1)))


def encoded_size(value):
    """Exact canonical byte count without building a second enormous byte string."""
    return sum(len(s.encode("ascii")) for s in json.JSONEncoder(
        sort_keys=True, separators=(",", ":"), ensure_ascii=True, allow_nan=False).iterencode(value))


def fixture_bindings(plan, recon, noise, *, devices=120, trials=50):
    if type(devices) is not int or not 1 <= devices <= 120 or type(trials) is not int or not 1 <= trials <= 50:
        raise ValueError("fixed-artificial-scope-required")
    config, contract = digest(PREFIX+":config"), digest(PREFIX+":plan")
    ordinal = 0
    for d in range(devices):
        group, device = f"fixture-resource-g{d//6:02d}", f"fixture-resource-d{d:03d}"
        operating = {}
        for ci, (condition, sigma, rho, domain) in enumerate(plan.CONDITIONS):
            for t in range(trials):
                identity = noise.AttemptIdentity(86753091, group, device, PREFIX+":"+domain, t)
                block = dict(schema_version=plan.VERSION+":planned-block", experiment_id=plan.VERSION,
                    config_sha256=config, population_id=group, device_id=device,
                    enrollment_id=device+":fixture-enrollment", condition=condition, attempt_index=t,
                    sigma=sigma, rho=rho, common_offset=1 if ci == 5 else 0,
                    noise_identity=asdict(identity),
                    noise_shared_seed_sha256=plan.seed_digest(identity, noise.SESSION),
                    reading_seed_sha256=[plan.seed_digest(identity, noise.READING, i) for i in range(3)],
                    common_offset_seed_sha256=plan.seed_digest(identity, noise.COMMON_MODE) if ci == 5 else None,
                    linked_operating_trial_id=operating.get(t) if ci == 5 else None,
                    policy_order=list(plan.POLICIES), block_index=ordinal//3)
                block["trial_id"] = plan.trial_id(block)
                if ci == 0:
                    operating[t] = block["trial_id"]
                attempts = []
                for policy in plan.POLICIES:
                    readings = {plan.POLICIES[0]: [0], plan.POLICIES[1]: [0, 1, 2], plan.POLICIES[2]: []}[policy]
                    attempts.append(dict(schema_version=plan.VERSION+":planned-attempt", experiment_id=plan.VERSION,
                        condition=condition, trial_id=block["trial_id"], policy=policy,
                        policy_attempt_id=plan.attempt_id(block, policy), execution_index=ordinal,
                        reading_indices=readings, noise_shared_seed_sha256=block["noise_shared_seed_sha256"] if readings else None,
                        reading_seed_sha256=[block["reading_seed_sha256"][i] for i in readings]))
                    ordinal += 1
                yield from recon.block_bindings(config, contract, dict(block, attempts=attempts))


def fixture_outcomes(bindings, analysis):
    # Fixed evaluator facts are metadata, not decoder/acquisition observations.
    correct = analysis.evaluate_reconstruction(outcome="candidate_valid_format", candidate_credential=b"fake",
        enrollment_truth=b"fake", effective_response=(0,)*64)
    failure = analysis.evaluate_reconstruction(outcome="decoder_failure", candidate_credential=None,
        enrollment_truth=b"fake", effective_response=(0,)*64)
    for p in bindings:
        obj = p.to_dict()
        b, a = obj["block"], obj["attempt"]
        ci = analysis.CONDITIONS.index(b["condition"])
        effective_ci = 0 if ci == 5 else ci
        # rho1 has identical S/M facts; common aliases rho0 facts exactly.
        failed = (b["attempt_index"] + effective_ci + (a["policy"] == analysis.M and ci != 3)) % 4 == 0
        yield analysis.AttemptOutcome(**{k: b[k] for k in (
            "population_id", "device_id", "enrollment_id", "condition", "attempt_index", "trial_id")},
            **{k: a[k] for k in ("policy", "policy_attempt_id", "execution_index")},
            config_sha256=p.config_sha256, plan_sha256=p.plan_sha256,
            reconstruction=None if a["policy"] == analysis.T else failure if failed else correct,
            retrieval_outcome="success" if a["policy"] == analysis.T else None)


def population(rows):
    for row in rows:
        value = {f.name: getattr(row, f.name) for f in fields(row) if f.name != "reconstruction"}
        r = row.reconstruction
        value["reconstruction"] = None if r is None else dict(category=r.category, identity_sha256=r.identity_sha256)
        yield value


def characterize():
    # Install the existing reserved-stream boundary BEFORE importing other code.
    from run_shared_noise_guarded_regressions_v1 import nonreserved_guard
    import profile_desktop_final_readiness_v1 as profiler
    result = dict(version=PREFIX, fixture_only=True, final_execution_authorized=False,
        reserved_scientific_attempts=0, reserved_random_stream_draws=0,
        scientific_operations=0, artificial_bootstrap_seed=919, measurements=[])
    started = time.perf_counter()
    def forbidden(*args, **kwargs):
        raise KeyboardInterrupt("characterization-scientific-boundary")
    with nonreserved_guard(regression=True), ExitStack() as guards:
        from puf_snn.experiments import shared_noise_final_plan_v1 as plan
        from puf_snn.experiments import shared_noise_final_reconciliation_v1 as recon
        from puf_snn.experiments import shared_noise_final_analysis_v1 as analysis
        from puf_snn.experiments import correlated_noise_v1 as noise
        # No noise RNG or derived seed even for nonreserved fixture identities.
        for owner, name in ((noise, "Random"), (noise, "derive_seed"), (plan.StudyConfig, "load"),
                            (plan, "validate_plan"), (recon.ReplayVerifier, "verify")):
            guards.enter_context(patch.object(owner, name, side_effect=forbidden))

        def measure(label, call):
            gc.collect()
            before, tick = profiler.memory(), time.perf_counter()
            value = call()
            after = profiler.memory()
            if time.perf_counter()-started > 600 or max(after.values()) > 4*1024**3:
                raise RuntimeError("characterization-resource-stop")
            observation = dict(stage=label, wall_seconds=time.perf_counter()-tick,
                               before=before, after=after)
            result["measurements"].append(observation)
            print(json.dumps(dict(progress=label, **observation)), flush=True)
            return value

        bindings = measure("full_artificial_bindings", lambda: tuple(fixture_bindings(plan, recon, noise)))
        index = measure("generic_schedule_index", lambda: recon.ScheduleIndex(bindings))
        if index._final_checked or len(index.attempts) != 108000:
            raise RuntimeError("artificial-scope-conflict")
        schedule = measure("deserialized_schedule_graph", lambda: [p.to_dict() for p in bindings])
        result["schedule_array_bytes"] = measure("schedule_encoding_count", lambda: encoded_size(schedule))
        raw_schedule = measure("actual_schedule_canonical_buffer", lambda: plan.canonical(schedule))
        if len(raw_schedule) != result["schedule_array_bytes"]:
            raise RuntimeError("schedule-encoding-conflict")
        loaded_schedule = measure("actual_schedule_parse_with_original_graph_live", lambda: plan.read_json(raw_schedule))
        if len(loaded_schedule) != len(schedule):
            raise RuntimeError("schedule-parse-conflict")
        del schedule, raw_schedule, loaded_schedule
        gc.collect()
        outcomes = measure("artificial_outcomes", lambda: tuple(fixture_outcomes(bindings, analysis)))

        def bookkeeping():
            # Allocation model of concurrent compact replay maps, NOT replay.
            seen, hashes, categories, sessions, readings = set(), {}, {}, set(), {}
            for row in outcomes:
                identity = row.policy_attempt_id
                seen.add(identity)
                hashes[identity] = digest(identity+":artificial-record")
                categories[identity] = row.reconstruction.category if row.reconstruction else None
                sessions.add(digest(identity+":artificial-session"))
                if row.reconstruction:
                    readings[row.device_id, row.condition, row.attempt_index, row.policy] = (
                        identity, tuple(digest(identity+f":reading:{i}") for i in
                                        ([0, 1, 2] if row.policy == analysis.M else [0])), row.reconstruction)
            return seen, hashes, categories, sessions, readings
        maps = measure("compact_reconciliation_bookkeeping_model", bookkeeping)
        result["bookkeeping_counts"] = [len(m) for m in maps]
        records = measure("actual_paired_records", lambda: analysis.paired_records(outcomes))
        result["devices"], result["attempts"] = len(records), len(outcomes)
        del maps
        gc.collect()
        rows = measure("receipt_population_graph", lambda: list(population(outcomes)))
        # This is a lower bound: actual receipt also contains hashes, records,
        # observations, work counters and MAC envelope.
        result["receipt_population_array_bytes"] = measure("receipt_population_encoding_count", lambda: encoded_size(rows))
        raw_population = measure("actual_population_canonical_buffer", lambda: plan.canonical(rows))
        if len(raw_population) != result["receipt_population_array_bytes"]:
            raise RuntimeError("population-encoding-conflict")
        first_population = measure("first_population_parse", lambda: plan.read_json(raw_population))
        second_population = measure("second_population_parse_with_first_live", lambda: plan.read_json(raw_population))
        equal = measure("two_population_equality", lambda: first_population == second_population)
        if not equal:
            raise RuntimeError("artificial-population-conflict")
        del rows, raw_population, first_population, second_population, index, bindings, outcomes
        gc.collect()
        summary = measure("actual_artificial_summary", lambda: analysis.summarize(records))
        for unit in ("device", "group"):
            value = measure("actual_artificial_bootstrap_"+unit,
                lambda unit=unit: analysis.bootstrap(records, seed=919, unit=unit, resamples=10000))
            result[unit+"_bootstrap"] = dict(performed=value["performed_resamples"],
                sampling_units=value["sampling_units"], metrics=len(value["intervals"]))
        result["summary_bytes"] = encoded_size(summary)
        result["checkpoint_counts"] = [checkpoint_counts(108000, c) for c in (256, 512, 1024, 2048, 4096)]
        result["limitations"] = ["Artificial metadata: generic index is not a final plan or authorization",
            "Bookkeeping allocation model is not complete reconciliation or its timing",
            "No enrollment, trial, filesystem-throughput or final receipt acceptance measurement",
            "Native OS memory samples/high-water counters, not a proven upper bound",
            "4 GiB / 600 s checks occur between stages, not hard kernel limits"]
    result["elapsed_seconds"] = time.perf_counter()-started
    result["executable"], result["python"] = sys.executable, sys.version
    result["source_sha256"] = {p: sha256((ROOT/p).read_bytes()).hexdigest() for p in (
        "tools/characterize_shared_noise_resources_v1.py",
        "tools/run_shared_noise_guarded_regressions_v1.py",
        "src/python/puf_snn/experiments/shared_noise_final_reconciliation_v1.py",
        "src/python/puf_snn/experiments/shared_noise_final_analysis_v1.py")}
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", action="store_true", required=True)
    parser.add_argument("--report", type=Path, required=True)
    args = parser.parse_args()
    output = args.report.absolute()
    allowed = (ROOT/"tmp").resolve()
    if ".." in output.parts or not output.is_relative_to(allowed) or output.exists() or not output.parent.is_dir():
        raise ValueError("new-report-under-existing-repository-tmp-required")
    for path in (output.parent, *output.parent.parents):
        if path.is_symlink() or path.is_junction():
            raise ValueError("linked-output-refused")
    result = characterize()
    with output.open("x", encoding="utf-8") as handle:
        json.dump(result, handle, indent=2, allow_nan=False)
    print(json.dumps(dict(report=str(output), reserved_scientific_attempts=0, reserved_random_stream_draws=0)))


if __name__ == "__main__":
    main()

"""Evidence-derived BER/downstream reporting; no sampling or inference on import.

Secondary interval registry is the Week 11 proposed default and requires its own
release disposition. Bootstrap callback uses the reconstruction helper's SAME
multiplicities, with no additional random draws. Conditional ratios retain all
devices and explicitly preserve undefined denominators.
"""
from collections import Counter
from . import shared_noise_final_plan_v1 as plan
from . import shared_noise_final_production_v1 as prod


def collect(bundle):
    cells, timing = {}, {}
    for root, bindings, found, receipt in prod.inspect_segments(bundle, terminal=True):
        for p in bindings:
            record = prod.read(root / "fixture-evidence-records" / (p.identity+".json"), prod.custody.LIMIT)
            row, protocol = record["source_record"], record["protocol"]
            prod.execution.validate_protocol(p, row, protocol)
            bundle.custodian.select(p)
            b, a = p.to_dict()["block"], p.to_dict()["attempt"]
            key = (b["device_id"], b["condition"], a["policy"])
            cell = cells.setdefault(key, dict(group=b["population_id"], n=0, admission_success=0,
                admission_calls=0, verification_calls=0, verification_success=0, session_success=0,
                window_calls=0, window_success=0, releases=0, recording_callbacks=0, trained_inference_calls=0,
                retrieval_failure=0, raw_readings=0, raw_bit_errors=0, raw_bits=0,
                effective_errors=0, effective_bits=0, first_errors=0, first_bits=0, raw_error_histogram=[0]*64,
                first_error_histogram=[0]*64, effective_error_histogram=[0]*64,
                credential_mismatch=0, record_disabled=0, verification_not_reached=0,
                wrong_candidates=0, wrong_candidate_refusals=0, handshake_refusals=0,
                release_entries=0, release_completions=0, unauthorized_releases=0))
            cell["n"] += 1
            cell["admission_success"] += row["downstream"]["admission"] == "authorized"
            cell["admission_calls"] += row["downstream"]["admission"] != "not_invoked"
            cell["verification_calls"] += len(protocol["verification_outcomes"])
            cell["verification_success"] += protocol["verification_outcomes"] == ["verified"]
            cell["credential_mismatch"] += protocol["verification_outcomes"] == ["credential_mismatch"]
            cell["record_disabled"] += protocol["verification_outcomes"] == ["record_disabled"]
            cell["verification_not_reached"] += not protocol["verification_outcomes"]
            cell["wrong_candidates"] += record["reconstruction_category"] == "W"
            cell["wrong_candidate_refusals"] += record["reconstruction_category"] == "W" and row["downstream"]["admission"] == "refused"
            cell["session_success"] += protocol["establishment"]["session_active"]
            cell["window_calls"] += protocol["window"] is not None
            cell["window_success"] += protocol["window"] is not None and protocol["window"]["decision"] == "accept"
            cell["releases"] += protocol["release_count"]
            cell["release_entries"] += protocol["release_attempts"]
            cell["release_completions"] += protocol["release_completions"]
            cell["unauthorized_releases"] += max(0, protocol["release_count"]-protocol["authorized_release_count"])
            cell["handshake_refusals"] += bool(protocol["handshake"]) and not protocol["establishment"]["session_active"]
            cell["recording_callbacks"] += sum(v["invocations"] for v in protocol["callbacks"].values())
            for name, counters in protocol["callbacks"].items():
                for counter, value in counters.items():
                    field = "callback_"+name+"_"+counter
                    cell[field] = cell.get(field, 0)+value
            cell["trained_inference_calls"] += protocol["trained_inference_calls"]
            cell["retrieval_failure"] += row["retrieval_outcome"] in ("unavailable", "malformed")
            reference = bundle.custodian.enrollment.reference
            for reading in row["readings"]:
                errors = sum(reading["response"][j] != reference[j] for j in range(63))
                cell["raw_readings"] += 1
                cell["raw_bit_errors"] += errors
                cell["raw_bits"] += 63
                cell["raw_error_histogram"][errors] += 1
                if reading["index"] == 0:
                    cell["first_errors"] += errors
                    cell["first_bits"] += 63
                    cell["first_error_histogram"][errors] += 1
            if row["effective_response"] is not None:
                errors = sum(row["effective_response"][j] != reference[j] for j in range(63))
                cell["effective_errors"] += errors
                cell["effective_bits"] += 63
                cell["effective_error_histogram"][errors] += 1
            children = Counter()
            for span in protocol["timing"]:
                if span["parent_id"] is not None:
                    parent = protocol["timing"][span["parent_id"]]
                    plan.require(parent["start_ns"] <= span["start_ns"] and span["start_ns"]+span["duration_ns"]
                                 <= parent["start_ns"]+parent["duration_ns"], "timing-containment-required")
                    children[span["parent_id"]] += span["duration_ns"]
            for span in protocol["timing"]:
                stage = span["stage"]
                exclusive = span["duration_ns"]-children[span["id"]]
                plan.require(exclusive >= 0, "negative-exclusive-timing")
                for stratum in ("all-attempts", "session-active" if protocol["establishment"]["session_active"] else "session-refused"):
                    for kind, value in (("inclusive", span["duration_ns"]), ("exclusive", exclusive)):
                        timing.setdefault((b["condition"], a["policy"], stage, stratum, kind), []).append(value)
    # Compact bounded per-device cells, never raw credentials/responses in report.
    result = []
    for (device, condition, policy), cell in sorted(cells.items()):
        result.append(dict(device=device, condition=condition, policy=policy, **cell))
    from .majority3_auth_analysis_v1 import percentile
    timings = [dict(condition=c, policy=p, stage=s, stratum=stratum, kind=kind, actual_calls=len(v), total_ns=sum(v), mean_ns=sum(v)/len(v),
                    median_ns=percentile(v, .5), p95_ns=percentile(v, .95))
               for (c, p, s, stratum, kind), v in sorted(timing.items())]
    return dict(version="shared-noise-final-reporting-v1", device_cells=result, timings=timings,
                interpretation="simulated PUF; authenticated recording callbacks; zero trained SNN inference",
                interval_registry="proposed-Week11-secondary-default")


def secondary_estimands(report, weights=None):
    values = {}
    for row in report["device_cells"]:
        weight = 1 if weights is None else weights.get(row["device"], 0)
        condition, policy = row["condition"], row["policy"]
        for metric, numerator in (("admission_failure", row["n"]-row["admission_success"]),
                                  ("session_failure", row["n"]-row["session_success"])):
            pair = values.setdefault(f"{metric}:{condition}:{policy}", [0, 0])
            pair[0] += weight*numerator
            pair[1] += weight*row["n"]
        if policy == plan.POLICIES[2]:
            pair = values.setdefault(f"retrieval_failure:{condition}:{policy}", [0, 0])
            pair[0] += weight*row["retrieval_failure"]
            pair[1] += weight*row["n"]
    return {k: a/b if b else None for k, (a, b) in values.items()}


def descriptive(report):
    groups = {}
    for row in report["device_cells"]:
        key = row["condition"], row["policy"]
        sums = groups.setdefault(key, Counter())
        for field, value in row.items():
            if type(value) is int:
                sums[field] += value
        for field in ("raw_error_histogram", "first_error_histogram", "effective_error_histogram"):
            for i, count in enumerate(row[field]):
                sums[field+":"+str(i)] += count
    result = []
    def rate(n, d):
        return dict(numerator=n, denominator=d, value=n/d if d else None,
                    status="defined" if d else "undefined-zero-or-inapplicable-denominator")
    for (condition, policy), counts in sorted(groups.items()):
        result.append(dict(condition=condition, policy=policy, counts=dict(counts),
            raw_ber=rate(counts["raw_bit_errors"], counts["raw_bits"]),
            first_reading_ber=rate(counts["first_errors"], counts["first_bits"]),
            effective_ber=rate(counts["effective_errors"], counts["effective_bits"]),
            all_attempt_admission=rate(counts["admission_success"], counts["n"]),
            all_attempt_session=rate(counts["session_success"], counts["n"]),
            all_attempt_window=rate(counts["window_success"], counts["n"]),
            all_attempt_release=rate(counts["releases"], counts["n"]),
            verification_given_called=rate(counts["verification_success"], counts["verification_calls"]),
            mismatch_given_called=rate(counts["credential_mismatch"], counts["verification_calls"]),
            wrong_candidate_refusal=rate(counts["wrong_candidate_refusals"], counts["wrong_candidates"]),
            admission_given_called=rate(counts["admission_success"], counts["admission_calls"]),
            window_given_eligible=rate(counts["window_success"], counts["window_calls"]),
            session_given_admission=rate(counts["session_success"], counts["admission_success"]),
            release_given_accepted_window=rate(counts["releases"], counts["window_success"]),
            release_completion_given_entered=rate(counts["release_completions"], counts["release_entries"]),
            histograms=None if policy == plan.POLICIES[2] else {kind: dict(counts=[counts[kind+":"+str(i)] for i in range(64)],
                frequencies=[counts[kind+":"+str(i)]/(counts["raw_readings"] if kind == "raw_error_histogram" else counts["n"])
                             for i in range(64)]) for kind in ("raw_error_histogram", "first_error_histogram", "effective_error_histogram")}))
    return result

"""Focused reporting denominators and bootstrap multiplicity tests."""
from collections import Counter
from random import Random
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from puf_snn.experiments import shared_noise_final_reporting_v1 as reporting
from puf_snn.experiments import shared_noise_final_analysis_v1 as analysis
from puf_snn.experiments import shared_noise_final_execution_v1 as execution
from puf_snn.experiments import shared_noise_final_production_v1 as prod
from test_shared_noise_final_analysis_v1 import fixture


class ReportingCandidateTests(unittest.TestCase):
    def test_selected_bits_first_reading_stored_nulls_and_actual_callbacks(self):
        index = execution.nonfinal_schedule()
        bindings = tuple(index.attempts.values())
        reference = (0,)*64
        bundle = SimpleNamespace(custodian=SimpleNamespace(select=lambda p: None, enrollment=SimpleNamespace(reference=reference)))
        def record(path, limit):
            identity = path.stem
            p = index.attempts[identity]
            policy = p.to_dict()["attempt"]["policy"]
            readings = [] if policy == analysis.T else [dict(index=i, response=[1]+[0]*62+[1]) for i in range(3 if policy == analysis.M else 1)]
            return dict(reconstruction_category=None if policy == analysis.T else "C", source_record=dict(
                downstream=dict(admission="authorized"), retrieval_outcome="success" if policy == analysis.T else None,
                readings=readings, effective_response=None if policy == analysis.T else [1]+[0]*62+[1]),
                protocol=dict(verification_outcomes=["verified"], establishment=dict(session_active=True),
                    window=dict(decision="accept"), release_count=1, release_attempts=1, release_completions=1,
                    authorized_release_count=1, handshake=[], callbacks={k:dict(invocations=1,completions=1)
                        for k in ("preprocessing", "motion", "anomaly")}, trained_inference_calls=0, timing=[]))
        from pathlib import Path
        with patch.object(prod, "inspect_segments", return_value=iter([(Path("fixture-root"), bindings, None, None)])), \
             patch.object(prod, "read", side_effect=record), patch.object(prod.execution, "validate_protocol"):
            result = reporting.collect(bundle)
        rows = reporting.descriptive(result)
        for row in rows:
            if row["policy"] == analysis.T:
                self.assertIsNone(row["raw_ber"]["value"])
                self.assertIsNone(row["histograms"])
            else:
                self.assertEqual(row["raw_ber"]["value"], 1/63)
                self.assertEqual(row["first_reading_ber"]["value"], 1/63)
                self.assertEqual(row["effective_ber"]["value"], 1/63)
                self.assertEqual(row["histograms"]["raw_error_histogram"]["frequencies"][1], 1.)
            self.assertEqual(row["counts"]["recording_callbacks"], 3)
            self.assertIsNone(row["wrong_candidate_refusal"]["value"])

    def test_secondary_weighted_counts_use_same_draws_no_extra_rng(self):
        records = analysis.paired_records(fixture(groups=2))
        cells = [dict(device=r.device_id, condition="op_rho000", policy=analysis.T, n=2,
                      admission_success=i%3, session_success=i%2, retrieval_failure=i%2) for i, r in enumerate(records)]
        report = dict(device_cells=cells)
        observed = []
        def extra(weights):
            observed.append(None if weights is None else dict(weights))
            return reporting.secondary_estimands(report, weights)
        result = analysis.bootstrap(records, seed=919, resamples=7, additional_estimands=extra)
        expected_rng = Random(919)
        ids = sorted(r.device_id for r in records)
        self.assertIsNone(observed[0])
        for weights in observed[1:]:
            self.assertEqual(weights, Counter(ids[expected_rng.randrange(len(ids))] for _ in ids))
        self.assertEqual(result["performed_resamples"], 7)
        self.assertIn("session_failure:op_rho000:"+analysis.T, result["intervals"])
        empty = reporting.secondary_estimands(report, {d:0 for d in ids})
        self.assertTrue(all(v is None for v in empty.values()))

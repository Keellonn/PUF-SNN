"""Focused checks for artificial sizing; run inside nonreserved_guard only."""
import json
import unittest
from unittest.mock import patch

import characterize_shared_noise_resources_v1 as sizing


class CharacterizationTests(unittest.TestCase):
    def test_checkpoint_counts_match_explicit_segment_visits(self):
        for n, cap in ((18, 9), (180, 60), (108000, 512), (108000, 4096), (5, 8)):
            ends = []
            completed = 0
            while completed < n:
                completed += min(cap, n-completed)
                ends.append(completed)
            counts = sizing.checkpoint_counts(n, cap)
            self.assertEqual(counts["segments"], len(ends))
            self.assertEqual(counts["prefix_attempt_visits"], sum(ends))
            self.assertEqual(counts["incremental_attempt_visits"], n)
        self.assertEqual(sizing.checkpoint_counts(108000, 512)["prefix_attempt_visits"], 11451360)

    def test_invalid_counts_refused(self):
        for n, cap in ((0, 512), (108000, 0), (True, 3), (3, 1.5)):
            with self.assertRaises(ValueError):
                sizing.checkpoint_counts(n, cap)

    def test_streamed_encoding_count_is_exact(self):
        value = [{"fixture": "\u00e9", "v": [1, None, 0.5]}, {"x": True}]
        raw = json.dumps(value, sort_keys=True, separators=(",", ":"),
                         ensure_ascii=True, allow_nan=False).encode("ascii")
        self.assertEqual(sizing.encoded_size(value), len(raw))

    def test_artificial_metadata_and_outcomes_use_no_seed_or_measurement_rng(self):
        from puf_snn.experiments import shared_noise_final_plan_v1 as plan
        from puf_snn.experiments import shared_noise_final_reconciliation_v1 as recon
        from puf_snn.experiments import shared_noise_final_analysis_v1 as analysis
        from puf_snn.experiments import correlated_noise_v1 as noise
        with patch.object(noise, "derive_seed", side_effect=AssertionError("no-derived-seed")), \
                patch.object(noise, "Random", side_effect=AssertionError("no-measurement-rng")):
            bindings = tuple(sizing.fixture_bindings(plan, recon, noise, devices=1, trials=2))
            index = recon.ScheduleIndex(bindings)
            outcomes = tuple(sizing.fixture_outcomes(bindings, analysis))
            records = analysis.paired_records(outcomes)
        self.assertEqual((len(index.attempts), len(outcomes), len(records)), (36, 36, 1))
        self.assertFalse(index._final_checked)
        self.assertTrue(all(p.to_dict()["block"]["device_id"].startswith("fixture-") for p in bindings))
        self.assertEqual(records[0].cells[0].single_counts, records[0].cells[5].single_counts)
        self.assertEqual(records[0].cells[3].single_counts, records[0].cells[3].majority_counts)
        with self.assertRaises(ValueError):
            tuple(sizing.fixture_bindings(plan, recon, noise, devices=121))

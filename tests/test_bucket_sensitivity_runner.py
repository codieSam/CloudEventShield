
"""Tests for token-bucket capacity sensitivity experiments."""

import csv
import tempfile
import unittest
from pathlib import Path

from src.bucket_sensitivity_runner import (
    BUCKET_CAPACITIES,
    RANDOM_SEEDS,
    run_bucket_sensitivity,
    save_bucket_sensitivity,
)


class TestBucketSensitivityRunner(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        """Run all sensitivity scenarios once."""
        cls.rows = run_bucket_sensitivity()

    def test_experiment_settings(self):
        self.assertEqual(
            BUCKET_CAPACITIES,
            (5, 10, 20, 30, 50),
        )
        self.assertEqual(
            RANDOM_SEEDS,
            (42, 43, 44, 45, 46),
        )

    def test_total_experimental_runs(self):
        self.assertEqual(len(self.rows), 25)

    def test_all_scenarios_present(self):
        actual = {
            (row["bucket_capacity"], row["random_seed"])
            for row in self.rows
        }

        expected = {
            (capacity, seed)
            for capacity in BUCKET_CAPACITIES
            for seed in RANDOM_SEEDS
        }

        self.assertEqual(actual, expected)

    def test_configuration_settings(self):
        for row in self.rows:
            self.assertEqual(
                row["configuration"],
                "RateLimitedPriority",
            )
            self.assertEqual(row["flood_rate"], 80.0)
            self.assertEqual(row["attacker_sources"], 3)
            self.assertEqual(row["refill_rate"], 5.0)

    def test_metric_ranges(self):
        for row in self.rows:
            for field in (
                "critical_retention_pct",
                "legitimate_retention_pct",
                "flood_rate_limit_rejection_pct",
            ):
                self.assertGreaterEqual(row[field], 0.0)
                self.assertLessEqual(row[field], 100.0)

    def test_latency_metrics_present(self):
        required = (
            "critical_median_latency_ms",
            "critical_p95_latency_ms",
            "normal_median_latency_ms",
            "normal_p95_latency_ms",
        )

        for row in self.rows:
            for field in required:
                self.assertIn(field, row)

    def test_csv_export(self):
        sample_rows = [{
            "bucket_capacity": 10,
            "refill_rate": 5.0,
            "random_seed": 42,
            "critical_retention_pct": 100.0,
        }]

        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "bucket.csv"

            saved_path = save_bucket_sensitivity(
                sample_rows, path
            )

            self.assertEqual(saved_path, path)

            with path.open(
                newline="", encoding="utf-8"
            ) as file:
                saved_rows = list(csv.DictReader(file))

            self.assertEqual(len(saved_rows), 1)
            self.assertEqual(
                saved_rows[0]["bucket_capacity"], "10"
            )
            self.assertEqual(
                saved_rows[0]["critical_retention_pct"],
                "100.0",
            )

    def test_empty_export_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "empty.csv"

            with self.assertRaises(ValueError):
                save_bucket_sensitivity([], path)

    def test_reproducibility(self):
        repeated_rows = run_bucket_sensitivity()
        self.assertEqual(self.rows, repeated_rows)


if __name__ == "__main__":
    unittest.main()

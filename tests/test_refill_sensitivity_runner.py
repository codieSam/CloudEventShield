
"""Tests for token-bucket refill-rate sensitivity experiments."""

import csv
import tempfile
import unittest
from pathlib import Path

from src.refill_sensitivity_runner import (
    REFILL_RATES,
    RANDOM_SEEDS,
    run_refill_sensitivity,
    save_refill_sensitivity,
)


class TestRefillSensitivityRunner(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        """Run the experiment once for the test class."""
        cls.rows = run_refill_sensitivity()

    def test_experiment_settings(self):
        self.assertEqual(
            REFILL_RATES,
            (1.0, 2.0, 3.0, 5.0, 8.0, 10.0),
        )
        self.assertEqual(
            RANDOM_SEEDS,
            (42, 43, 44, 45, 46),
        )

    def test_total_experimental_runs(self):
        self.assertEqual(len(self.rows), 30)

    def test_all_scenarios_present(self):
        actual = {
            (row["refill_rate"], row["random_seed"])
            for row in self.rows
        }

        expected = {
            (rate, seed)
            for rate in REFILL_RATES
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
            self.assertEqual(row["bucket_capacity"], 10.0)

    def test_retention_percentages(self):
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
            "refill_rate": 5.0,
            "bucket_capacity": 10.0,
            "random_seed": 42,
            "critical_retention_pct": 100.0,
        }]

        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "refill.csv"

            saved_path = save_refill_sensitivity(
                sample_rows, path
            )

            self.assertEqual(saved_path, path)

            with path.open(
                newline="", encoding="utf-8"
            ) as file:
                saved_rows = list(csv.DictReader(file))

            self.assertEqual(len(saved_rows), 1)
            self.assertEqual(
                saved_rows[0]["refill_rate"], "5.0"
            )
            self.assertEqual(
                saved_rows[0]["critical_retention_pct"],
                "100.0",
            )

    def test_empty_export_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "empty.csv"

            with self.assertRaises(ValueError):
                save_refill_sensitivity([], path)

    def test_reproducibility(self):
        repeated_rows = run_refill_sensitivity()
        self.assertEqual(self.rows, repeated_rows)


if __name__ == "__main__":
    unittest.main()

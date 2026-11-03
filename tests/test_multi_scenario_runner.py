
"""Tests for CloudEventShield multi-scenario experiments."""

import csv
import tempfile
import unittest
from pathlib import Path

from src.multi_scenario_runner import (
    run_multi_scenario,
    save_multi_scenario_results,
)


class TestMultiScenarioRunner(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        # Use a small experiment for fast, repeatable testing.
        cls.rows = run_multi_scenario(
            flood_rates=(0, 10),
            random_seeds=(42, 43),
        )

    def test_expected_number_of_runs(self):
        self.assertEqual(len(self.rows), 12)

    def test_all_configurations_present(self):
        configurations = {
            row["configuration"] for row in self.rows
        }

        self.assertEqual(
            configurations,
            {"FIFO", "Priority", "RateLimitedPriority"},
        )

    def test_each_scenario_has_three_configurations(self):
        for flood_rate in (0, 10):
            for seed in (42, 43):
                matching = [
                    row for row in self.rows
                    if row["flood_rate"] == flood_rate
                    and row["random_seed"] == seed
                ]

                self.assertEqual(len(matching), 3)

    def test_expected_event_counts(self):
        for row in self.rows:
            expected = 720 + 60 * row["flood_rate"]

            self.assertEqual(
                row["total_events"],
                expected,
            )

    def test_processed_and_dropped_balance(self):
        for row in self.rows:
            self.assertEqual(
                row["processed_events"] + row["dropped_events"],
                row["total_events"],
            )

    def test_metric_ranges(self):
        percentage_fields = (
            "event_loss_rate_pct",
            "critical_retention_pct",
            "legitimate_retention_pct",
            "legitimate_rate_limit_rejection_pct",
            "flood_rate_limit_rejection_pct",
        )

        for row in self.rows:
            for field in percentage_fields:
                with self.subTest(
                    configuration=row["configuration"],
                    field=field,
                ):
                    self.assertGreaterEqual(row[field], 0)
                    self.assertLessEqual(row[field], 100)

    def test_csv_export(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "test_metrics.csv"

            save_multi_scenario_results(self.rows, path)

            self.assertTrue(path.exists())

            with path.open(
                newline="",
                encoding="utf-8",
            ) as file:
                saved = list(csv.DictReader(file))

            self.assertEqual(len(saved), 12)
            self.assertIn("critical_retention_pct", saved[0])
            self.assertIn("flood_rate", saved[0])
            self.assertIn("random_seed", saved[0])

    def test_empty_results_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "empty.csv"

            with self.assertRaises(ValueError):
                save_multi_scenario_results([], path)


if __name__ == "__main__":
    unittest.main()

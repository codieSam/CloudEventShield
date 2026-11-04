
"""Tests for attacker-source sensitivity experiments."""

import csv
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from src.attacker_sensitivity_runner import (
    ATTACKER_COUNTS,
    RANDOM_SEEDS,
    run_attacker_sensitivity,
    save_attacker_sensitivity,
)


class TestAttackerSensitivityRunner(unittest.TestCase):

    def test_experiment_counts(self):
        self.assertEqual(
            ATTACKER_COUNTS,
            (1, 3, 5, 10, 20, 40),
        )
        self.assertEqual(
            RANDOM_SEEDS,
            (42, 43, 44, 45, 46),
        )

    def test_run_count(self):
        rows = run_attacker_sensitivity()
        self.assertEqual(len(rows), 30)

    def test_all_scenarios_present(self):
        rows = run_attacker_sensitivity()

        scenarios = {
            (row["attacker_sources"], row["random_seed"])
            for row in rows
        }

        expected = {
            (count, seed)
            for count in ATTACKER_COUNTS
            for seed in RANDOM_SEEDS
        }

        self.assertEqual(scenarios, expected)

    def test_configuration_and_flood_rate(self):
        rows = run_attacker_sensitivity()

        for row in rows:
            self.assertEqual(
                row["configuration"],
                "RateLimitedPriority",
            )
            self.assertEqual(row["flood_rate"], 80.0)

    def test_retention_is_valid_percentage(self):
        rows = run_attacker_sensitivity()

        for row in rows:
            self.assertGreaterEqual(
                row["critical_retention_pct"], 0.0
            )
            self.assertLessEqual(
                row["critical_retention_pct"], 100.0
            )

    def test_csv_export(self):
        sample_rows = [{
            "attacker_sources": 3,
            "random_seed": 42,
            "flood_rate": 80.0,
            "configuration": "RateLimitedPriority",
            "critical_retention_pct": 100.0,
        }]

        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "sensitivity.csv"

            save_attacker_sensitivity(sample_rows, path)

            with path.open(
                newline="", encoding="utf-8"
            ) as file:
                saved_rows = list(csv.DictReader(file))

            self.assertEqual(len(saved_rows), 1)
            self.assertEqual(
                saved_rows[0]["attacker_sources"], "3"
            )
            self.assertEqual(
                saved_rows[0]["critical_retention_pct"], "100.0"
            )

    def test_empty_csv_export_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "empty.csv"

            with self.assertRaises(ValueError):
                save_attacker_sensitivity([], path)

    def test_reproducibility(self):
        first = run_attacker_sensitivity()
        second = run_attacker_sensitivity()

        self.assertEqual(first, second)


if __name__ == "__main__":
    unittest.main()

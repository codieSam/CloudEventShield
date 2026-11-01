
"""Tests for the CloudEventShield comparative experiment runner."""
import csv
import tempfile
from pathlib import Path

from src.experiment_runner import save_comparison_metrics
import unittest

from src.experiment_runner import run_experiment
from src.workload_config import WorkloadConfig
from src.processor_config import ProcessorConfig
from src.token_bucket import TokenBucketConfig


class TestExperimentRunner(unittest.TestCase):

    def setUp(self):
        self.workload = WorkloadConfig(
            random_seed=42,
            duration_seconds=2,
            normal_rate=5.0,
            critical_rate=2.0,
            flood_rate=10.0,
            legitimate_sources=5,
            attacker_sources=2,
        )

        self.processor = ProcessorConfig(
            queue_capacity=5,
            processing_time_ms=20.0,
        )

        self.bucket = TokenBucketConfig(
            refill_rate=5.0,
            bucket_capacity=10.0,
        )

    def run_small_experiment(self):
        return run_experiment(
            self.workload,
            self.processor,
            self.bucket,
        )

    def test_all_three_configurations_exist(self):
        _, results = self.run_small_experiment()

        self.assertEqual(
            set(results),
            {"FIFO", "Priority", "RateLimitedPriority"},
        )

    def test_expected_event_count(self):
        events, _ = self.run_small_experiment()

        self.assertEqual(len(events), 34)

    def test_every_event_has_one_result(self):
        events, configurations = self.run_small_experiment()

        expected_ids = {
            str(event["event_id"]) for event in events
        }

        for name, results in configurations.items():
            with self.subTest(configuration=name):
                self.assertEqual(len(results), len(events))

                actual_ids = {
                    str(row["event_id"]) for row in results
                }

                self.assertEqual(actual_ids, expected_ids)

    def test_results_have_valid_status(self):
        _, configurations = self.run_small_experiment()

        for name, results in configurations.items():
            with self.subTest(configuration=name):
                self.assertTrue(
                    all(
                        row["status"] in {"processed", "dropped"}
                        for row in results
                    )
                )

    def test_reproducible_experiment(self):
        events_a, results_a = self.run_small_experiment()
        events_b, results_b = self.run_small_experiment()

        self.assertEqual(events_a, events_b)
        self.assertEqual(results_a, results_b)

    def test_configuration_c_tracks_rate_limits(self):
        _, configurations = self.run_small_experiment()

        results = configurations["RateLimitedPriority"]

        self.assertTrue(
            all(
                row["drop_reason"] in {
                    "",
                    "rate_limit",
                    "queue_overflow",
                }
                for row in results
            )
        )

    def test_comparison_metrics_csv_export(self):
        """All configurations must appear in the metrics CSV."""
        _, configurations = self.run_small_experiment()

        with tempfile.TemporaryDirectory() as temporary_dir:
            comparison = save_comparison_metrics(
                configurations,
                self.workload.duration_seconds,
                output_dir=temporary_dir,
            )

            output_path = (
                Path(temporary_dir) / "comparison_metrics.csv"
            )

            self.assertTrue(output_path.exists())
            self.assertEqual(len(comparison), 3)

            with output_path.open(
                newline="",
                encoding="utf-8",
            ) as file:
                rows = list(csv.DictReader(file))

            self.assertEqual(len(rows), 3)

            self.assertEqual(
                {row["configuration"] for row in rows},
                {"FIFO", "Priority", "RateLimitedPriority"},
            )

            for row in rows:
                self.assertIn("critical_retention_pct", row)
                self.assertIn("legitimate_retention_pct", row)
                self.assertIn("p95_latency_ms", row)
                self.assertIn(
                    "throughput_events_per_second", row
                )


if __name__ == "__main__":
    unittest.main()

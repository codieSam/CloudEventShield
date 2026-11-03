
"""Unit tests for CloudEventShield evaluation metrics."""

import unittest

from src.evaluation_metrics import (
    calculate_metrics,
    percentage,
    percentile,
)


def make_result(
    event_id,
    ground_truth,
    status="processed",
    drop_reason="",
    latency_ms=20.0,
):
    """Create an event-level result for metric testing."""
    return {
        "event_id": str(event_id),
        "ground_truth": ground_truth,
        "status": status,
        "drop_reason": drop_reason,
        "latency_ms": latency_ms if status == "processed" else "",
    }


class TestEvaluationMetrics(unittest.TestCase):

    def setUp(self):
        self.results = [
            make_result(1, "critical", latency_ms=20),
            make_result(2, "critical", latency_ms=40),
            make_result(3, "critical", "dropped", "queue_overflow"),
            make_result(4, "normal", latency_ms=60),
            make_result(5, "normal", "dropped", "rate_limit"),
            make_result(6, "flood", latency_ms=80),
            make_result(7, "flood", "dropped", "rate_limit"),
            make_result(8, "flood", "dropped", "rate_limit"),
        ]

    def test_percentage(self):
        self.assertEqual(percentage(2, 4), 50.0)

    def test_percentage_zero_denominator(self):
        self.assertEqual(percentage(0, 0), 0.0)

    def test_percentile(self):
        self.assertEqual(
            percentile([10, 20, 30, 40, 50], 50),
            30,
        )

    def test_percentile_empty(self):
        self.assertIsNone(percentile([], 95))

    def test_total_processed_and_dropped(self):
        metrics = calculate_metrics(self.results, 2)

        self.assertEqual(metrics["total_events"], 8)
        self.assertEqual(metrics["processed_events"], 4)
        self.assertEqual(metrics["dropped_events"], 4)

    def test_event_loss_rate(self):
        metrics = calculate_metrics(self.results, 2)

        self.assertEqual(metrics["event_loss_rate_pct"], 50.0)

    def test_critical_retention(self):
        metrics = calculate_metrics(self.results, 2)

        self.assertAlmostEqual(
            metrics["critical_retention_pct"],
            66.6666666667,
        )

    def test_legitimate_retention(self):
        metrics = calculate_metrics(self.results, 2)

        self.assertEqual(
            metrics["legitimate_retention_pct"],
            60.0,
        )

    def test_legitimate_rate_limit_rejection(self):
        metrics = calculate_metrics(self.results, 2)

        self.assertEqual(
            metrics["legitimate_rate_limit_rejection_pct"],
            20.0,
        )

    def test_flood_rate_limit_rejection(self):
        metrics = calculate_metrics(self.results, 2)

        self.assertAlmostEqual(
            metrics["flood_rate_limit_rejection_pct"],
            66.6666666667,
        )

    def test_drop_reasons(self):
        metrics = calculate_metrics(self.results, 2)

        self.assertEqual(metrics["rate_limit_rejections"], 3)
        self.assertEqual(metrics["queue_overflow_drops"], 1)

    def test_latency_statistics(self):
        metrics = calculate_metrics(self.results, 2)

        self.assertEqual(metrics["median_latency_ms"], 50.0)
        self.assertAlmostEqual(metrics["p95_latency_ms"], 77.0)

    def test_throughput(self):
        metrics = calculate_metrics(self.results, 2)

        self.assertEqual(
            metrics["throughput_events_per_second"],
            2.0,
        )

    def test_empty_results(self):
        metrics = calculate_metrics([], 2)

        self.assertEqual(metrics["total_events"], 0)
        self.assertEqual(metrics["critical_retention_pct"], 0.0)
        self.assertIsNone(metrics["median_latency_ms"])
        self.assertIsNone(metrics["p95_latency_ms"])

    def test_invalid_duration(self):
        with self.assertRaises(ValueError):
            calculate_metrics(self.results, 0)

            
    def test_critical_latency_metrics(self):
        """Critical latency must exclude dropped critical events."""
        metrics = calculate_metrics(self.results, 2)

        self.assertEqual(
            metrics["critical_median_latency_ms"],
            30.0,
        )
        self.assertAlmostEqual(
            metrics["critical_p95_latency_ms"],
            39.0,
        )

    def test_normal_latency_metrics(self):
        """Normal latency must exclude rejected normal events."""
        metrics = calculate_metrics(self.results, 2)

        self.assertEqual(
            metrics["normal_median_latency_ms"],
            60.0,
        )
        self.assertEqual(
            metrics["normal_p95_latency_ms"],
            60.0,
        )

    def test_empty_critical_latency(self):
        """No processed critical events means no latency statistic."""
        results = [
            make_result(
                1, "critical", "dropped", "queue_overflow"
            ),
            make_result(
                2, "normal", latency_ms=20
            ),
        ]

        metrics = calculate_metrics(results, 2)

        self.assertIsNone(
            metrics["critical_median_latency_ms"]
        )
        self.assertIsNone(
            metrics["critical_p95_latency_ms"]
        )

    def test_empty_normal_latency(self):
        """No processed normal events means no normal latency."""
        results = [
            make_result(
                1, "normal", "dropped", "rate_limit"
            ),
            make_result(
                2, "critical", latency_ms=20
            ),
        ]

        metrics = calculate_metrics(results, 2)

        self.assertIsNone(
            metrics["normal_median_latency_ms"]
        )
        self.assertIsNone(
            metrics["normal_p95_latency_ms"]
        )



if __name__ == "__main__":
    unittest.main()

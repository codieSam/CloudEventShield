
"""Integration tests for CloudEventShield Configuration C."""

import unittest
from datetime import datetime, timedelta, timezone

from src.processor_config import ProcessorConfig
from src.token_bucket import TokenBucketConfig
from src.rate_limited_processor import process_rate_limited


def make_event(
    event_id,
    arrival_ms,
    source_id="source_1",
    event_type="login_success",
    ground_truth="normal",
):
    """Create a controlled synthetic security event."""
    origin = datetime(2026, 1, 1, tzinfo=timezone.utc)

    return {
        "event_id": event_id,
        "source_id": source_id,
        "timestamp": (
            origin + timedelta(milliseconds=arrival_ms)
        ).isoformat(),
        "event_type": event_type,
        "ground_truth": ground_truth,
    }


class TestRateLimitedProcessor(unittest.TestCase):

    def setUp(self):
        self.processor_config = ProcessorConfig(
            queue_capacity=3,
            processing_time_ms=20,
        )
        self.bucket_config = TokenBucketConfig(
            refill_rate=1.0,
            bucket_capacity=2.0,
        )

    def run_processor(self, events):
        return process_rate_limited(
            events,
            self.processor_config,
            self.bucket_config,
        )

    def test_empty_input(self):
        self.assertEqual(self.run_processor([]), [])

    def test_single_event(self):
        results = self.run_processor([make_event(1, 0)])

        self.assertEqual(results[0]["status"], "processed")
        self.assertEqual(results[0]["latency_ms"], 20.0)

    def test_rate_limit_rejection(self):
        events = [
            make_event(1, 0),
            make_event(2, 0),
            make_event(3, 0),
        ]

        results = self.run_processor(events)

        self.assertEqual(
            [r["status"] for r in results],
            ["processed", "processed", "dropped"],
        )

        self.assertEqual(
            results[2]["drop_reason"],
            "rate_limit",
        )

    def test_independent_source_buckets(self):
        events = [
            make_event(1, 0, "source_1"),
            make_event(2, 0, "source_1"),
            make_event(3, 0, "source_1"),
            make_event(4, 0, "source_2"),
        ]

        results = self.run_processor(events)

        self.assertEqual(results[2]["drop_reason"], "rate_limit")
        self.assertEqual(results[3]["status"], "processed")

    def test_token_refill(self):
        events = [
            make_event(1, 0),
            make_event(2, 0),
            make_event(3, 1000),
        ]

        results = self.run_processor(events)

        self.assertTrue(
            all(r["status"] == "processed" for r in results)
        )

    def test_priority_scheduling(self):
        events = [
            make_event(1, 0, "source_1", "login_success"),
            make_event(2, 1, "source_2", "file_access"),
            make_event(
                3, 2, "source_3",
                "privilege_escalation", "critical"
            ),
        ]

        results = self.run_processor(events)
        by_id = {int(r["event_id"]): r for r in results}

        self.assertLess(
            by_id[3]["completion_time"],
            by_id[2]["completion_time"],
        )

    def test_queue_overflow(self):
        config = ProcessorConfig(
            queue_capacity=1,
            processing_time_ms=20,
        )

        events = [
            make_event(1, 0, "source_1"),
            make_event(2, 1, "source_2"),
            make_event(3, 2, "source_3"),
        ]

        results = process_rate_limited(
            events,
            config,
            self.bucket_config,
        )

        self.assertEqual(
            results[2]["drop_reason"],
            "queue_overflow",
        )

    def test_ground_truth_not_used_for_admission(self):
        events = [
            make_event(1, 0, "source_1", "privilege_escalation", "critical"),
            make_event(2, 0, "source_1", "privilege_escalation", "flood"),
            make_event(3, 0, "source_1", "privilege_escalation", "critical"),
        ]

        results = self.run_processor(events)

        self.assertEqual(
            [r["status"] for r in results],
            ["processed", "processed", "dropped"],
        )

    def test_one_result_per_event(self):
        events = [
            make_event(i, i, f"source_{i}")
            for i in range(1, 11)
        ]

        results = self.run_processor(events)

        self.assertEqual(len(results), len(events))
        self.assertEqual(
            {int(r["event_id"]) for r in results},
            set(range(1, 11)),
        )

    def test_invalid_processor_configuration(self):
        with self.assertRaises(ValueError):
            process_rate_limited(
                [make_event(1, 0)],
                ProcessorConfig(queue_capacity=0),
                self.bucket_config,
            )

    def test_invalid_bucket_configuration(self):
        with self.assertRaises(ValueError):
            process_rate_limited(
                [make_event(1, 0)],
                self.processor_config,
                TokenBucketConfig(refill_rate=0),
            )


if __name__ == "__main__":
    unittest.main()

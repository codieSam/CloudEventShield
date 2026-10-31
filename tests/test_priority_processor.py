
"""Unit tests for CloudEventShield priority-aware processing."""

import unittest
from datetime import datetime, timedelta, timezone

from src.priority_classifier import EventPriority, classify_priority
from src.priority_processor import process_priority
from src.processor_config import ProcessorConfig


def make_event(event_id, arrival_ms, event_type="login_success",
               ground_truth="normal"):
    """Create a synthetic event for testing."""
    start = datetime(2026, 1, 1, tzinfo=timezone.utc)

    return {
        "event_id": event_id,
        "source_id": f"source_{event_id}",
        "timestamp": (
            start + timedelta(milliseconds=arrival_ms)
        ).isoformat(),
        "event_type": event_type,
        "ground_truth": ground_truth,
    }


class TestPriorityProcessor(unittest.TestCase):

    def test_empty_input(self):
        self.assertEqual(process_priority([]), [])

    def test_single_event(self):
        results = process_priority([make_event(1, 0)])

        self.assertEqual(len(results), 1)
        self.assertEqual(results[0]["status"], "processed")
        self.assertEqual(results[0]["latency_ms"], 20.0)

    def test_high_priority_classification(self):
        event = make_event(
            1, 0, "privilege_escalation"
        )

        self.assertEqual(
            classify_priority(event),
            EventPriority.HIGH,
        )

    def test_low_priority_classification(self):
        event = make_event(1, 0, "login_success")

        self.assertEqual(
            classify_priority(event),
            EventPriority.LOW,
        )

    def test_unknown_event_type_rejected(self):
        event = make_event(1, 0, "unknown_event")

        with self.assertRaises(ValueError):
            classify_priority(event)

    def test_ground_truth_not_used_for_priority(self):
        """Priority must depend on observable event type only."""
        legitimate = make_event(
            1, 0, "privilege_escalation", "critical"
        )
        adversarial = make_event(
            2, 0, "privilege_escalation", "flood"
        )

        self.assertEqual(
            classify_priority(legitimate),
            classify_priority(adversarial),
        )

    def test_high_priority_overtakes_low_priority(self):
        """High-priority waiting events must be served first."""
        config = ProcessorConfig(
            queue_capacity=3,
            processing_time_ms=20,
        )

        events = [
            make_event(1, 0, "login_success"),
            make_event(2, 1, "file_access"),
            make_event(3, 2, "privilege_escalation"),
        ]

        results = process_priority(events, config)
        by_id = {int(row["event_id"]): row for row in results}

        self.assertTrue(
            all(row["status"] == "processed" for row in results)
        )

        # Event 1 is already processing and is not interrupted.
        self.assertLess(
            by_id[1]["completion_time"],
            by_id[3]["completion_time"],
        )

        # Event 3 overtakes the low-priority waiting event 2.
        self.assertLess(
            by_id[3]["completion_time"],
            by_id[2]["completion_time"],
        )

    def test_fifo_order_within_same_priority(self):
        config = ProcessorConfig(
            queue_capacity=3,
            processing_time_ms=20,
        )

        events = [
            make_event(1, 0),
            make_event(2, 1, "privilege_escalation"),
            make_event(3, 2, "multiple_failed_logins"),
        ]

        results = process_priority(events, config)
        by_id = {int(row["event_id"]): row for row in results}

        self.assertLess(
            by_id[2]["completion_time"],
            by_id[3]["completion_time"],
        )

    def test_queue_overflow(self):
        config = ProcessorConfig(
            queue_capacity=1,
            processing_time_ms=20,
        )

        events = [
            make_event(1, 0),
            make_event(2, 1),
            make_event(3, 2, "privilege_escalation"),
        ]

        results = process_priority(events, config)

        self.assertEqual(
            [row["status"] for row in results],
            ["processed", "processed", "dropped"],
        )

        self.assertEqual(
            results[2]["drop_reason"],
            "queue_overflow",
        )

    def test_invalid_configuration(self):
        with self.assertRaises(ValueError):
            process_priority(
                [make_event(1, 0)],
                ProcessorConfig(queue_capacity=0),
            )


if __name__ == "__main__":
    unittest.main()

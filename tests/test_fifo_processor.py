
"""Tests for CloudEventShield FIFO processing."""

import unittest
from datetime import datetime, timedelta, timezone

from src.fifo_processor import process_fifo
from src.processor_config import ProcessorConfig


def make_event(event_id, arrival_ms, category="normal"):
    """Create a synthetic event for testing."""
    start = datetime(2026, 1, 1, tzinfo=timezone.utc)

    return {
        "event_id": event_id,
        "source_id": f"source_{event_id}",
        "timestamp": (
            start + timedelta(milliseconds=arrival_ms)
        ).isoformat(),
        "event_type": "login_success",
        "ground_truth": category,
    }


class TestFIFOProcessor(unittest.TestCase):

    def test_empty_input(self):
        results = process_fifo([])
        self.assertEqual(results, [])

    def test_single_event(self):
        events = [make_event(1, 0)]
        results = process_fifo(events)

        self.assertEqual(len(results), 1)
        self.assertEqual(results[0]["status"], "processed")
        self.assertEqual(results[0]["latency_ms"], 20.0)

    def test_all_events_processed_with_sufficient_spacing(self):
        events = [
            make_event(1, 0),
            make_event(2, 30),
            make_event(3, 60),
        ]

        results = process_fifo(events)

        self.assertTrue(
            all(row["status"] == "processed" for row in results)
        )

    def test_queue_overflow(self):
        config = ProcessorConfig(
            queue_capacity=1,
            processing_time_ms=20,
        )

        events = [
            make_event(1, 0),
            make_event(2, 1),
            make_event(3, 2),
        ]

        results = process_fifo(events, config)

        self.assertEqual(
            [row["status"] for row in results],
            ["processed", "processed", "dropped"],
        )

        self.assertEqual(
            results[2]["drop_reason"],
            "queue_overflow",
        )

    def test_fifo_processing_order(self):
        config = ProcessorConfig(
            queue_capacity=3,
            processing_time_ms=20,
        )

        events = [
            make_event(1, 0),
            make_event(2, 1),
            make_event(3, 2),
        ]

        results = process_fifo(events, config)

        completions = [
            row["completion_time"]
            for row in results
            if row["status"] == "processed"
        ]

        self.assertEqual(completions, sorted(completions))

    def test_critical_event_is_not_prioritised(self):
        config = ProcessorConfig(
            queue_capacity=1,
            processing_time_ms=20,
        )

        events = [
            make_event(1, 0, "normal"),
            make_event(2, 1, "normal"),
            make_event(3, 2, "critical"),
        ]

        results = process_fifo(events, config)

        self.assertEqual(results[2]["status"], "dropped")

    def test_events_at_completion_boundary(self):
        """Waiting events must be served before new arrivals."""
        config = ProcessorConfig(
            queue_capacity=1,
            processing_time_ms=20,
        )

        events = [
            make_event(1, 0),
            make_event(2, 1),
            make_event(3, 20),
        ]

        results = process_fifo(events, config)

        self.assertEqual(results[1]["status"], "processed")
        self.assertEqual(results[2]["status"], "processed")

        # Event 2 was already waiting and must start at 20 ms.
        self.assertEqual(
            results[1]["latency_ms"],
            39.0,
        )

        # Event 3 waits until event 2 finishes at 40 ms.
        self.assertEqual(
            results[2]["latency_ms"],
            40.0,
        )
        
    def test_queue_full_while_processor_busy(self):
        """An arrival must be dropped if all waiting slots are occupied."""
        config = ProcessorConfig(
            queue_capacity=1,
            processing_time_ms=20,
        )

        events = [
            make_event(1, 0),
            make_event(2, 1),
            make_event(3, 10),
            make_event(4, 20),
        ]

        results = process_fifo(events, config)

        self.assertEqual(
            [row["status"] for row in results],
            ["processed", "processed", "dropped", "processed"],
        )

        self.assertEqual(
            results[2]["drop_reason"],
            "queue_overflow",
        )


    def test_invalid_configuration(self):
        events = [make_event(1, 0)]

        with self.assertRaises(ValueError):
            process_fifo(
                events,
                ProcessorConfig(queue_capacity=0),
            )


if __name__ == "__main__":
    unittest.main()

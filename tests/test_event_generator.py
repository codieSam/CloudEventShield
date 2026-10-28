
"""Unit tests for the CloudEventShield event generator."""

import unittest
from collections import Counter
from datetime import datetime
from pathlib import Path
from tempfile import TemporaryDirectory

from src.event_generator import generate_events, save_events
from src.workload_config import WorkloadConfig


class TestEventGenerator(unittest.TestCase):

    def setUp(self):
        self.config = WorkloadConfig()
        self.events = generate_events(self.config)

    def test_total_event_count(self):
        """Verify the total number of generated events."""
        self.assertEqual(len(self.events), 3120)

    def test_event_category_counts(self):
        """Verify the number of events in each category."""
        counts = Counter(
            event["ground_truth"] for event in self.events
        )

        self.assertEqual(counts["normal"], 600)
        self.assertEqual(counts["critical"], 120)
        self.assertEqual(counts["flood"], 2400)

    def test_unique_event_ids(self):
        """Verify that event identifiers are unique."""
        event_ids = [event["event_id"] for event in self.events]

        self.assertEqual(len(event_ids), len(set(event_ids)))
        self.assertEqual(event_ids, list(range(1, 3121)))

    def test_event_schema(self):
        """Verify that every event contains the required fields."""
        required_fields = {
            "event_id",
            "source_id",
            "timestamp",
            "event_type",
            "ground_truth",
        }

        for event in self.events:
            self.assertEqual(set(event.keys()), required_fields)

    def test_chronological_order(self):
        """Verify that events are ordered by arrival time."""
        timestamps = [
            datetime.fromisoformat(event["timestamp"])
            for event in self.events
        ]

        self.assertEqual(timestamps, sorted(timestamps))
        self.assertTrue(all(ts.utcoffset() is not None for ts in timestamps))

    def test_reproducibility(self):
        """Verify that identical configurations produce identical events."""
        first_run = generate_events(self.config)
        second_run = generate_events(self.config)

        self.assertEqual(first_run, second_run)

    def test_different_random_seeds(self):
        """Verify that changing the seed changes the workload."""
        first_run = generate_events(WorkloadConfig(random_seed=42))
        second_run = generate_events(WorkloadConfig(random_seed=99))

        self.assertNotEqual(first_run, second_run)

    def test_zero_flood_rate(self):
        """Verify that flooding can be disabled."""
        config = WorkloadConfig(flood_rate=0)
        events = generate_events(config)

        self.assertEqual(len(events), 720)
        self.assertFalse(
            any(event["ground_truth"] == "flood" for event in events)
        )

    def test_negative_rate_rejected(self):
        """Verify that invalid workload rates are rejected."""
        config = WorkloadConfig(flood_rate=-1)

        with self.assertRaises(ValueError):
            generate_events(config)

    def test_csv_export(self):
        """Verify that generated events can be saved to CSV."""
        with TemporaryDirectory() as directory:
            output = Path(directory) / "events.csv"
            save_events(self.events, output)

            self.assertTrue(output.exists())

            with output.open(encoding="utf-8") as file:
                self.assertEqual(sum(1 for _ in file), 3121)


if __name__ == "__main__":
    unittest.main()

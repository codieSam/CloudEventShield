
"""Deterministic FIFO event-processing simulation for CloudEventShield."""

import csv
import heapq
from collections import Counter, deque
from datetime import datetime
from pathlib import Path

try:
    from .processor_config import ProcessorConfig
except ImportError:
    from processor_config import ProcessorConfig


INPUT_FILE = Path("data/security_events.csv")
OUTPUT_FILE = Path("results/fifo_event_results.csv")

FIELDNAMES = [
    "event_id",
    "source_id",
    "event_type",
    "ground_truth",
    "arrival_time",
    "start_time",
    "completion_time",
    "latency_ms",
    "status",
    "drop_reason",
]


def load_events(path=INPUT_FILE):
    """Load timestamped security events from CSV."""
    with Path(path).open(newline="", encoding="utf-8") as file:
        events = list(csv.DictReader(file))

    events.sort(
        key=lambda event: (
            datetime.fromisoformat(event["timestamp"]),
            int(event["event_id"]),
        )
    )
    return events


def process_fifo(events, config=None):
    """Simulate a single processor with a bounded FIFO waiting queue."""
    config = config or ProcessorConfig()
    config.validate()

    if not events:
        return []

    ordered_events = sorted(
        events,
        key=lambda event: (
            datetime.fromisoformat(event["timestamp"]),
            int(event["event_id"]),
        ),
    )

    origin = datetime.fromisoformat(ordered_events[0]["timestamp"])
    processing_seconds = config.processing_time_ms / 1000.0

    waiting = deque()
    results = []
    next_available = 0.0

    def make_result(event, arrival, start=None, completion=None,
                    status="processed", drop_reason=""):
        return {
            "event_id": event["event_id"],
            "source_id": event["source_id"],
            "event_type": event["event_type"],
            "ground_truth": event["ground_truth"],
            "arrival_time": event["timestamp"],
            "start_time": (
                (origin_timestamp(start)).isoformat()
                if start is not None else ""
            ),
            "completion_time": (
                (origin_timestamp(completion)).isoformat()
                if completion is not None else ""
            ),
            "latency_ms": (
                round((completion - arrival) * 1000, 6)
                if completion is not None else ""
            ),
            "status": status,
            "drop_reason": drop_reason,
        }

    from datetime import timedelta

    def origin_timestamp(seconds):
        return origin + timedelta(seconds=seconds)

    def start_next():
        """Start the next waiting event when the processor is available."""
        nonlocal next_available

        if not waiting:
            return

        event, arrival = waiting.popleft()
        start = max(arrival, next_available)
        completion = start + processing_seconds
        next_available = completion
        results.append(make_result(event, arrival, start, completion))

    for event in ordered_events:
        arrival = (
            datetime.fromisoformat(event["timestamp"]) - origin
        ).total_seconds()

        # Complete all work that finishes before or at this arrival.
        while waiting and next_available <= arrival:
            start_next()

        # If the processor has become idle, this event can start now.
        if not waiting and next_available <= arrival:
            start = arrival
            completion = start + processing_seconds
            next_available = completion
            results.append(make_result(event, arrival, start, completion))

        elif len(waiting) < config.queue_capacity:
            waiting.append((event, arrival))

        else:
            results.append(
                make_result(
                    event,
                    arrival,
                    status="dropped",
                    drop_reason="queue_overflow",
                )
            )

    # Drain the queue after the final arrival.
    while waiting:
        start_next()

    return sorted(results, key=lambda row: int(row["event_id"]))


def save_results(results, path=OUTPUT_FILE):
    """Save event-level processing outcomes."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)

    with path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=FIELDNAMES)
        writer.writeheader()
        writer.writerows(results)


def print_summary(results):
    """Print a preliminary FIFO performance summary."""
    counts = Counter(row["status"] for row in results)

    critical = [
        row for row in results
        if row["ground_truth"] == "critical"
    ]
    retained = sum(
        row["status"] == "processed" for row in critical
    )

    retention = (
        100 * retained / len(critical) if critical else 0.0
    )

    print("CloudEventShield — FIFO Baseline")
    print(f"Total events: {len(results)}")
    print(f"Processed events: {counts['processed']}")
    print(f"Dropped events: {counts['dropped']}")
    print(f"Legitimate critical-event retention: {retention:.2f}%")


if __name__ == "__main__":
    events = load_events()
    results = process_fifo(events)
    save_results(results)
    print_summary(results)
    print(f"Results saved to: {OUTPUT_FILE}")

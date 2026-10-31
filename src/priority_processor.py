
"""Deterministic priority-aware event-processing simulation."""

import csv
import heapq
from datetime import datetime, timedelta
from pathlib import Path

try:
    from .processor_config import ProcessorConfig
    from .priority_classifier import classify_priority
except ImportError:
    from processor_config import ProcessorConfig
    from priority_classifier import classify_priority


INPUT_FILE = Path("data/security_events.csv")
OUTPUT_FILE = Path("results/priority_event_results.csv")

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
    """Load events in chronological order."""
    with Path(path).open(newline="", encoding="utf-8") as file:
        events = list(csv.DictReader(file))

    return sorted(
        events,
        key=lambda event: (
            datetime.fromisoformat(event["timestamp"]),
            int(event["event_id"]),
        ),
    )


def process_priority(events, config=None):
    """Simulate non-preemptive priority scheduling with a bounded queue."""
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

    waiting = []
    results = []
    next_available = 0.0
    sequence = 0

    def make_result(
        event,
        arrival,
        start=None,
        completion=None,
        status="processed",
        drop_reason="",
    ):
        return {
            "event_id": event["event_id"],
            "source_id": event["source_id"],
            "event_type": event["event_type"],
            "ground_truth": event["ground_truth"],
            "arrival_time": event["timestamp"],
            "start_time": (
                (origin + timedelta(seconds=start)).isoformat()
                if start is not None else ""
            ),
            "completion_time": (
                (origin + timedelta(seconds=completion)).isoformat()
                if completion is not None else ""
            ),
            "latency_ms": (
                round((completion - arrival) * 1000, 6)
                if completion is not None else ""
            ),
            "status": status,
            "drop_reason": drop_reason,
        }

    def start_next():
        """Start the highest-priority waiting event."""
        nonlocal next_available

        if not waiting:
            return

        _, _, event, arrival = heapq.heappop(waiting)
        start = max(arrival, next_available)
        completion = start + processing_seconds
        next_available = completion

        results.append(
            make_result(event, arrival, start, completion)
        )

    for event in ordered_events:
        arrival = (
            datetime.fromisoformat(event["timestamp"]) - origin
        ).total_seconds()

        # Process waiting events whose service starts by this arrival.
        while waiting and next_available <= arrival:
            start_next()

        if not waiting and next_available <= arrival:
            start = arrival
            completion = start + processing_seconds
            next_available = completion
            results.append(
                make_result(event, arrival, start, completion)
            )

        elif len(waiting) < config.queue_capacity:
            priority = classify_priority(event)

            heapq.heappush(
                waiting,
                (priority, sequence, event, arrival),
            )
            sequence += 1

        else:
            results.append(
                make_result(
                    event,
                    arrival,
                    status="dropped",
                    drop_reason="queue_overflow",
                )
            )

    # Finish processing admitted events after the final arrival.
    while waiting:
        start_next()

    return sorted(results, key=lambda row: int(row["event_id"]))


def save_results(results, path=OUTPUT_FILE):
    """Save event-level results to CSV."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)

    with path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=FIELDNAMES)
        writer.writeheader()
        writer.writerows(results)


def print_summary(results):
    """Print preliminary priority-processing metrics."""
    total = len(results)
    processed = sum(
        row["status"] == "processed" for row in results
    )
    dropped = total - processed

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

    print("CloudEventShield — Priority-Aware Processing")
    print(f"Total events: {total}")
    print(f"Processed events: {processed}")
    print(f"Dropped events: {dropped}")
    print(f"Legitimate critical-event retention: {retention:.2f}%")


if __name__ == "__main__":
    events = load_events()
    results = process_priority(events)
    save_results(results)
    print_summary(results)
    print(f"Results saved to: {OUTPUT_FILE}")

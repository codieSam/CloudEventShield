
"""Configuration C: priority-aware processing with rate limiting."""

import csv
import heapq
from datetime import datetime, timedelta
from pathlib import Path

try:
    from .processor_config import ProcessorConfig
    from .priority_classifier import classify_priority
    from .token_bucket import PerSourceTokenBucket, TokenBucketConfig
except ImportError:
    from processor_config import ProcessorConfig
    from priority_classifier import classify_priority
    from token_bucket import PerSourceTokenBucket, TokenBucketConfig


INPUT_FILE = Path("data/security_events.csv")
OUTPUT_FILE = Path("results/rate_limited_event_results.csv")

FIELDNAMES = [
    "event_id", "source_id", "event_type", "ground_truth",
    "arrival_time", "start_time", "completion_time",
    "latency_ms", "status", "drop_reason",
]


def load_events(path=INPUT_FILE):
    """Load events in chronological order."""
    with Path(path).open(newline="", encoding="utf-8") as file:
        events = list(csv.DictReader(file))

    return sorted(
        events,
        key=lambda e: (
            datetime.fromisoformat(e["timestamp"]),
            int(e["event_id"]),
        ),
    )


def process_rate_limited(events, config=None, bucket_config=None):
    """Simulate non-preemptive priority scheduling with admission control."""
    config = config or ProcessorConfig()
    bucket_config = bucket_config or TokenBucketConfig()
    config.validate()
    bucket_config.validate()

    if not events:
        return []

    ordered = sorted(
        events,
        key=lambda e: (
            datetime.fromisoformat(e["timestamp"]),
            int(e["event_id"]),
        ),
    )

    origin = datetime.fromisoformat(ordered[0]["timestamp"])
    service_time = config.processing_time_ms / 1000.0
    limiter = PerSourceTokenBucket(bucket_config)

    waiting = []
    results = []
    next_available = 0.0
    sequence = 0

    def record(event, arrival, start=None, completion=None,
               status="processed", reason=""):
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
            "drop_reason": reason,
        }

    def start_next():
        nonlocal next_available
        if not waiting:
            return

        _, _, event, arrival = heapq.heappop(waiting)
        start = max(arrival, next_available)
        completion = start + service_time
        next_available = completion
        results.append(record(event, arrival, start, completion))

    for event in ordered:
        arrival = (
            datetime.fromisoformat(event["timestamp"]) - origin
        ).total_seconds()

        # Advance the processor before handling the new arrival.
        while waiting and next_available <= arrival:
            start_next()

        # Validate observable event type; never classify by ground truth.
        priority = classify_priority(event)

        # Admission control occurs before queue insertion.
        if not limiter.allow(event["source_id"], arrival):
            results.append(
                record(
                    event, arrival,
                    status="dropped",
                    reason="rate_limit",
                )
            )
            continue

        if not waiting and next_available <= arrival:
            completion = arrival + service_time
            next_available = completion
            results.append(
                record(event, arrival, arrival, completion)
            )

        elif len(waiting) < config.queue_capacity:
            heapq.heappush(
                waiting,
                (priority, sequence, event, arrival),
            )
            sequence += 1

        else:
            results.append(
                record(
                    event, arrival,
                    status="dropped",
                    reason="queue_overflow",
                )
            )

    # Complete all admitted waiting events.
    while waiting:
        start_next()

    return sorted(results, key=lambda r: int(r["event_id"]))


def save_results(results, path=OUTPUT_FILE):
    """Export event-level outcomes."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)

    with path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=FIELDNAMES)
        writer.writeheader()
        writer.writerows(results)


def print_summary(results):
    """Print initial evaluation metrics."""
    total = len(results)
    processed = sum(r["status"] == "processed" for r in results)
    rejected = sum(
        r["drop_reason"] == "rate_limit" for r in results
    )
    overflow = sum(
        r["drop_reason"] == "queue_overflow" for r in results
    )

    critical = [
        r for r in results if r["ground_truth"] == "critical"
    ]
    retained = sum(r["status"] == "processed" for r in critical)

    retention = (
        100 * retained / len(critical) if critical else 0.0
    )

    print("CloudEventShield — Rate-Limited Priority Processing")
    print(f"Total events: {total}")
    print(f"Processed events: {processed}")
    print(f"Rate-limit rejections: {rejected}")
    print(f"Queue-overflow drops: {overflow}")
    print(f"Legitimate critical-event retention: {retention:.2f}%")


if __name__ == "__main__":
    events = load_events()
    results = process_rate_limited(events)
    save_results(results)
    print_summary(results)
    print(f"Results saved to: {OUTPUT_FILE}")

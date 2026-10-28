
"""Generate reproducible synthetic security-event workloads."""

import csv
import random
from datetime import datetime, timedelta, timezone
from pathlib import Path

try:
    from .workload_config import WorkloadConfig
except ImportError:
    from workload_config import WorkloadConfig


OUTPUT_FILE = Path("data/security_events.csv")

EVENT_TYPES = {
    "normal": ["login_success", "file_access", "network_connection"],
    "critical": ["multiple_failed_logins", "privilege_escalation"],
    "flood": ["multiple_failed_logins", "privilege_escalation"],
}

FIELDNAMES = [
    "event_id",
    "source_id",
    "timestamp",
    "event_type",
    "ground_truth",
]


def generate_events(config: WorkloadConfig | None = None):
    """Generate timestamped events using independent fixed-rate streams."""
    config = config or WorkloadConfig()
    config.validate()

    rng = random.Random(config.random_seed)
    start_time = datetime(2026, 1, 1, tzinfo=timezone.utc)

    events = []

    streams = [
        ("normal", config.normal_rate),
        ("critical", config.critical_rate),
        ("flood", config.flood_rate),
    ]

    for category, rate in streams:
        if rate == 0:
            continue

        # Regular arrivals at intervals of 1 / rate seconds.
        event_count = int(config.duration_seconds * rate)

        for index in range(event_count):
            arrival_seconds = index / rate

            if category == "flood":
                source_id = (
                    f"attacker_{rng.randint(1, config.attacker_sources)}"
                )
            else:
                source_id = (
                    f"legitimate_{rng.randint(1, config.legitimate_sources)}"
                )

            events.append(
                {
                    "event_id": 0,
                    "source_id": source_id,
                    "timestamp": (
                        start_time
                        + timedelta(seconds=arrival_seconds)
                    ).isoformat(),
                    "event_type": rng.choice(EVENT_TYPES[category]),
                    "ground_truth": category,
                }
            )

    # Randomise events with identical timestamps, then sort by arrival.
    rng.shuffle(events)
    events.sort(key=lambda event: event["timestamp"])

    for event_id, event in enumerate(events, start=1):
        event["event_id"] = event_id

    return events


def save_events(events, output_file=OUTPUT_FILE):
    """Save generated events to a CSV file."""
    output_file = Path(output_file)
    output_file.parent.mkdir(parents=True, exist_ok=True)

    with output_file.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=FIELDNAMES)
        writer.writeheader()
        writer.writerows(events)


if __name__ == "__main__":
    config = WorkloadConfig()
    events = generate_events(config)
    save_events(events)

    counts = {
        category: sum(
            event["ground_truth"] == category for event in events
        )
        for category in EVENT_TYPES
    }

    print("CloudEventShield — Synthetic Workload Generator")
    print(f"Duration: {config.duration_seconds} seconds")
    print(f"Normal events: {counts['normal']}")
    print(f"Legitimate critical events: {counts['critical']}")
    print(f"Flooding events: {counts['flood']}")
    print(f"Total events: {len(events)}")
    print(f"Dataset saved to: {OUTPUT_FILE}")

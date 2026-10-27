
import csv
import random
from datetime import datetime, timedelta, timezone
from pathlib import Path

# Initial demonstration settings
RANDOM_SEED = 42
OUTPUT_FILE = Path("data/security_events.csv")

EVENT_TYPES = {
    "normal": ["login_success", "file_access", "network_connection"],
    "critical": ["multiple_failed_logins", "privilege_escalation"],
    "flood": ["multiple_failed_logins", "privilege_escalation"],
}


def generate_events(normal=100, critical=20, flood=200):
    rng = random.Random(RANDOM_SEED)
    start_time = datetime(2026, 1, 1, tzinfo=timezone.utc)

    categories = (
        ["normal"] * normal
        + ["critical"] * critical
        + ["flood"] * flood
    )

    rng.shuffle(categories)
    events = []

    for i, category in enumerate(categories):
        source_id = (
            f"attacker_{rng.randint(1, 3)}"
            if category == "flood"
            else f"legitimate_{rng.randint(1, 20)}"
        )

        event = {
            "event_id": i + 1,
            "source_id": source_id,
            "timestamp": (
                start_time + timedelta(milliseconds=i * 10)
            ).isoformat(),
            "event_type": rng.choice(EVENT_TYPES[category]),
            "ground_truth": category,
        }

        events.append(event)

    return events


def save_events(events):
    OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)

    with OUTPUT_FILE.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=events[0].keys())
        writer.writeheader()
        writer.writerows(events)


if __name__ == "__main__":
    events = generate_events()
    save_events(events)

    print(f"Total events generated: {len(events)}")
    print(f"Dataset saved to: {OUTPUT_FILE}")
    print("Normal events: 100")
    print("Legitimate critical events: 20")
    print("Simulated flooding events: 200")

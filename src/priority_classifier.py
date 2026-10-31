
"""Deterministic priority classification for CloudEventShield."""

from enum import IntEnum


class EventPriority(IntEnum):
    HIGH = 0
    LOW = 1


HIGH_PRIORITY_TYPES = frozenset({
    "multiple_failed_logins",
    "privilege_escalation",
})

LOW_PRIORITY_TYPES = frozenset({
    "login_success",
    "file_access",
    "network_connection",
})


def classify_priority(event: dict) -> EventPriority:
    """Assign priority using observable event attributes only."""

    event_type = event.get("event_type")

    if event_type in HIGH_PRIORITY_TYPES:
        return EventPriority.HIGH

    if event_type in LOW_PRIORITY_TYPES:
        return EventPriority.LOW

    raise ValueError(f"Unsupported event type: {event_type!r}")

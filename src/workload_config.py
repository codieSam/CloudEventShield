
"""Configuration for reproducible CloudEventShield workloads."""

from dataclasses import dataclass


@dataclass(frozen=True)
class WorkloadConfig:
    random_seed: int = 42

    # Simulated experiment duration in seconds
    duration_seconds: int = 60

    # Independent event arrival rates (events per second)
    normal_rate: float = 10.0
    critical_rate: float = 2.0
    flood_rate: float = 40.0

    # Number of event-producing sources
    legitimate_sources: int = 20
    attacker_sources: int = 3

    def validate(self) -> None:
        if self.duration_seconds <= 0:
            raise ValueError("Duration must be positive.")

        if any(
            rate < 0
            for rate in (
                self.normal_rate,
                self.critical_rate,
                self.flood_rate,
            )
        ):
            raise ValueError("Event rates cannot be negative.")

        if self.legitimate_sources <= 0:
            raise ValueError("At least one legitimate source is required.")

        if self.attacker_sources <= 0:
            raise ValueError("At least one attacker source is required.")

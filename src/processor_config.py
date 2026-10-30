
"""Shared processing configuration for CloudEventShield."""

from dataclasses import dataclass


@dataclass(frozen=True)
class ProcessorConfig:
    """Parameters shared across experimental configurations."""

    queue_capacity: int = 20
    processing_time_ms: float = 20.0

    def validate(self) -> None:
        """Validate the processing configuration."""

        if self.queue_capacity <= 0:
            raise ValueError(
                "Queue capacity must be greater than zero."
            )

        if self.processing_time_ms <= 0:
            raise ValueError(
                "Processing time must be greater than zero."
            )


"""Per-source token-bucket rate limiting for CloudEventShield."""

from dataclasses import dataclass, field


@dataclass(frozen=True)
class TokenBucketConfig:
    """Shared token-bucket policy for all event sources."""

    refill_rate: float = 5.0
    bucket_capacity: float = 10.0

    def validate(self) -> None:
        if self.refill_rate <= 0:
            raise ValueError("Refill rate must be positive.")

        if self.bucket_capacity < 1:
            raise ValueError("Bucket capacity must be at least 1.")


@dataclass
class BucketState:
    tokens: float
    last_update: float


@dataclass
class PerSourceTokenBucket:
    """Maintain independent token buckets for observable source IDs."""

    config: TokenBucketConfig = field(
        default_factory=TokenBucketConfig
    )
    buckets: dict[str, BucketState] = field(default_factory=dict)

    def __post_init__(self) -> None:
        self.config.validate()

    def allow(self, source_id: str, timestamp_seconds: float) -> bool:
        """Return True when the source has at least one token."""
        if not source_id:
            raise ValueError("Source ID must not be empty.")

        if timestamp_seconds < 0:
            raise ValueError("Timestamp must not be negative.")

        if source_id not in self.buckets:
            self.buckets[source_id] = BucketState(
                tokens=self.config.bucket_capacity,
                last_update=timestamp_seconds,
            )

        bucket = self.buckets[source_id]

        if timestamp_seconds < bucket.last_update:
            raise ValueError(
                "Events for a source must be in chronological order."
            )

        elapsed = timestamp_seconds - bucket.last_update

        bucket.tokens = min(
            self.config.bucket_capacity,
            bucket.tokens + elapsed * self.config.refill_rate,
        )
        bucket.last_update = timestamp_seconds

        if bucket.tokens >= 1.0:
            bucket.tokens -= 1.0
            return True

        return False

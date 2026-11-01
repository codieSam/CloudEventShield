
"""Unit tests for CloudEventShield per-source token-bucket limiting."""

import unittest

from src.token_bucket import PerSourceTokenBucket, TokenBucketConfig


class TestTokenBucket(unittest.TestCase):

    def setUp(self):
        self.limiter = PerSourceTokenBucket(
            TokenBucketConfig(
                refill_rate=5.0,
                bucket_capacity=10.0,
            )
        )

    def test_initial_bucket_capacity(self):
        """A new source can initially submit ten events."""
        decisions = [
            self.limiter.allow("source_1", 0.0)
            for _ in range(10)
        ]

        self.assertTrue(all(decisions))
        self.assertFalse(self.limiter.allow("source_1", 0.0))

    def test_token_refill(self):
        """Five tokens should replenish after one second."""
        for _ in range(10):
            self.limiter.allow("source_1", 0.0)

        decisions = [
            self.limiter.allow("source_1", 1.0)
            for _ in range(6)
        ]

        self.assertEqual(
            decisions,
            [True, True, True, True, True, False],
        )

    def test_independent_sources(self):
        """Exhausting one source must not exhaust another."""
        for _ in range(10):
            self.limiter.allow("source_1", 0.0)

        self.assertFalse(self.limiter.allow("source_1", 0.0))
        self.assertTrue(self.limiter.allow("source_2", 0.0))

    def test_bucket_capacity_limit(self):
        """Idle sources cannot accumulate unlimited tokens."""
        self.limiter.allow("source_1", 0.0)

        decisions = [
            self.limiter.allow("source_1", 100.0)
            for _ in range(11)
        ]

        self.assertEqual(
            sum(decisions),
            10,
        )

    def test_fractional_refill(self):
        """Partial refill must accumulate correctly."""
        limiter = PerSourceTokenBucket(
            TokenBucketConfig(
                refill_rate=2.0,
                bucket_capacity=1.0,
            )
        )

        self.assertTrue(limiter.allow("source_1", 0.0))
        self.assertFalse(limiter.allow("source_1", 0.2))
        self.assertTrue(limiter.allow("source_1", 0.5))

    def test_non_chronological_timestamp_rejected(self):
        """A source cannot move backwards in simulated time."""
        self.limiter.allow("source_1", 5.0)

        with self.assertRaises(ValueError):
            self.limiter.allow("source_1", 4.0)

    def test_invalid_refill_rate(self):
        with self.assertRaises(ValueError):
            PerSourceTokenBucket(
                TokenBucketConfig(refill_rate=0)
            )

    def test_invalid_bucket_capacity(self):
        with self.assertRaises(ValueError):
            PerSourceTokenBucket(
                TokenBucketConfig(bucket_capacity=0)
            )

    def test_empty_source_rejected(self):
        with self.assertRaises(ValueError):
            self.limiter.allow("", 0.0)

    def test_negative_timestamp_rejected(self):
        with self.assertRaises(ValueError):
            self.limiter.allow("source_1", -1.0)


if __name__ == "__main__":
    unittest.main()

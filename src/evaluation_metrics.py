
"""Evaluation metrics for CloudEventShield experiments."""

from statistics import median


def percentage(numerator, denominator):
    """Return a percentage, or zero when no samples exist."""
    return 100.0 * numerator / denominator if denominator else 0.0


def percentile(values, p):
    """Calculate a percentile using linear interpolation."""
    if not values:
        return None

    ordered = sorted(values)
    position = (len(ordered) - 1) * p / 100.0
    lower = int(position)
    upper = min(lower + 1, len(ordered) - 1)
    fraction = position - lower

    return ordered[lower] + fraction * (
        ordered[upper] - ordered[lower]
    )


def calculate_metrics(results, duration_seconds):
    """Calculate comparable metrics from event-level outcomes."""
    if duration_seconds <= 0:
        raise ValueError("Experiment duration must be positive.")

    total = len(results)

    processed = [
        row for row in results
        if row["status"] == "processed"
    ]
    dropped = [
        row for row in results
        if row["status"] == "dropped"
    ]

    legitimate = [
        row for row in results
        if row["ground_truth"] in {"normal", "critical"}
    ]
    critical = [
        row for row in results
        if row["ground_truth"] == "critical"
    ]
    flood = [
        row for row in results
        if row["ground_truth"] == "flood"
    ]

    def count_processed(rows):
        return sum(row["status"] == "processed" for row in rows)

    def count_rate_limited(rows):
        return sum(
            row["drop_reason"] == "rate_limit"
            for row in rows
        )

    latencies = [
        float(row["latency_ms"])
        for row in processed
    ]

    
    # Latency for successfully processed legitimate critical events.
    critical_latencies = [
        float(row["latency_ms"])
        for row in critical
        if row["status"] == "processed"
    ]

    # Latency for successfully processed legitimate normal events.
    normal_latencies = [
        float(row["latency_ms"])
        for row in legitimate
        if row["ground_truth"] == "normal"
        and row["status"] == "processed"
    ]


    return {
        "total_events": total,
        "processed_events": len(processed),
        "dropped_events": len(dropped),
        "event_loss_rate_pct": percentage(len(dropped), total),
        "critical_retention_pct": percentage(
            count_processed(critical), len(critical)
        ),
        "legitimate_retention_pct": percentage(
            count_processed(legitimate), len(legitimate)
        ),
        "legitimate_rate_limit_rejection_pct": percentage(
            count_rate_limited(legitimate), len(legitimate)
        ),
        "flood_rate_limit_rejection_pct": percentage(
            count_rate_limited(flood), len(flood)
        ),
        "rate_limit_rejections": count_rate_limited(results),
        "queue_overflow_drops": sum(
            row["drop_reason"] == "queue_overflow"
            for row in results
        ),
        "median_latency_ms": (
            median(latencies) if latencies else None
        ),
        "p95_latency_ms": percentile(latencies, 95),
        "throughput_events_per_second": (
            len(processed) / duration_seconds
        ),
        
        "critical_median_latency_ms": (
            median(critical_latencies)
            if critical_latencies else None
        ),
        "critical_p95_latency_ms": percentile(
            critical_latencies, 95
        ),
        "normal_median_latency_ms": (
            median(normal_latencies)
            if normal_latencies else None
        ),
        "normal_p95_latency_ms": percentile(
            normal_latencies, 95
        ),

    }

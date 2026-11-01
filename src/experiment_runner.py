
"""Run comparable CloudEventShield processing experiments."""

import csv
from pathlib import Path

try:
    from .evaluation_metrics import calculate_metrics
    from .event_generator import generate_events
    from .workload_config import WorkloadConfig
    from .processor_config import ProcessorConfig
    from .token_bucket import TokenBucketConfig
    from .fifo_processor import process_fifo
    from .priority_processor import process_priority
    from .rate_limited_processor import process_rate_limited
except ImportError:
    from evaluation_metrics import calculate_metrics
    from event_generator import generate_events
    from workload_config import WorkloadConfig
    from processor_config import ProcessorConfig
    from token_bucket import TokenBucketConfig
    from fifo_processor import process_fifo
    from priority_processor import process_priority
    from rate_limited_processor import process_rate_limited


OUTPUT_DIR = Path("results/experiments")


def run_experiment(
    workload_config=None,
    processor_config=None,
    bucket_config=None,
):
    """Run FIFO, priority and rate-limited priority on identical events."""

    workload_config = (
        workload_config
        if workload_config is not None
        else WorkloadConfig()
    )

    processor_config = (
        processor_config
        if processor_config is not None
        else ProcessorConfig()
    )

    bucket_config = (
        bucket_config
        if bucket_config is not None
        else TokenBucketConfig()
    )

    workload_config.validate()
    processor_config.validate()
    bucket_config.validate()

    events = generate_events(workload_config)

    configurations = {
        "FIFO": process_fifo(
            events,
            processor_config,
        ),
        "Priority": process_priority(
            events,
            processor_config,
        ),
        "RateLimitedPriority": process_rate_limited(
            events,
            processor_config,
            bucket_config,
        ),
    }

    return events, configurations


def save_experiment_results(configurations, output_dir=OUTPUT_DIR):
    """Save one event-level CSV for each configuration."""

    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    for name, results in configurations.items():
        if not results:
            continue

        path = output_dir / f"{name.lower()}_results.csv"

        with path.open(
            "w",
            newline="",
            encoding="utf-8",
        ) as file:
            writer = csv.DictWriter(
                file,
                fieldnames=list(results[0].keys()),
            )
            writer.writeheader()
            writer.writerows(results)

        print(f"Saved: {path}")


def print_experiment_summary(events, configurations):
    """Show initial processing counts for each configuration."""

    print("\nCloudEventShield — Experimental Comparison")
    print(f"Input events: {len(events)}")
    print("-" * 62)

    for name, results in configurations.items():
        processed = sum(
            row["status"] == "processed"
            for row in results
        )

        dropped = sum(
            row["status"] == "dropped"
            for row in results
        )

        critical = [
            row for row in results
            if row["ground_truth"] == "critical"
        ]

        retained = sum(
            row["status"] == "processed"
            for row in critical
        )

        retention = (
            100 * retained / len(critical)
            if critical else 0.0
        )

        print(
            f"{name:20} "
            f"Processed: {processed:5} "
            f"Dropped: {dropped:5} "
            f"Critical retention: {retention:6.2f}%"
        )

        
def save_comparison_metrics(
    configurations,
    duration_seconds,
    output_dir=OUTPUT_DIR,
):
    """Calculate and export comparable evaluation metrics."""

    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    comparison = []

    for name, results in configurations.items():
        metrics = calculate_metrics(
            results,
            duration_seconds,
        )

        comparison.append({
            "configuration": name,
            **metrics,
        })

    output_path = output_dir / "comparison_metrics.csv"

    with output_path.open(
        "w",
        newline="",
        encoding="utf-8",
    ) as file:
        writer = csv.DictWriter(
            file,
            fieldnames=list(comparison[0].keys()),
        )
        writer.writeheader()
        writer.writerows(comparison)

    print(f"Saved: {output_path}")

    return comparison



if __name__ == "__main__":
    events, configurations = run_experiment()
    save_experiment_results(configurations)
    print_experiment_summary(events, configurations)

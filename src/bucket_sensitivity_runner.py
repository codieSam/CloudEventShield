
"""Evaluate sensitivity to token-bucket capacity."""

import csv
from pathlib import Path

from src.workload_config import WorkloadConfig
from src.token_bucket import TokenBucketConfig
from src.experiment_runner import run_experiment
from src.evaluation_metrics import calculate_metrics


BUCKET_CAPACITIES = (5, 10, 20, 30, 50)
RANDOM_SEEDS = (42, 43, 44, 45, 46)

OUTPUT_PATH = Path(
    "results/experiments/bucket_sensitivity_metrics.csv"
)


def run_bucket_sensitivity():
    """Evaluate Configuration C across bucket capacities and seeds."""
    rows = []

    for capacity in BUCKET_CAPACITIES:
        for seed in RANDOM_SEEDS:
            workload = WorkloadConfig(
                random_seed=seed,
                duration_seconds=60,
                normal_rate=10.0,
                critical_rate=2.0,
                flood_rate=80.0,
                legitimate_sources=20,
                attacker_sources=3,
            )

            bucket = TokenBucketConfig(
                refill_rate=5.0,
                bucket_capacity=float(capacity),
            )

            _, results = run_experiment(
                workload_config=workload,
                bucket_config=bucket,
            )

            metrics = calculate_metrics(
                results["RateLimitedPriority"],
                workload.duration_seconds,
            )

            rows.append({
                "bucket_capacity": capacity,
                "refill_rate": bucket.refill_rate,
                "random_seed": seed,
                "flood_rate": workload.flood_rate,
                "attacker_sources": workload.attacker_sources,
                "configuration": "RateLimitedPriority",
                **metrics,
            })

    return rows


def save_bucket_sensitivity(rows, path=OUTPUT_PATH):
    """Save bucket-capacity sensitivity metrics to CSV."""
    if not rows:
        raise ValueError("No experimental results to save.")

    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)

    with path.open(
        "w", newline="", encoding="utf-8"
    ) as file:
        writer = csv.DictWriter(
            file,
            fieldnames=list(rows[0].keys()),
        )
        writer.writeheader()
        writer.writerows(rows)

    return path


if __name__ == "__main__":
    results = run_bucket_sensitivity()
    output = save_bucket_sensitivity(results)

    print(f"Completed experimental runs: {len(results)}")
    print(f"Results saved to: {output}")

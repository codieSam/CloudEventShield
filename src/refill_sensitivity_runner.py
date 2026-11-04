
"""Evaluate sensitivity to token-bucket refill rates."""

import csv
from pathlib import Path

from src.workload_config import WorkloadConfig
from src.token_bucket import TokenBucketConfig
from src.experiment_runner import run_experiment
from src.evaluation_metrics import calculate_metrics


REFILL_RATES = (1.0, 2.0, 3.0, 5.0, 8.0, 10.0)
RANDOM_SEEDS = (42, 43, 44, 45, 46)

OUTPUT_PATH = Path(
    "results/experiments/refill_sensitivity_metrics.csv"
)


def run_refill_sensitivity():
    """Run Configuration C across refill rates and random seeds."""
    rows = []

    for refill_rate in REFILL_RATES:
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
                refill_rate=refill_rate,
                bucket_capacity=10.0,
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
                "refill_rate": refill_rate,
                "bucket_capacity": bucket.bucket_capacity,
                "random_seed": seed,
                "flood_rate": workload.flood_rate,
                "attacker_sources": workload.attacker_sources,
                "configuration": "RateLimitedPriority",
                **metrics,
            })

    return rows


def save_refill_sensitivity(rows, path=OUTPUT_PATH):
    """Save refill-rate sensitivity metrics to CSV."""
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
    results = run_refill_sensitivity()
    output = save_refill_sensitivity(results)

    print(f"Completed experimental runs: {len(results)}")
    print(f"Results saved to: {output}")

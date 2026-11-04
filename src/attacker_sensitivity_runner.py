
"""Evaluate sensitivity to the number of attacker sources."""

import csv
from pathlib import Path

from src.workload_config import WorkloadConfig
from src.experiment_runner import run_experiment
from src.evaluation_metrics import calculate_metrics


ATTACKER_COUNTS = (1, 3, 5, 10, 20, 40)
RANDOM_SEEDS = (42, 43, 44, 45, 46)

OUTPUT_PATH = Path(
    "results/experiments/attacker_sensitivity_metrics.csv"
)


def run_attacker_sensitivity():
    """Run Configuration C across attacker counts and seeds."""
    rows = []

    for attacker_count in ATTACKER_COUNTS:
        for seed in RANDOM_SEEDS:
            config = WorkloadConfig(
                random_seed=seed,
                duration_seconds=60,
                normal_rate=10.0,
                critical_rate=2.0,
                flood_rate=80.0,
                legitimate_sources=20,
                attacker_sources=attacker_count,
            )

            _, results = run_experiment(
                workload_config=config
            )

            metrics = calculate_metrics(
                results["RateLimitedPriority"],
                config.duration_seconds,
            )

            rows.append({
                "attacker_sources": attacker_count,
                "random_seed": seed,
                "flood_rate": config.flood_rate,
                "configuration": "RateLimitedPriority",
                **metrics,
            })

    return rows


def save_attacker_sensitivity(rows, path=OUTPUT_PATH):
    """Save experimental metrics as a reproducible CSV."""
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
    results = run_attacker_sensitivity()
    output = save_attacker_sensitivity(results)

    print(f"Completed experimental runs: {len(results)}")
    print(f"Results saved to: {output}")

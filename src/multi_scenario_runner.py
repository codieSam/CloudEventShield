
"""Run CloudEventShield experiments across flooding scenarios."""

import csv
from pathlib import Path

try:
    from .workload_config import WorkloadConfig
    from .processor_config import ProcessorConfig
    from .token_bucket import TokenBucketConfig
    from .experiment_runner import run_experiment
    from .evaluation_metrics import calculate_metrics
except ImportError:
    from workload_config import WorkloadConfig
    from processor_config import ProcessorConfig
    from token_bucket import TokenBucketConfig
    from experiment_runner import run_experiment
    from evaluation_metrics import calculate_metrics


FLOOD_RATES = (0, 10, 20, 40, 80, 120)
RANDOM_SEEDS = (42, 43, 44, 45, 46)

OUTPUT_FILE = Path(
    "results/experiments/multi_scenario_metrics.csv"
)


def run_multi_scenario(
    flood_rates=FLOOD_RATES,
    random_seeds=RANDOM_SEEDS,
    processor_config=None,
    bucket_config=None,
):
    """Evaluate three configurations using identical workloads."""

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

    rows = []

    for flood_rate in flood_rates:
        for seed in random_seeds:
            workload = WorkloadConfig(
                random_seed=seed,
                duration_seconds=60,
                normal_rate=10.0,
                critical_rate=2.0,
                flood_rate=float(flood_rate),
                legitimate_sources=20,
                attacker_sources=3,
            )

            events, configurations = run_experiment(
                workload_config=workload,
                processor_config=processor_config,
                bucket_config=bucket_config,
            )

            for name, results in configurations.items():
                metrics = calculate_metrics(
                    results,
                    workload.duration_seconds,
                )

                rows.append({
                    "flood_rate": flood_rate,
                    "random_seed": seed,
                    "configuration": name,
                    **metrics,
                })

            print(
                f"Completed flood_rate={flood_rate}, seed={seed}"
            )

    return rows


def save_multi_scenario_results(rows, path=OUTPUT_FILE):
    """Save one summary row per configuration and workload."""

    if not rows:
        raise ValueError("No experimental results to save.")

    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)

    with path.open(
        "w",
        newline="",
        encoding="utf-8",
    ) as file:
        writer = csv.DictWriter(
            file,
            fieldnames=list(rows[0].keys()),
        )
        writer.writeheader()
        writer.writerows(rows)

    print(f"\nSaved multi-scenario results to: {path}")


if __name__ == "__main__":
    results = run_multi_scenario()
    save_multi_scenario_results(results)

    print("\nCloudEventShield Multi-Scenario Summary")
    print(f"Total processing runs: {len(results)}")

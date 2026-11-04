
"""Generate dissertation figures from CloudEventShield experiments."""

import csv
from collections import defaultdict
from pathlib import Path
from statistics import mean

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt


DATA_DIR = Path("results/experiments")
FIGURE_DIR = Path("results/figures")

FIGURE_DIR.mkdir(parents=True, exist_ok=True)

CONFIGURATIONS = {
    "FIFO": "FIFO",
    "Priority": "Priority-aware",
    "RateLimitedPriority": "Rate-limited priority",
}


def load_csv(filename):
    path = DATA_DIR / filename

    if not path.exists():
        raise FileNotFoundError(f"Missing dataset: {path}")

    with path.open(newline="", encoding="utf-8-sig") as file:
        return list(csv.DictReader(file))


def average_by(rows, x_field, y_field, filters=None):
    grouped = defaultdict(list)

    for row in rows:
        if filters:
            if any(
                str(row.get(key)) != str(value)
                for key, value in filters.items()
            ):
                continue

        x = float(row[x_field])
        value = row.get(y_field)

        if value not in (None, "", "None"):
            grouped[x].append(float(value))

    return {
        x: mean(values)
        for x, values in sorted(grouped.items())
    }


def setup_plot():
    fig, ax = plt.subplots(figsize=(8, 5))
    ax.grid(True, alpha=0.25)
    ax.set_axisbelow(True)
    return fig, ax


def save_plot(fig, filename):
    path = FIGURE_DIR / filename
    fig.tight_layout()
    fig.savefig(path, dpi=300, bbox_inches="tight")
    plt.close(fig)
    print(f"Saved: {path}")



def plot_main_comparison(rows, metric, ylabel, filename):
    fig, ax = setup_plot()

    styles = {
        "FIFO": {
            "linestyle": "--",
            "marker": "s",
            "linewidth": 2,
            "alpha": 0.9,
            "zorder": 3,
        },
        "Priority": {
            "linestyle": ":",
            "marker": "x",
            "linewidth": 2.5,
            "alpha": 0.9,
            "zorder": 4,
        },
        "RateLimitedPriority": {
            "linestyle": "-",
            "marker": "o",
            "linewidth": 2.5,
            "zorder": 5,
        },
    }

    for configuration, label in CONFIGURATIONS.items():
        values = average_by(
            rows,
            "flood_rate",
            metric,
            {"configuration": configuration},
        )

        if not values:
            raise ValueError(
                f"No data for configuration: {configuration}"
            )

        ax.plot(
            list(values.keys()),
            list(values.values()),
            label=label,
            **styles[configuration],
        )

    ax.set_xlabel("Flood rate (events/second)")
    ax.set_ylabel(ylabel)
    ax.set_ylim(0, 105)
    ax.legend()

    save_plot(fig, filename)



def plot_single_series(
    rows,
    x_field,
    y_field,
    xlabel,
    ylabel,
    filename,
):
    values = average_by(rows, x_field, y_field)

    if not values:
        raise ValueError(f"No data available for {filename}")

    fig, ax = setup_plot()

    ax.plot(
        list(values.keys()),
        list(values.values()),
        marker="o",
        linewidth=2,
    )

    ax.set_xlabel(xlabel)
    ax.set_ylabel(ylabel)
    ax.set_ylim(0, 105)

    save_plot(fig, filename)


def plot_critical_latency(rows):
    """Compare processed critical-event p95 latency across flood rates."""
    fig, ax = setup_plot()

    for configuration, label in CONFIGURATIONS.items():
        values = average_by(
            rows,
            "flood_rate",
            "critical_p95_latency_ms",
            {"configuration": configuration},
        )

        if not values:
            raise ValueError(
                f"No critical latency data for {configuration}"
            )

        ax.plot(
            list(values.keys()),
            list(values.values()),
            marker="o",
            linewidth=2,
            label=label,
        )

    ax.set_xlabel("Flood rate (events/second)")
    ax.set_ylabel("Critical-event p95 latency (ms)")
    ax.legend()

    save_plot(fig, "04_critical_latency.png")


def main():
    main_rows = load_csv("multi_scenario_metrics.csv")
    attacker_rows = load_csv("attacker_sensitivity_metrics.csv")
    refill_rows = load_csv("refill_sensitivity_metrics.csv")
    bucket_rows = load_csv("bucket_sensitivity_metrics.csv")

    plot_main_comparison(
        main_rows,
        "critical_retention_pct",
        "Critical-event retention (%)",
        "01_critical_retention.png",
    )

    plot_main_comparison(
        main_rows,
        "legitimate_retention_pct",
        "Legitimate-event retention (%)",
        "02_legitimate_retention.png",
    )

    plot_single_series(
        [
            row for row in main_rows
            if row["configuration"] == "RateLimitedPriority"
        ],
        "flood_rate",
        "flood_rate_limit_rejection_pct",
        "Flood rate (events/second)",
        "Flood-event rejection (%)",
        "03_flood_rejection.png",
    )

    plot_critical_latency(main_rows)

    plot_single_series(
        attacker_rows,
        "attacker_sources",
        "critical_retention_pct",
        "Number of attacker sources",
        "Critical-event retention (%)",
        "05_attacker_sensitivity.png",
    )

    plot_single_series(
        refill_rows,
        "refill_rate",
        "critical_retention_pct",
        "Token refill rate (tokens/second/source)",
        "Critical-event retention (%)",
        "06_refill_sensitivity.png",
    )

    plot_single_series(
        bucket_rows,
        "bucket_capacity",
        "critical_retention_pct",
        "Bucket capacity (tokens/source)",
        "Critical-event retention (%)",
        "07_bucket_sensitivity.png",
    )

    print("\nAll seven dissertation figures generated.")


if __name__ == "__main__":
    main()

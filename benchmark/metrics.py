import csv
import time
from pathlib import Path


RESULTS_DIR = Path("results/raw")


def percentile(values, percentile):
    if not values:
        return None

    values = sorted(values)

    index = (len(values) - 1) * (percentile / 100)

    lower = int(index)
    upper = min(lower + 1, len(values) - 1)

    if lower == upper:
        return values[lower]

    fraction = index - lower

    return (
        values[lower]
        + (values[upper] - values[lower]) * fraction
    )


def summarize_latencies(latencies):
    if not latencies:
        return {}

    return {
        "count": len(latencies),
        "min_ms": min(latencies),
        "p50_ms": percentile(latencies, 50),
        "p95_ms": percentile(latencies, 95),
        "mean_ms": sum(latencies) / len(latencies),
        "max_ms": max(latencies),
    }


def save_result(filename, rows):
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)

    output_file = RESULTS_DIR / filename

    if not rows:
        return

    fieldnames = rows[0].keys()

    with open(
        output_file,
        "w",
        newline="",
        encoding="utf-8",
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=fieldnames,
        )

        writer.writeheader()
        writer.writerows(rows)

    print(f"Results saved to: {output_file}")


def timer():
    return time.perf_counter()
from neo4j import GraphDatabase

from benchmark.config import DATABASES
from benchmark.metrics import save_result
from benchmark.workloads.lookups import (
    benchmark_lookup,
)


def create_driver():

    config = DATABASES["cognodb"]

    return GraphDatabase.driver(
        config["uri"],
        auth=(
            config["username"],
            config["password"],
        ),
    )


def main():

    print("=" * 60)
    print("CognoDB Lookup Benchmark")
    print("=" * 60)

    driver = create_driver()

    try:

        results = []

        workloads = [
            "point_lookup",
            "filtered_lookup",
        ]

        for workload in workloads:

            result = benchmark_lookup(
                driver,
                workload,
                iterations=100,
                warmup_iterations=20,
            )

            results.append(result)

            print(
                f"\n{workload} results:"
            )

            print(
                f"p50: "
                f"{result['p50_ms']:.3f} ms"
            )

            print(
                f"p95: "
                f"{result['p95_ms']:.3f} ms"
            )

            print(
                f"mean: "
                f"{result['mean_ms']:.3f} ms"
            )

        save_result(
            "cognodb_lookups.csv",
            results,
        )

        print(
            "\nLookup benchmark completed."
        )

    finally:

        driver.close()


if __name__ == "__main__":
    main()

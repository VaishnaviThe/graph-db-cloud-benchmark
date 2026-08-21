from neo4j import GraphDatabase

from benchmark.config import DATABASES
from benchmark.metrics import save_result
from benchmark.workloads.traversal import (
    benchmark_traversal,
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
    print("CognoDB Traversal Benchmark")
    print("=" * 60)

    driver = create_driver()

    try:

        results = []

        for depth in [1, 2, 3]:

            result = benchmark_traversal(
                driver,
                depth=depth,
                iterations=100,
                warmup_iterations=20,
            )

            results.append(result)

            print(
                f"\n{depth}-hop results:"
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
            "cognodb_traversal.csv",
            results,
        )

        print("\nBenchmark completed.")

    finally:

        driver.close()


if __name__ == "__main__":
    main()
